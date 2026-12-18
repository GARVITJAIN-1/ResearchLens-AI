"""Phase 9.3 offline unit tests for chunk hydration, ConversationService, RagService, and BM25 invalidation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import logging
from types import SimpleNamespace
import uuid

from fastapi import BackgroundTasks
from pydantic import ValidationError
import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError, ConflictError, DatabaseConnectionError, ResourceNotFoundError
from app.database.base import Base
from app.database.session import build_engine
from app.models import (
    Conversation,
    Document,
    DocumentChunk,
    EmbeddingStatus,
    Message,
    MessageRole,
    ProcessingStatus,
    User,
)
from app.rag.bm25 import BM25Retriever, invalidate_shared_bm25_cache
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.hybrid_retriever import HybridRetriever
from app.rag.llm import (
    ContextualizationResult,
    DirectEvidenceItem,
    GenerationResult,
    GroundedAnswerOutput,
)
from app.rag.models_registry import get_embedding_model_spec
from app.rag.prompts import (
    CONTEXTUALIZE_PROMPT_VERSION,
    GROUNDED_QA_PROMPT_VERSION,
    EvidencePromptChunk,
)
from app.rag.vector_store import QdrantVectorStore
from app.schemas import ChatTurnRequest, ConversationCreate, RetrievalStrategy
from app.services.chunk_hydration import ChunkHydrationService, RetrievalCandidate
from app.services.conversation_service import ConversationService
from app.services.document_service import delete_document_by_id
from app.services.ingestion_service import process_document
from app.services.rag_service import RagService, build_deterministic_excerpt
from tests.pdf_fixtures import build_research_paper_pdf
from tests.test_documents_api import _InMemoryObjectStorage


def _make_session_factory():
    engine = build_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
    return engine, SessionFactory


def _seed_doc_with_chunks(
    db: Session,
    *,
    title: str,
    chunks_text: list[str],
    owner_id: uuid.UUID | None = None,
    processing_status: ProcessingStatus = ProcessingStatus.COMPLETED,
    embedding_status: EmbeddingStatus = EmbeddingStatus.COMPLETED,
    authors: list[str] | None = None,
    publication_year: int | None = 2025,
) -> tuple[Document, list[DocumentChunk]]:
    doc = Document(
        owner_id=owner_id,
        filename=f"{uuid.uuid4()}.pdf",
        original_filename=f"{title.lower().replace(' ', '_')}.pdf",
        file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
        file_size=2048,
        title=title,
        authors=authors or ["A. Researcher"],
        publication_year=publication_year,
        total_pages=max(1, len(chunks_text)),
        total_chunks=len(chunks_text),
        processing_status=processing_status,
        embedding_status=embedding_status,
        storage_path=f"pdfs/{uuid.uuid4()}.pdf",
    )
    db.add(doc)
    db.flush()

    chunks: list[DocumentChunk] = []
    for idx, text_val in enumerate(chunks_text):
        c = DocumentChunk(
            document_id=doc.id,
            chunk_index=idx,
            page_number=idx + 1,
            section_name=f"Section {idx + 1}",
            content=text_val,
            character_count=len(text_val),
            token_count=max(1, len(text_val.split())),
            chunk_metadata={"page_number": idx + 1, "storage_path": "internal-secret-path"},
        )
        chunks.append(c)
    db.add_all(chunks)
    db.commit()
    return doc, chunks


class _FakeQdrantClient:
    """Offline Qdrant client returning controllable search results."""

    def __init__(self, hits_provider) -> None:
        self._hits_provider = hits_provider
        self.calls: list[dict] = []

    def collection_exists(self, _name: str) -> bool:
        return True

    def get_collection(self, _name: str):
        return SimpleNamespace(
            config=SimpleNamespace(params=SimpleNamespace(vectors=SimpleNamespace(size=384)))
        )

    def query_points(self, *, collection_name, query, query_filter, limit, with_payload):
        filter_doc_ids = None
        if query_filter and getattr(query_filter, "must", None):
            cond = query_filter.must[0]
            filter_doc_ids = list(getattr(cond.match, "any", []) or [])
        self.calls.append({"collection_name": collection_name, "filter_doc_ids": filter_doc_ids, "limit": limit})
        raw_hits = self._hits_provider(filter_doc_ids, limit)
        points = [
            SimpleNamespace(
                id=str(uuid.uuid4()),
                score=score,
                payload={
                    "document_id": did,
                    "chunk_id": cid,
                    "chunk_index": 0,
                    "page_number": page,
                    "title": "Qdrant Payload Title Should Not Leak Text",
                    "section_name": "Qdrant Section",
                    "embedding_model": "gemini-embedding-001",
                    "metadata": {},
                },
            )
            for cid, did, page, score in raw_hits
        ]
        return SimpleNamespace(points=points)


class _FakeGenAIEmbeddingClient:
    def __init__(self) -> None:
        self.models = self

    def embed_content(self, *, model: str, contents: list[str], config: object):
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[1.0] + [0.0] * 383, statistics=None)
                for _ in contents
            ]
        )


class _SpyGenerationProvider:
    """Offline mock GeminiGenerationProvider recording contextualize and QA calls."""

    def __init__(
        self,
        *,
        qa_handler=None,
        ctx_handler=None,
    ) -> None:
        self._qa_handler = qa_handler
        self._ctx_handler = ctx_handler
        self.ctx_calls: list[dict] = []
        self.qa_calls: list[dict] = []

    def contextualize_question(self, *, question: str, chat_history=None) -> ContextualizationResult:
        history_list = list(chat_history or [])
        self.ctx_calls.append({"question": question, "history": history_list})
        if self._ctx_handler is not None:
            return self._ctx_handler(question, history_list)
        if not history_list:
            return ContextualizationResult(
                standalone_query=question,
                was_rewritten=False,
                model="gemini-2.5-flash",
                prompt_version=CONTEXTUALIZE_PROMPT_VERSION,
            )
        return ContextualizationResult(
            standalone_query=f"Standalone: {question}",
            was_rewritten=True,
            model="gemini-2.5-flash",
            prompt_version=CONTEXTUALIZE_PROMPT_VERSION,
            usage={"prompt_tokens": 50, "output_tokens": 12, "total_tokens": 62},
            latency_ms=42.0,
        )

    def generate_grounded_answer(
        self,
        *,
        question: str,
        evidence_chunks,
        chat_history=None,
    ) -> GenerationResult:
        chunks = list(evidence_chunks)
        history_list = list(chat_history or [])
        self.qa_calls.append({"question": question, "chunks": chunks, "history": history_list})
        if self._qa_handler is not None:
            return self._qa_handler(question, chunks, history_list)
        first_cid = chunks[0].citation_id
        return GenerationResult(
            answer=GroundedAnswerOutput(
                abstained=False,
                abstention_reason=None,
                direct_evidence=[
                    DirectEvidenceItem(
                        statement="Direct evidence statement from chunk.",
                        citation_ids=[first_cid],
                    )
                ],
                explanation=f"Grounded answer citing [{first_cid}].",
                conflicts_or_gaps=None,
            ),
            model="gemini-2.5-flash",
            prompt_version=GROUNDED_QA_PROMPT_VERSION,
            used_citation_ids=[first_cid],
            usage={"prompt_tokens": 300, "output_tokens": 70, "total_tokens": 370},
            latency_ms=115.0,
        )


def _build_rag_service(
    *,
    settings: Settings,
    qdrant_hits_fn,
    gen_provider: _SpyGenerationProvider,
    bm25_retriever: BM25Retriever | None = None,
    allow_unscoped_workspace_search: bool = True,
) -> RagService:
    spec = get_embedding_model_spec("gemini-embedding-001")
    emb_service = EmbeddingService(settings)
    emb_service.register_provider(
        "gemini-embedding-001",
        GeminiEmbeddingProvider(spec, api_key="mock-key", client=_FakeGenAIEmbeddingClient()),
    )
    vector_store = QdrantVectorStore(settings, client=_FakeQdrantClient(qdrant_hits_fn))
    bm25 = bm25_retriever or BM25Retriever(settings)
    return RagService(
        settings=settings,
        embedding_service=emb_service,
        vector_store=vector_store,
        bm25_retriever=bm25,
        generation_provider=gen_provider,
        allow_unscoped_workspace_search=allow_unscoped_workspace_search,
    )


def test_chunk_hydration_ordering_dedup_orphans_scope_and_eligibility() -> None:
    """Hydration keeps DB rank order, uses PostgreSQL content, and drops orphans/out-of-scope/unembedded."""
    engine, SessionFactory = _make_session_factory()
    try:
        with SessionFactory() as db:
            doc_ok, chunks_ok = _seed_doc_with_chunks(
                db,
                title="SWaT Causal Paper",
                chunks_text=[
                    "DPIT-301 alters tank 4 pressure behavior.",
                    "Eq. (5) compares score S_t against threshold tau=0.49.",
                ],
                authors=["K. Author", "M. Coauthor"],
                publication_year=2024,
            )
            doc_other_scope, chunks_other_scope = _seed_doc_with_chunks(
                db,
                title="Out Of Scope Paper",
                chunks_text=["Outside scope paper text."],
            )
            doc_unembedded, chunks_unembedded = _seed_doc_with_chunks(
                db,
                title="Unembedded Paper",
                chunks_text=["Ingested but not embedded."],
                embedding_status=EmbeddingStatus.NOT_STARTED,
            )
            doc_failed, chunks_failed = _seed_doc_with_chunks(
                db,
                title="Failed Processing Paper",
                chunks_text=["Failed ingestion text."],
                processing_status=ProcessingStatus.FAILED,
                embedding_status=EmbeddingStatus.COMPLETED,
            )

            missing_chunk_id = str(uuid.uuid4())
            candidates = [
                RetrievalCandidate(chunk_id="not-a-uuid"),
                RetrievalCandidate(chunk_id=missing_chunk_id, document_id=str(doc_ok.id)),
                RetrievalCandidate(chunk_id=str(chunks_other_scope[0].id), document_id=str(doc_other_scope.id)),
                RetrievalCandidate(chunk_id=str(chunks_unembedded[0].id), document_id=str(doc_unembedded.id)),
                RetrievalCandidate(chunk_id=str(chunks_failed[0].id), document_id=str(doc_failed.id)),
                RetrievalCandidate(
                    chunk_id=str(chunks_ok[1].id),
                    document_id=str(doc_ok.id),
                    retrieval_sources=("dense", "bm25"),
                    dense_score=0.81,
                    rrf_score=0.032,
                ),
                # Duplicate of chunks_ok[1] must be dropped while rank order is kept
                RetrievalCandidate(chunk_id=str(chunks_ok[1].id), document_id=str(doc_ok.id)),
                # Mismatched document_id payload must be dropped
                RetrievalCandidate(chunk_id=str(chunks_ok[0].id), document_id=str(doc_other_scope.id)),
                RetrievalCandidate(
                    chunk_id=str(chunks_ok[0].id),
                    document_id=str(doc_ok.id),
                    retrieval_sources=("bm25",),
                    bm25_score=9.4,
                ),
            ]

            svc = ChunkHydrationService()
            hydrated = svc.hydrate(
                db=db,
                candidates=candidates,
                allowed_document_ids=[doc_ok.id, doc_unembedded.id, doc_failed.id],
                require_embedded=True,
            )
            assert [h.chunk_id for h in hydrated] == [chunks_ok[1].id, chunks_ok[0].id]
            assert hydrated[0].content == "Eq. (5) compares score S_t against threshold tau=0.49."
            assert hydrated[0].document_title == "SWaT Causal Paper"
            assert hydrated[0].authors == ["K. Author", "M. Coauthor"]
            assert hydrated[0].publication_year == 2024
            assert hydrated[0].page_number == 2
            assert "storage_path" not in hydrated[0].metadata

            # Empty allowed_document_ids=[] must NEVER become unrestricted hydration
            assert svc.hydrate(db=db, candidates=candidates, allowed_document_ids=[]) == []
    finally:
        engine.dispose()


def test_rag_scope_inheritance_override_and_empty_scope_abstention() -> None:
    """Verify conversation scope inheritance, request overrides, and [] never running retrieval."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(_env_file=None, GEMINI_API_KEY="secret-gemini-key-xyz")
    try:
        with SessionFactory() as db:
            doc_a, chunks_a = _seed_doc_with_chunks(
                db,
                title="Paper A",
                chunks_text=["Paper A reports SWaT F1 0.91 with DPIT-301."],
            )
            doc_b, chunks_b = _seed_doc_with_chunks(
                db,
                title="Paper B",
                chunks_text=["Paper B reports WADI AUC 0.87 with VAE-LSTM."],
            )

            convo_svc = ConversationService()
            convo = convo_svc.create_conversation(
                db=db,
                payload=ConversationCreate(
                    title="Scoped Convo",
                    document_scope_ids=[str(doc_a.id)],
                ),
            )

            def qdrant_hits(filter_doc_ids, _limit):
                all_rows = [
                    (str(chunks_a[0].id), str(doc_a.id), 1, 0.85),
                    (str(chunks_b[0].id), str(doc_b.id), 1, 0.90),
                ]
                if filter_doc_ids is not None:
                    return [r for r in all_rows if r[1] in filter_doc_ids]
                return all_rows

            gen_spy = _SpyGenerationProvider()
            rag = _build_rag_service(settings=settings, qdrant_hits_fn=qdrant_hits, gen_provider=gen_spy)

            # 1. Empty request document_ids=[] -> Gate 1 abstention, zero retrieval, zero LLM calls
            empty_res = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(question="What does Paper B say?", document_ids=[]),
            )
            assert empty_res.answer.abstained is True
            assert empty_res.answer.grounded is False
            assert empty_res.answer.citations == []
            assert gen_spy.qa_calls == []

            # 2. document_ids=None -> inherits conversation scope ([doc_a]), excludes Paper B
            inherited_res = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(question="What SWaT F1 score is reported?", document_ids=None),
            )
            assert inherited_res.answer.abstained is False
            assert inherited_res.answer.citations[0].document_id == doc_a.id
            assert inherited_res.answer.citations[0].document_title == "Paper A"

            # 3. Explicit document_ids=[doc_b] -> overrides conversation scope cleanly
            override_res = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(question="What WADI AUC is reported?", document_ids=[doc_b.id]),
            )
            assert override_res.answer.abstained is False
            assert override_res.answer.citations[0].document_id == doc_b.id
    finally:
        engine.dispose()


def test_contextualization_skip_followup_bounds_and_fallback() -> None:
    """First turn skips contextualization; follow-ups bound history; failures fall back safely."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(
        _env_file=None,
        GEMINI_API_KEY="mock-key",
        RAG_MAX_HISTORY_TURNS=2,
    )
    try:
        with SessionFactory() as db:
            doc, chunks = _seed_doc_with_chunks(
                db,
                title="Contextualization Paper",
                chunks_text=["VAE-LSTM detects 23 of 26 physical attack scenarios on SWaT."],
            )
            convo_svc = ConversationService()
            convo = convo_svc.create_conversation(
                db=db,
                payload=ConversationCreate(title="Multi-turn", document_scope_ids=[str(doc.id)]),
            )
            other_convo = convo_svc.create_conversation(
                db=db,
                payload=ConversationCreate(title="Other Convo", document_scope_ids=[str(doc.id)]),
            )
            # Add message in unrelated conversation that must NEVER leak
            convo_svc.persist_chat_turn(
                db=db,
                conversation_id=other_convo.id,
                user_question="Secret other thread question",
                assistant_content="Secret other thread answer",
                citations_json=[],
                abstained=False,
                rag_metadata_json={},
            )

            bm25 = BM25Retriever(settings)
            gen_spy = _SpyGenerationProvider()
            rag = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [(str(chunks[0].id), str(doc.id), 1, 0.9)],
                gen_provider=gen_spy,
                bm25_retriever=bm25,
            )

            # Turn 1: empty history -> contextualize skipped
            t1 = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(
                    question="How many attack scenarios did VAE-LSTM detect?",
                    retrieval_strategy=RetrievalStrategy.BM25,
                ),
            )
            assert len(gen_spy.ctx_calls) == 0
            assert t1.telemetry.rewritten_query is None

            # Seed another turn so history has 4 messages (> RAG_MAX_HISTORY_TURNS=2)
            convo_svc.persist_chat_turn(
                db=db,
                conversation_id=convo.id,
                user_question="Follow-up A",
                assistant_content="Answer A",
                citations_json=[],
                abstained=False,
                rag_metadata_json={},
            )

            # Turn 2: history present -> bounded to last 2 turns, original question persisted in User message
            raw_followup = "What dataset did it evaluate on?"
            t2 = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(
                    question=raw_followup,
                    retrieval_strategy=RetrievalStrategy.BM25,
                ),
            )
            assert len(gen_spy.ctx_calls) == 1
            passed_history = gen_spy.ctx_calls[0]["history"]
            assert len(passed_history) == 2
            assert all("Secret other thread" not in h.content for h in passed_history)
            assert t2.user_message.content == raw_followup
            assert t2.telemetry.rewritten_query == f"Standalone: {raw_followup}"

            # Turn 3: contextualization failure falls back gracefully to original question
            failing_ctx = _SpyGenerationProvider(
                ctx_handler=lambda *_a: (_ for _ in ()).throw(
                    AppError("Rate limit", code="GEMINI_RATE_LIMIT_EXCEEDED", status_code=429)
                )
            )
            rag_fallback = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [(str(chunks[0].id), str(doc.id), 1, 0.9)],
                gen_provider=failing_ctx,
                bm25_retriever=bm25,
            )
            t3 = rag_fallback.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(
                    question="Which SWaT attack scenarios were detected?",
                    retrieval_strategy=RetrievalStrategy.DENSE,
                ),
            )
            assert t3.answer.abstained is False
            assert t3.telemetry.rewritten_query is None
            assert t3.user_message.content == "Which SWaT attack scenarios were detected?"
    finally:
        engine.dispose()


def test_citation_verification_budget_excerpts_and_abstention_gates() -> None:
    """Verify invalid citations fail closed, budget pruning is respected, and Gates 1 & 2 abstain."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(
        _env_file=None,
        GEMINI_API_KEY="mock-key",
        RAG_MAX_CONTEXT_CHUNKS=1,
        RAG_MAX_CONTEXT_CHARS=600,
    )
    try:
        with SessionFactory() as db:
            doc, chunks = _seed_doc_with_chunks(
                db,
                title="Verification Paper",
                chunks_text=[
                    "First sentence is background. Second sentence reports DPIT-301 accuracy 0.9710 cleanly.",
                    "Chunk 2 pruned by RAG_MAX_CONTEXT_CHUNKS=1.",
                ],
            )
            convo = ConversationService().create_conversation(
                db=db,
                payload=ConversationCreate(title="Verify Citations", document_scope_ids=[str(doc.id)]),
            )

            # Invalid citation referencing pruned C2 must fail closed without persisting orphan user message
            bad_cid_provider = _SpyGenerationProvider(
                qa_handler=lambda *_a: GenerationResult(
                    answer=GroundedAnswerOutput(
                        abstained=False,
                        abstention_reason=None,
                        direct_evidence=[DirectEvidenceItem(statement="Claim", citation_ids=["C2"])],
                        explanation="Cites pruned chunk [C2].",
                    ),
                    model="gemini-2.5-flash",
                    prompt_version=GROUNDED_QA_PROMPT_VERSION,
                    used_citation_ids=["C2"],
                )
            )
            rag_bad = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [
                    (str(chunks[0].id), str(doc.id), 1, 0.9),
                    (str(chunks[1].id), str(doc.id), 2, 0.8),
                ],
                gen_provider=bad_cid_provider,
            )
            with pytest.raises(AppError) as exc_info:
                rag_bad.answer_question(
                    db=db,
                    conversation_id=convo.id,
                    request=ChatTurnRequest(question="What accuracy?"),
                )
            assert exc_info.value.code == "CITATION_VERIFICATION_FAILED"
            assert db.scalar(select(func.count()).select_from(Message).where(Message.conversation_id == convo.id)) == 0

            # Gate 1: No retrieved candidates -> abstain without calling Gemini
            no_hits_spy = _SpyGenerationProvider()
            rag_gate1 = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [],
                gen_provider=no_hits_spy,
            )
            g1 = rag_gate1.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(question="Nonexistent topic?", retrieval_strategy=RetrievalStrategy.DENSE),
            )
            assert g1.answer.abstained is True
            assert no_hits_spy.qa_calls == []

            # Gate 2: Model returns abstained=True -> citations=[], persisted abstained=True
            gate2_provider = _SpyGenerationProvider(
                qa_handler=lambda *_a: GenerationResult(
                    answer=GroundedAnswerOutput(
                        abstained=True,
                        abstention_reason="Paper does not report carbon footprint.",
                        direct_evidence=[],
                        explanation="Paper does not report carbon footprint.",
                    ),
                    model="gemini-2.5-flash",
                    prompt_version=GROUNDED_QA_PROMPT_VERSION,
                    used_citation_ids=[],
                )
            )
            rag_gate2 = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [(str(chunks[0].id), str(doc.id), 1, 0.8)],
                gen_provider=gate2_provider,
            )
            g2 = rag_gate2.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(question="What is the GPU carbon footprint?", retrieval_strategy=RetrievalStrategy.DENSE),
            )
            assert g2.answer.abstained is True
            assert g2.answer.citations == []
            assert g2.assistant_message.abstained is True
            assert g2.assistant_message.citations_json == []

            # Deterministic excerpt focuses on query-relevant sentence and strips soft hyphens
            excerpt = build_deterministic_excerpt(
                "Introductory noise. Ne\xad gative DPIT-301 accuracy 0.9710 measured on SWaT.",
                query="DPIT-301 accuracy",
                max_chars=70,
            )
            assert "DPIT-301" in excerpt
            assert "\xad" not in excerpt
    finally:
        engine.dispose()


def test_atomic_persistence_rollback_and_telemetry_sanitization(caplog) -> None:
    """Failed Gemini call or DB write error leaves zero orphan USER messages and hides secrets."""
    engine, SessionFactory = _make_session_factory()
    secret_key = "super-secret-gemini-api-key-999"
    settings = Settings(_env_file=None, GEMINI_API_KEY=secret_key)
    try:
        with SessionFactory() as db:
            doc, chunks = _seed_doc_with_chunks(
                db,
                title="Private Paper",
                chunks_text=["Sensitive experimental table 0.9690 inside private chunk text."],
            )
            convo = ConversationService().create_conversation(
                db=db,
                payload=ConversationCreate(title="Rollback Test", document_scope_ids=[str(doc.id)]),
            )

            # 1. Gemini failure before persistence leaves 0 messages
            err_provider = _SpyGenerationProvider(
                qa_handler=lambda *_a: (_ for _ in ()).throw(
                    AppError("Timed out", code="GEMINI_TIMEOUT", status_code=504)
                )
            )
            rag = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [(str(chunks[0].id), str(doc.id), 1, 0.9)],
                gen_provider=err_provider,
            )
            with pytest.raises(AppError, match="Timed out"):
                rag.answer_question(
                    db=db,
                    conversation_id=convo.id,
                    request=ChatTurnRequest(question="Check table"),
                )
            assert db.scalar(select(func.count()).select_from(Message)) == 0

            # 2. DB commit failure inside persist_chat_turn rolls back USER & ASSISTANT atomically
            def fail_commit():
                raise SQLAlchemyError("simulated commit failure")

            rag_ok = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [(str(chunks[0].id), str(doc.id), 1, 0.9)],
                gen_provider=_SpyGenerationProvider(),
            )
            orig_commit = db.commit
            db.commit = fail_commit  # type: ignore[method-assign]
            with pytest.raises(DatabaseConnectionError):
                rag_ok.answer_question(
                    db=db,
                    conversation_id=convo.id,
                    request=ChatTurnRequest(question="Check table"),
                )
            db.commit = orig_commit  # type: ignore[method-assign]
            assert db.scalar(select(func.count()).select_from(Message)) == 0

            # 3. Successful turn hides secrets/full chunks from telemetry & logs
            with caplog.at_level(logging.INFO):
                ok_res = rag_ok.answer_question(
                    db=db,
                    conversation_id=convo.id,
                    request=ChatTurnRequest(question="Check table"),
                )
            telemetry_json = json.dumps(ok_res.telemetry.model_dump(mode="json"))
            assert secret_key not in telemetry_json
            assert "Sensitive experimental table" not in telemetry_json
            assert secret_key not in caplog.text
            assert "Sensitive experimental table" not in caplog.text
    finally:
        engine.dispose()


def test_conversation_ownership_isolation_and_spoof_protection() -> None:
    """Service enforces actor_user_id boundaries and ignores client-supplied payload.user_id."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(_env_file=None, GEMINI_API_KEY="mock-key")
    try:
        with SessionFactory() as db:
            alice = User(email="alice@lab.edu", full_name="Alice")
            bob = User(email="bob@lab.edu", full_name="Bob")
            db.add_all([alice, bob])
            db.commit()

            doc_alice, chunks_alice = _seed_doc_with_chunks(
                db,
                title="Alice Paper",
                chunks_text=["Alice private findings."],
                owner_id=alice.id,
            )
            doc_bob, _ = _seed_doc_with_chunks(
                db,
                title="Bob Paper",
                chunks_text=["Bob private findings."],
                owner_id=bob.id,
            )

            svc = ConversationService()
            # Spoof attempt: payload.user_id=bob.id when actor_user_id=alice.id must be ignored
            convo_alice = svc.create_conversation(
                db=db,
                payload=ConversationCreate(
                    title="Alice Thread",
                    user_id=bob.id,
                    document_scope_ids=[str(doc_alice.id)],
                ),
                actor_user_id=alice.id,
            )
            assert convo_alice.user_id == alice.id

            # Alice cannot create or update conversation scoped to Bob's document
            with pytest.raises(ResourceNotFoundError):
                svc.create_conversation(
                    db=db,
                    payload=ConversationCreate(title="Cross User", document_scope_ids=[str(doc_bob.id)]),
                    actor_user_id=alice.id,
                )

            # Bob cannot view, list, update, delete, or query Alice's conversation
            assert svc.list_conversations(db=db, actor_user_id=bob.id).pagination.total == 0
            assert svc.list_conversations(db=db, actor_user_id=None).pagination.total == 0
            with pytest.raises(ResourceNotFoundError):
                svc.get_conversation(db=db, conversation_id=convo_alice.id, actor_user_id=bob.id)
            with pytest.raises(ResourceNotFoundError):
                svc.delete_conversation(db=db, conversation_id=convo_alice.id, actor_user_id=bob.id)

            rag = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [(str(chunks_alice[0].id), str(doc_alice.id), 1, 0.9)],
                gen_provider=_SpyGenerationProvider(),
            )
            with pytest.raises(ResourceNotFoundError):
                rag.answer_question(
                    db=db,
                    conversation_id=convo_alice.id,
                    request=ChatTurnRequest(question="Leak Alice paper?"),
                    actor_user_id=bob.id,
                )
            with pytest.raises(ResourceNotFoundError):
                rag.answer_question(
                    db=db,
                    conversation_id=convo_alice.id,
                    request=ChatTurnRequest(question="Override to Bob doc?", document_ids=[doc_bob.id]),
                    actor_user_id=alice.id,
                )
    finally:
        engine.dispose()


def test_bm25_cache_invalidation_on_upload_reprocess_and_delete() -> None:
    """BM25Retriever caches invalidate after ingestion completion, reprocessing, and delete."""
    invalidate_shared_bm25_cache()
    engine, SessionFactory = _make_session_factory()
    settings = Settings(
        _env_file=None,
        GEMINI_API_KEY="mock-key",
        TIGRIS_ACCESS_KEY_ID="k",
        TIGRIS_SECRET_ACCESS_KEY="s",
        TIGRIS_ENDPOINT_URL="https://tigris.example",
        TIGRIS_BUCKET_NAME="bucket",
    )
    storage = _InMemoryObjectStorage()
    bm25 = BM25Retriever(settings)
    try:
        pdf_bytes = build_research_paper_pdf()
        with SessionFactory() as db:
            # Seed initial uploaded PDF in Tigris + DB
            obj_key = "pdfs/test-bm25-inval.pdf"
            storage.objects[obj_key] = pdf_bytes
            doc = Document(
                filename="test-bm25-inval.pdf",
                original_filename="test-bm25-inval.pdf",
                file_hash="c" * 64,
                file_size=len(pdf_bytes),
                processing_status=ProcessingStatus.UPLOADED,
                storage_path=obj_key,
            )
            db.add(doc)
            db.commit()
            doc_id = doc.id

            # Prime empty BM25 cache
            assert bm25.get_index(db).corpus_size == 0
            assert bm25._cached_index is not None

            # 1. Ingestion completion invalidates BM25 cache
            status = process_document(
                doc_id,
                chunk_size=300,
                chunk_overlap=50,
                settings=settings,
                bind_engine=engine,
                session_factory=SessionFactory,
                storage=storage,
            )
            assert status == ProcessingStatus.COMPLETED
            assert bm25._cached_index is None
            assert bm25.get_index(db).corpus_size > 0
            assert bm25._cached_index is not None

            # 2. Reprocessing completion invalidates BM25 cache again
            status2 = process_document(
                doc_id,
                chunk_size=500,
                chunk_overlap=100,
                settings=settings,
                bind_engine=engine,
                session_factory=SessionFactory,
                storage=storage,
            )
            assert status2 == ProcessingStatus.COMPLETED
            assert bm25._cached_index is None
            assert bm25.get_index(db).corpus_size > 0

            # 3. Document deletion invalidates BM25 cache after DB commit
            delete_document_by_id(
                db=db,
                document_id=doc_id,
                vector_store=None,
                storage=storage,
                settings=settings,
            )
            assert bm25._cached_index is None
            assert bm25.get_index(db).corpus_size == 0
    finally:
        engine.dispose()


def test_strategy_aware_document_eligibility() -> None:
    """BM25 allows processed-only docs; Dense/Hybrid require completed embeddings."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(_env_file=None, GEMINI_API_KEY="mock-key")
    try:
        with SessionFactory() as db:
            doc_pending, chunks_pending = _seed_doc_with_chunks(
                db,
                title="Pending Embedding Paper",
                chunks_text=["UniqueTokenPending alpha sensor DPIT-301 latency."],
                processing_status=ProcessingStatus.COMPLETED,
                embedding_status=EmbeddingStatus.NOT_STARTED,
            )
            doc_failed_emb, chunks_failed_emb = _seed_doc_with_chunks(
                db,
                title="Failed Embedding Paper",
                chunks_text=["UniqueTokenFailedEmb beta actuator P-101 margin."],
                processing_status=ProcessingStatus.COMPLETED,
                embedding_status=EmbeddingStatus.FAILED,
            )
            doc_ready, chunks_ready = _seed_doc_with_chunks(
                db,
                title="Ready Embedded Paper",
                chunks_text=["UniqueTokenReady gamma ensemble ROC-AUC 0.9725."],
                processing_status=ProcessingStatus.COMPLETED,
                embedding_status=EmbeddingStatus.COMPLETED,
            )
            doc_unprocessed, chunks_unprocessed = _seed_doc_with_chunks(
                db,
                title="Unprocessed Paper",
                chunks_text=["UniqueTokenUnprocessed delta should never appear."],
                processing_status=ProcessingStatus.FAILED,
                embedding_status=EmbeddingStatus.COMPLETED,
            )

            convo = ConversationService().create_conversation(
                db=db,
                payload=ConversationCreate(title="Eligibility Check", document_scope_ids=[]),
            )

            # Qdrant intentionally returns all chunk IDs to prove hydration & scope reject ineligible ones
            def all_qdrant_hits(_filter_doc_ids, _limit):
                return [
                    (str(chunks_pending[0].id), str(doc_pending.id), 1, 0.95),
                    (str(chunks_failed_emb[0].id), str(doc_failed_emb.id), 1, 0.94),
                    (str(chunks_unprocessed[0].id), str(doc_unprocessed.id), 1, 0.93),
                    (str(chunks_ready[0].id), str(doc_ready.id), 1, 0.80),
                ]

            gen_spy = _SpyGenerationProvider()
            rag = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=all_qdrant_hits,
                gen_provider=gen_spy,
                allow_unscoped_workspace_search=True,
            )

            # 1. BM25 retrieves completed-processing docs with NOT_STARTED or FAILED embeddings
            res_pending = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(
                    question="What does UniqueTokenPending say?",
                    document_ids=[doc_pending.id],
                    retrieval_strategy=RetrievalStrategy.BM25,
                ),
            )
            assert res_pending.answer.abstained is False
            assert res_pending.answer.citations[0].document_id == doc_pending.id

            res_failed_emb = rag.answer_question(
                db=db,
                conversation_id=convo.id,
                request=ChatTurnRequest(
                    question="What does UniqueTokenFailedEmb say?",
                    document_ids=[doc_failed_emb.id],
                    retrieval_strategy=RetrievalStrategy.BM25,
                ),
            )
            assert res_failed_emb.answer.abstained is False
            assert res_failed_emb.answer.citations[0].document_id == doc_failed_emb.id

            # BM25 still rejects unprocessed docs
            with pytest.raises(ConflictError) as unproc_exc:
                rag.answer_question(
                    db=db,
                    conversation_id=convo.id,
                    request=ChatTurnRequest(
                        question="Unprocessed?",
                        document_ids=[doc_unprocessed.id],
                        retrieval_strategy=RetrievalStrategy.BM25,
                    ),
                )
            assert unproc_exc.value.code == "DOCUMENT_NOT_INGESTED"

            # 2. Dense & Hybrid reject explicit scope docs without completed embeddings
            for strat in (RetrievalStrategy.DENSE, RetrievalStrategy.HYBRID):
                for bad_doc in (doc_pending, doc_failed_emb):
                    with pytest.raises(ConflictError) as emb_exc:
                        rag.answer_question(
                            db=db,
                            conversation_id=convo.id,
                            request=ChatTurnRequest(
                                question="Check embedding requirement",
                                document_ids=[bad_doc.id],
                                retrieval_strategy=strat,
                            ),
                        )
                    assert emb_exc.value.code == "DOCUMENT_NOT_EMBEDDED"

            # 3. Unscoped Dense & Hybrid never let unembedded/unprocessed chunks enter generation context
            for strat in (RetrievalStrategy.DENSE, RetrievalStrategy.HYBRID):
                gen_spy.qa_calls.clear()
                res = rag.answer_question(
                    db=db,
                    conversation_id=convo.id,
                    request=ChatTurnRequest(
                        question="UniqueTokenReady ROC-AUC?",
                        document_ids=None,
                        retrieval_strategy=strat,
                    ),
                )
                assert res.answer.abstained is False
                context_doc_ids = {c.document_id for c in gen_spy.qa_calls[-1]["chunks"]}
                assert context_doc_ids == {str(doc_ready.id)}
    finally:
        engine.dispose()


def test_workspace_scope_policy_server_controlled_and_ownership_restricted() -> None:
    """Verify allow_unscoped_workspace_search default, client immutability, empty [], and user isolation."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(_env_file=None, GEMINI_API_KEY="mock-key")
    try:
        with SessionFactory() as db:
            alice = User(email="alice@uni.edu", full_name="Alice")
            bob = User(email="bob@uni.edu", full_name="Bob")
            db.add_all([alice, bob])
            db.commit()

            doc_alice, chunks_alice = _seed_doc_with_chunks(
                db,
                title="Alice Scoped Paper",
                chunks_text=["Alice measurement alpha 123."],
                owner_id=alice.id,
            )
            doc_bob, chunks_bob = _seed_doc_with_chunks(
                db,
                title="Bob Private Paper",
                chunks_text=["Bob measurement secret 456."],
                owner_id=bob.id,
            )
            doc_anon, chunks_anon = _seed_doc_with_chunks(
                db,
                title="Workspace Unowned Paper",
                chunks_text=["Unowned measurement 789."],
                owner_id=None,
            )

            convo_svc = ConversationService()
            convo_alice = convo_svc.create_conversation(
                db=db,
                payload=ConversationCreate(title="Alice Unscoped", document_scope_ids=[]),
                actor_user_id=alice.id,
            )

            # Client cannot override server-controlled workspace policy via request payload
            with pytest.raises(ValidationError):
                ChatTurnRequest.model_validate(
                    {
                        "question": "Search workspace?",
                        "allow_unscoped_workspace_search": True,
                    }
                )

            def all_qdrant_hits(_filter_doc_ids, _limit):
                return [
                    (str(chunks_bob[0].id), str(doc_bob.id), 1, 0.99),
                    (str(chunks_anon[0].id), str(doc_anon.id), 1, 0.98),
                    (str(chunks_alice[0].id), str(doc_alice.id), 1, 0.85),
                ]

            # 1. Default policy is True and restricts unscoped search strictly to actor's docs
            gen_enabled = _SpyGenerationProvider()
            rag_enabled = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=all_qdrant_hits,
                gen_provider=gen_enabled,
            )
            assert rag_enabled.allow_unscoped_workspace_search is True

            res_alice = rag_enabled.answer_question(
                db=db,
                conversation_id=convo_alice.id,
                request=ChatTurnRequest(question="What measurement is reported?", document_ids=None),
                actor_user_id=alice.id,
            )
            assert res_alice.answer.abstained is False
            assert {c.document_id for c in res_alice.answer.citations} == {doc_alice.id}
            assert {c.document_id for c in gen_enabled.qa_calls[0]["chunks"]} == {str(doc_alice.id)}

            # Explicit document_ids=[] still abstains even when workspace fallback is True
            res_empty_explicit = rag_enabled.answer_question(
                db=db,
                conversation_id=convo_alice.id,
                request=ChatTurnRequest(question="What measurement?", document_ids=[]),
                actor_user_id=alice.id,
            )
            assert res_empty_explicit.answer.abstained is True
            assert len(gen_enabled.qa_calls) == 1

            # 2. Disabled workspace fallback forces abstention on empty inherited conversation scope
            gen_disabled = _SpyGenerationProvider()
            rag_disabled = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=all_qdrant_hits,
                gen_provider=gen_disabled,
                allow_unscoped_workspace_search=False,
            )
            assert rag_disabled.allow_unscoped_workspace_search is False

            res_disabled = rag_disabled.answer_question(
                db=db,
                conversation_id=convo_alice.id,
                request=ChatTurnRequest(question="What measurement is reported?", document_ids=None),
                actor_user_id=alice.id,
            )
            assert res_disabled.answer.abstained is True
            assert res_disabled.answer.citations == []
            assert gen_disabled.qa_calls == []
    finally:
        engine.dispose()
