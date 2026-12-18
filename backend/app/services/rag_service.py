"""RAG orchestration service connecting retrieval, Neon hydration, Gemini LLM, and persistence."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime, timezone
import logging
import re
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, ResourceNotFoundError
from app.models.conversation import MessageRole
from app.models.document import Document
from app.rag.bm25 import BM25Retriever, get_shared_bm25_retriever, normalize_lexical_text, tokenize_technical_text
from app.rag.embeddings import EmbeddingService
from app.rag.hybrid_retriever import HybridRetriever
from app.rag.llm import GeminiGenerationProvider, GenerationProviderProtocol
from app.rag.prompts import (
    CONTEXTUALIZE_PROMPT_VERSION,
    GROUNDED_QA_PROMPT_VERSION,
    EvidencePromptChunk,
    build_grounded_qa_contents,
)
from app.rag.vector_store import QdrantVectorStore
from app.schemas.chat import (
    AnswerSectionsResponse,
    ChatTurnRequest,
    ChatTurnResponse,
    CitationSourceMetadata,
    DirectEvidenceCitation,
    GroundedAnswerResponse,
    RagMetadataSummary,
    RetrievalStrategy,
)
from app.schemas.compare import (
    COMPARISON_DIMENSION_SPECS,
    ComparePaperResult,
    CompareRequest,
    CompareResponse,
)
from app.schemas.conversation import MessageResponse
from app.services.chunk_hydration import (
    ChunkHydrationService,
    HydratedChunk,
    RetrievalCandidate,
)
from app.services.conversation_service import ConversationService

logger = logging.getLogger(__name__)

_SENTENCE_SPLIT_RE = re.compile(
    r"(?<!\be\.g)(?<!\bi\.e)(?<!\bet al)(?<!\bFig)(?<!\bEq)(?<!\bSec)(?<!\bNo)(?<!\bDr)(?<!\bvs)(?<=[.!?])\s+"
)

EXCERPT_FALLBACK_MESSAGE = (
    "Relevant supporting excerpt could not be isolated in this chunk; "
    "refer to the cited page directly."
)

_EXCERPT_STOPWORDS = frozenset(
    {
        "a",
        "about",
        "above",
        "after",
        "all",
        "also",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "because",
        "been",
        "before",
        "being",
        "between",
        "both",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "each",
        "for",
        "from",
        "had",
        "has",
        "have",
        "how",
        "however",
        "in",
        "into",
        "is",
        "it",
        "its",
        "may",
        "might",
        "more",
        "most",
        "no",
        "not",
        "of",
        "on",
        "or",
        "other",
        "our",
        "out",
        "over",
        "paper",
        "provided",
        "should",
        "such",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "to",
        "under",
        "use",
        "used",
        "using",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "why",
        "will",
        "with",
        "would",
    }
)

_CHROME_LINE_RE = re.compile(
    r"^(?:"
    r"(?:TYPE|PUBLISHED|DOI|OPEN ACCESS|EDITED BY|REVIEWED BY|\*?CORRESPONDENCE|RECEIVED|ACCEPTED|CITATION|COPYRIGHT)\b.*"
    r"|https?://\S+"
    r"|\S+@\S+\.\S+"
    r"|frontiersin\.org"
    r"|page\s+\d{1,4}"
    r"|\d{1,3}"
    r"|(?:FIGURE|TABLE)\s+\d+"
    r")$",
    re.IGNORECASE,
)

_BOILERPLATE_PHRASES = (
    "use, distribution or reproduction in other forums",
    "use, distribution, or reproduction",
    "open-access article distributed under",
    "creative commons attribution",
    "provided the original author",
    "copyright owner",
    "no use, distribution or reproduction is permitted",
    "comply with these terms",
    "accepted academic practice",
    "all rights reserved",
    "frontiers in artificial intelligence",
    "frontiersin.org",
)

_DOI_OR_COPYRIGHT_RE = re.compile(
    r"(?:©\s*\d{4}|copyright\s*©|\bdoi:\s*10\.|\bdoi\s+10\.)",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_TECH_TOKEN_RE = re.compile(r"(?:\d|[-_.])")


def strategy_requires_embeddings(strategy: RetrievalStrategy) -> bool:
    """BM25 requires processed chunks only; dense and hybrid require completed embeddings."""
    return strategy != RetrievalStrategy.BM25


def _stem_token(token: str) -> str:
    """Apply lightweight deterministic suffix stripping for lexical matching."""
    if len(token) <= 4 or any(ch.isdigit() for ch in token):
        return token
    if token.endswith("ies") and len(token) > 5:
        return token[:-3] + "y"
    for suffix in ("ations", "ation", "ments", "ment", "ings", "ing", "ers", "es", "ed", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


def _extract_content_tokens(text: str) -> tuple[set[str], set[str], set[str]]:
    """Return (exact_tokens, stemmed_tokens, technical_tokens) excluding stopwords."""
    raw_tokens = tokenize_technical_text(text)
    exact: set[str] = set()
    stemmed: set[str] = set()
    tech: set[str] = set()
    for tok in raw_tokens:
        if tok in _EXCERPT_STOPWORDS:
            continue
        if len(tok) <= 1 and not tok.isdigit():
            continue
        exact.add(tok)
        stemmed.add(_stem_token(tok))
        if _TECH_TOKEN_RE.search(tok):
            tech.add(tok)
    return exact, stemmed, tech


def _strip_pdf_chrome_lines(raw_content: str) -> str:
    """Remove standalone PDF metadata/header/footer lines before sentence splitting."""
    lines = raw_content.splitlines()
    if len(lines) <= 1:
        return normalize_lexical_text(raw_content)

    kept_lines: list[str] = []
    for line in lines:
        cleaned_line = normalize_lexical_text(line)
        if not cleaned_line:
            continue
        if _CHROME_LINE_RE.match(cleaned_line):
            continue
        kept_lines.append(cleaned_line)
    return normalize_lexical_text(" ".join(kept_lines))


def _is_boilerplate_sentence(sentence: str) -> bool:
    """Detect publisher copyright, permission notices, URL-heavy footers, and chrome."""
    lower = sentence.lower()
    if any(phrase in lower for phrase in _BOILERPLATE_PHRASES):
        return True
    if _DOI_OR_COPYRIGHT_RE.search(sentence):
        return True

    without_urls = _URL_RE.sub("", sentence).strip()
    if _URL_RE.search(sentence):
        non_url_tokens, _, _ = _extract_content_tokens(without_urls)
        if len(without_urls) < len(sentence) * 0.55 or len(non_url_tokens) < 4:
            return True

    exact, _, tech = _extract_content_tokens(sentence)
    if len(exact) < 3 and not tech:
        return True
    return False


def _trim_sentence_window(text: str, *, match_tokens: set[str], max_chars: int) -> str:
    """Trim an oversized single sentence on word boundaries around matched evidence."""
    if len(text) <= max_chars:
        return text

    lower_text = text.lower()
    hit_pos = -1
    for tok in sorted(match_tokens, key=len, reverse=True):
        pos = lower_text.find(tok)
        if pos != -1 and (hit_pos == -1 or pos < hit_pos):
            hit_pos = pos

    if hit_pos > max_chars // 2:
        start = max(0, hit_pos - max_chars // 3)
        if start > 0:
            space_idx = text.find(" ", start)
            if space_idx != -1 and space_idx < hit_pos:
                start = space_idx + 1
        end = min(len(text), start + max_chars - 6)
        snippet = text[start:end].rstrip()
        if end < len(text) and " " in snippet:
            snippet = snippet.rsplit(" ", 1)[0].rstrip()
        prefix = "... " if start > 0 else ""
        suffix = "..." if end < len(text) else ""
        return f"{prefix}{snippet}{suffix}"

    truncated = text[: max(1, max_chars - 3)].rstrip()
    if " " in truncated:
        truncated = truncated.rsplit(" ", 1)[0].rstrip()
    return f"{truncated}..."


def build_deterministic_excerpt(
    content: str,
    *,
    query: str = "",
    claim_texts: Sequence[str] = (),
    max_chars: int = 360,
) -> str:
    """Deterministically select a verbatim, claim/query-relevant excerpt from DB chunk text."""
    stripped = _strip_pdf_chrome_lines(content)
    if not stripped:
        return EXCERPT_FALLBACK_MESSAGE

    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(stripped) if s.strip()]
    if not sentences:
        sentences = [stripped]

    query_exact, query_stemmed, query_tech = _extract_content_tokens(query)
    joined_claims = " ".join(c for c in claim_texts if c)
    claim_exact, claim_stemmed, claim_tech = _extract_content_tokens(joined_claims)
    has_guidance = bool(query_exact or claim_exact)

    non_boilerplate_indices = [
        idx for idx, sent in enumerate(sentences) if not _is_boilerplate_sentence(sent)
    ]
    if not non_boilerplate_indices:
        return EXCERPT_FALLBACK_MESSAGE

    best_idx: int | None = None
    best_key: tuple[float, int, int, float, int] | None = None
    all_matched_terms: set[str] = set()

    for idx in non_boilerplate_indices:
        sent = sentences[idx]
        sent_exact, sent_stemmed, sent_tech = _extract_content_tokens(sent)

        claim_exact_hits = len(sent_exact & claim_exact)
        claim_stem_hits = len((sent_stemmed & claim_stemmed) - sent_exact)
        claim_tech_hits = len(sent_tech & claim_tech)

        query_exact_hits = len(sent_exact & query_exact)
        query_stem_hits = len((sent_stemmed & query_stemmed) - sent_exact)
        query_tech_hits = len(sent_tech & query_tech)

        claim_score = (
            claim_exact_hits * 2.5
            + claim_stem_hits * 1.5
            + claim_tech_hits * 1.5
        )
        query_score = (
            query_exact_hits * 1.0
            + query_stem_hits * 0.6
            + query_tech_hits * 1.0
        )
        raw_score = claim_score + query_score
        if raw_score <= 0.0:
            continue

        total_claim_hits = claim_exact_hits + claim_stem_hits
        total_tech_hits = len(sent_tech & (claim_tech | query_tech))
        density = raw_score / max(1, len(sent_exact))
        candidate_key = (
            round(raw_score, 6),
            total_claim_hits,
            total_tech_hits,
            round(density, 4),
            -idx,
        )
        if best_key is None or candidate_key > best_key:
            best_key = candidate_key
            best_idx = idx
            all_matched_terms = sent_exact & (claim_exact | query_exact)

    if best_idx is None:
        if has_guidance:
            return EXCERPT_FALLBACK_MESSAGE
        best_idx = non_boilerplate_indices[0]

    window_parts: list[str] = []
    current_len = 0
    for idx in range(best_idx, len(sentences)):
        sent = sentences[idx]
        if idx != best_idx and _is_boilerplate_sentence(sent):
            break
        sep = 1 if window_parts else 0
        if current_len + sep + len(sent) <= max_chars:
            window_parts.append(sent)
            current_len += sep + len(sent)
        else:
            break

    if window_parts:
        return " ".join(window_parts)

    return _trim_sentence_window(
        sentences[best_idx],
        match_tokens=all_matched_terms,
        max_chars=max_chars,
    )


class RagService:
    """Coordinates scope resolution, contextualization, retrieval, hydration, and verification."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        conversation_service: ConversationService | None = None,
        hydration_service: ChunkHydrationService | None = None,
        embedding_service: EmbeddingService | None = None,
        vector_store: QdrantVectorStore | None = None,
        bm25_retriever: BM25Retriever | None = None,
        hybrid_retriever: HybridRetriever | None = None,
        generation_provider: GenerationProviderProtocol | None = None,
        allow_unscoped_workspace_search: bool = True,
    ) -> None:
        self._settings = settings or get_settings()
        self._conversation_service = conversation_service or ConversationService()
        self._hydration_service = hydration_service or ChunkHydrationService()
        self._embedding_service = embedding_service or EmbeddingService(self._settings)
        self._vector_store = vector_store or QdrantVectorStore(self._settings)
        self._bm25_retriever = bm25_retriever or (
            get_shared_bm25_retriever()
            if settings is None
            else BM25Retriever(self._settings)
        )
        self._hybrid_retriever = hybrid_retriever or HybridRetriever(
            settings=self._settings,
            embedding_service=self._embedding_service,
            vector_store=self._vector_store,
            bm25_retriever=self._bm25_retriever,
        )
        self._generation_provider = generation_provider or GeminiGenerationProvider(
            self._settings
        )
        self._allow_unscoped_workspace_search = bool(allow_unscoped_workspace_search)

    @property
    def allow_unscoped_workspace_search(self) -> bool:
        """Server-controlled policy governing workspace-wide fallback on unscoped conversations."""
        return self._allow_unscoped_workspace_search

    def _resolve_effective_scope(
        self,
        *,
        db: Session,
        request_document_ids: Sequence[uuid.UUID] | None,
        conversation_scope_ids: Sequence[str],
        actor_user_id: uuid.UUID | None,
        require_embedded: bool,
    ) -> tuple[list[uuid.UUID], str | None]:
        """Resolve authorized, eligible document IDs without turning [] into unrestricted search."""
        if request_document_ids is not None:
            if len(request_document_ids) == 0:
                return [], "No documents were selected in the request document scope."
            validated = self._conversation_service.validate_document_scope(
                db=db,
                document_ids=request_document_ids,
                actor_user_id=actor_user_id,
                require_embedded=require_embedded,
            )
            return validated, None

        if conversation_scope_ids:
            validated = self._conversation_service.validate_document_scope(
                db=db,
                document_ids=conversation_scope_ids,
                actor_user_id=actor_user_id,
                require_embedded=require_embedded,
            )
            return validated, None

        if not self._allow_unscoped_workspace_search:
            return [], "Conversation has no selected research papers in scope."

        eligible = self._conversation_service.list_eligible_document_ids(
            db=db,
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
        )
        if not eligible:
            return [], "No eligible research papers are available in this workspace."
        return eligible, None

    def _contextualize_if_needed(
        self,
        *,
        question: str,
        history: Sequence[object],
        conversation_id: uuid.UUID,
    ) -> tuple[str, str | None, str | None, dict[str, int], float]:
        """Rewrite follow-up questions when prior history exists, falling back cleanly on failure."""
        if not history:
            return (
                question,
                None,
                None,
                {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0},
                0.0,
            )

        try:
            res = self._generation_provider.contextualize_question(
                question=question,
                chat_history=history,  # type: ignore[arg-type]
            )
            rewritten = res.standalone_query if res.was_rewritten else None
            return (
                res.standalone_query,
                rewritten,
                res.prompt_version,
                res.usage,
                res.latency_ms,
            )
        except Exception as exc:
            logger.warning(
                "Query contextualization failed; falling back to original question",
                extra={
                    "extra_fields": {
                        "conversation_id": str(conversation_id),
                        "error_type": type(exc).__name__,
                        "error_code": getattr(exc, "code", None),
                    }
                },
            )
            return (
                question,
                None,
                CONTEXTUALIZE_PROMPT_VERSION,
                {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0},
                0.0,
            )

    def _retrieve_candidates(
        self,
        *,
        db: Session,
        query: str,
        strategy: RetrievalStrategy,
        document_ids: list[uuid.UUID],
        top_k: int,
    ) -> tuple[list[RetrievalCandidate], dict[str, float | None]]:
        """Execute hybrid, BM25, or dense retrieval within the verified document scope."""
        t0 = time.perf_counter()

        if strategy == RetrievalStrategy.HYBRID:
            res = self._hybrid_retriever.retrieve_detailed(
                query,
                db=db,
                document_ids=document_ids,
                top_k=top_k,
            )
            candidates = [
                RetrievalCandidate(
                    chunk_id=hit.chunk_id,
                    document_id=hit.document_id,
                    retrieval_sources=tuple(hit.retrieval_sources),
                    dense_score=hit.dense_score,
                    dense_rank=hit.dense_rank,
                    bm25_score=hit.bm25_score,
                    bm25_rank=hit.bm25_rank,
                    rrf_score=hit.rrf_score,
                )
                for hit in res.hits
            ]
            total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return candidates, {
                "retrieval_latency_ms": total_ms,
                "embed_latency_ms": res.embed_latency_ms,
                "dense_search_latency_ms": res.dense_search_latency_ms,
                "bm25_search_latency_ms": res.bm25_search_latency_ms,
                "fusion_latency_ms": res.fusion_latency_ms,
            }

        if strategy == RetrievalStrategy.BM25:
            t_bm25 = time.perf_counter()
            bm25_hits = self._bm25_retriever.search(
                db=db,
                query=query,
                document_ids=document_ids,
                limit=top_k,
            )
            bm25_ms = round((time.perf_counter() - t_bm25) * 1000.0, 2)
            candidates = [
                RetrievalCandidate(
                    chunk_id=hit.chunk_id,
                    document_id=hit.document_id,
                    retrieval_sources=("bm25",),
                    bm25_score=hit.score,
                    bm25_rank=hit.rank,
                )
                for hit in bm25_hits
            ]
            return candidates, {
                "retrieval_latency_ms": bm25_ms,
                "embed_latency_ms": None,
                "dense_search_latency_ms": None,
                "bm25_search_latency_ms": bm25_ms,
                "fusion_latency_ms": None,
            }

        # Dense retrieval via Gemini query embeddings + Qdrant Cloud
        provider = self._embedding_service.get_provider(self._settings.resolved_embedding_model)
        t_embed = time.perf_counter()
        query_vector = provider.embed_query(query)
        embed_ms = round((time.perf_counter() - t_embed) * 1000.0, 2)

        t_dense = time.perf_counter()
        dense_hits = self._vector_store.search_vectors(
            spec=provider.spec,
            query_vector=query_vector,
            document_ids=list(document_ids),
            limit=top_k,
        )
        dense_ms = round((time.perf_counter() - t_dense) * 1000.0, 2)
        total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        candidates = [
            RetrievalCandidate(
                chunk_id=hit.chunk_id,
                document_id=hit.document_id,
                retrieval_sources=("dense",),
                dense_score=hit.score,
                dense_rank=idx,
            )
            for idx, hit in enumerate(dense_hits, start=1)
        ]
        return candidates, {
            "retrieval_latency_ms": total_ms,
            "embed_latency_ms": embed_ms,
            "dense_search_latency_ms": dense_ms,
            "bm25_search_latency_ms": None,
            "fusion_latency_ms": None,
        }

    def _build_abstained_turn_result(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        user_question: str,
        abstention_reason: str,
        telemetry: RagMetadataSummary,
        actor_user_id: uuid.UUID | None,
        persist: bool,
    ) -> ChatTurnResponse:
        """Assemble (and optionally persist) an abstained RAG turn with zero citations."""
        answer = GroundedAnswerResponse(
            abstained=True,
            abstention_reason=abstention_reason,
            grounded=False,
            answer_sections=AnswerSectionsResponse(
                direct_evidence=[],
                explanation=abstention_reason,
                conflicts_or_gaps=None,
            ),
            citations=[],
        )

        rag_meta = {
            **telemetry.model_dump(mode="json"),
            "grounded": False,
            "abstention_reason": abstention_reason,
        }

        if persist:
            user_msg, assistant_msg = self._conversation_service.persist_chat_turn(
                db=db,
                conversation_id=conversation_id,
                user_question=user_question,
                assistant_content=abstention_reason,
                citations_json=[],
                abstained=True,
                rag_metadata_json=rag_meta,
                actor_user_id=actor_user_id,
            )
            user_dto = MessageResponse.model_validate(user_msg)
            assistant_dto = MessageResponse.model_validate(assistant_msg)
        else:
            now = datetime.now(timezone.utc)
            user_dto = MessageResponse(
                id=uuid.uuid4(),
                conversation_id=conversation_id,
                role=MessageRole.USER,
                content=user_question,
                citations_json=[],
                abstained=False,
                rag_metadata_json={},
                created_at=now,
                updated_at=now,
            )
            assistant_dto = MessageResponse(
                id=uuid.uuid4(),
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=abstention_reason,
                citations_json=[],
                abstained=True,
                rag_metadata_json=rag_meta,
                created_at=now,
                updated_at=now,
            )

        return ChatTurnResponse(
            conversation_id=conversation_id,
            user_message=user_dto,
            assistant_message=assistant_dto,
            answer=answer,
            telemetry=telemetry,
        )

    def answer_question(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        request: ChatTurnRequest,
        actor_user_id: uuid.UUID | None = None,
        persist: bool = True,
    ) -> ChatTurnResponse:
        """Execute the full internal RAG workflow for a single conversation turn."""
        convo = self._conversation_service.get_conversation_model(
            db=db,
            conversation_id=conversation_id,
            actor_user_id=actor_user_id,
        )
        strategy = request.retrieval_strategy or RetrievalStrategy.HYBRID
        require_embedded = strategy_requires_embeddings(strategy)
        embedding_model = self._settings.resolved_embedding_model
        generation_model = self._settings.resolved_chat_model

        # 1. Validate and resolve document scope (explicit [] never becomes unrestricted).
        effective_doc_ids, empty_scope_reason = self._resolve_effective_scope(
            db=db,
            request_document_ids=request.document_ids,
            conversation_scope_ids=convo.document_scope_ids or [],
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
        )
        if empty_scope_reason is not None or not effective_doc_ids:
            reason = empty_scope_reason or "No eligible documents are in scope."
            telemetry = RagMetadataSummary(
                retrieval_strategy=strategy,
                embedding_model=embedding_model,
                generation_model=generation_model,
                qa_prompt_version=GROUNDED_QA_PROMPT_VERSION,
            )
            return self._build_abstained_turn_result(
                db=db,
                conversation_id=convo.id,
                user_question=request.question,
                abstention_reason=reason,
                telemetry=telemetry,
                actor_user_id=actor_user_id,
                persist=persist,
            )

        # 2. Load bounded conversation history & contextualize follow-up queries.
        history = self._conversation_service.get_bounded_history(
            db=db,
            conversation_id=convo.id,
            max_turns=self._settings.RAG_MAX_HISTORY_TURNS,
            actor_user_id=actor_user_id,
        )
        (
            retrieval_query,
            rewritten_query,
            ctx_prompt_version,
            ctx_usage,
            _ctx_latency_ms,
        ) = self._contextualize_if_needed(
            question=request.question,
            history=history,
            conversation_id=convo.id,
        )

        # 3-7. Execute retrieval, Neon hydration, Gemini grounded generation, and citation checks.
        grounded_answer, telemetry = self._run_grounded_pipeline(
            db=db,
            question=request.question,
            retrieval_query=retrieval_query,
            strategy=strategy,
            effective_doc_ids=effective_doc_ids,
            top_k=request.top_k,
            history=history,
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
            rewritten_query=rewritten_query,
            ctx_prompt_version=ctx_prompt_version,
            ctx_usage=ctx_usage,
        )

        if grounded_answer.abstained:
            reason = grounded_answer.abstention_reason or "Insufficient evidence in retrieved research papers."
            return self._build_abstained_turn_result(
                db=db,
                conversation_id=convo.id,
                user_question=request.question,
                abstention_reason=reason,
                telemetry=telemetry,
                actor_user_id=actor_user_id,
                persist=persist,
            )

        answer_sections = grounded_answer.answer_sections
        citations = grounded_answer.citations
        citations_json = [c.model_dump(mode="json") for c in citations]
        rag_meta = {
            **telemetry.model_dump(mode="json"),
            "grounded": True,
            "answer_sections": answer_sections.model_dump(mode="json"),
        }

        if persist:
            user_msg, assistant_msg = self._conversation_service.persist_chat_turn(
                db=db,
                conversation_id=convo.id,
                user_question=request.question,
                assistant_content=answer_sections.explanation,
                citations_json=citations_json,
                abstained=False,
                rag_metadata_json=rag_meta,
                actor_user_id=actor_user_id,
            )
            user_dto = MessageResponse.model_validate(user_msg)
            assistant_dto = MessageResponse.model_validate(assistant_msg)
        else:
            now = datetime.now(timezone.utc)
            user_dto = MessageResponse(
                id=uuid.uuid4(),
                conversation_id=convo.id,
                role=MessageRole.USER,
                content=request.question,
                citations_json=[],
                abstained=False,
                rag_metadata_json={},
                created_at=now,
                updated_at=now,
            )
            assistant_dto = MessageResponse(
                id=uuid.uuid4(),
                conversation_id=convo.id,
                role=MessageRole.ASSISTANT,
                content=answer_sections.explanation,
                citations_json=citations_json,
                abstained=False,
                rag_metadata_json=rag_meta,
                created_at=now,
                updated_at=now,
            )

        logger.info(
            "RAG turn completed",
            extra={
                "extra_fields": {
                    "conversation_id": str(convo.id),
                    "strategy": strategy.value,
                    "abstained": False,
                    "citations_count": len(citations),
                    "retrieval_latency_ms": telemetry.retrieval_latency_ms,
                    "generation_latency_ms": telemetry.generation_latency_ms,
                    "total_tokens": telemetry.total_tokens,
                }
            },
        )
        return ChatTurnResponse(
            conversation_id=convo.id,
            user_message=user_dto,
            assistant_message=assistant_dto,
            answer=grounded_answer,
            telemetry=telemetry,
        )

    def _run_grounded_pipeline(
        self,
        *,
        db: Session,
        question: str,
        retrieval_query: str,
        strategy: RetrievalStrategy,
        effective_doc_ids: list[uuid.UUID],
        top_k: int,
        history: Sequence[MessageResponse],
        actor_user_id: uuid.UUID | None,
        require_embedded: bool,
        rewritten_query: str | None = None,
        ctx_prompt_version: str | None = None,
        ctx_usage: dict[str, int] | None = None,
        hydrated_out: list[HydratedChunk] | None = None,
    ) -> tuple[GroundedAnswerResponse, RagMetadataSummary]:
        """Run shared retrieval, Neon hydration, Gemini QA, and citation verification."""
        usage = ctx_usage or {}
        embedding_model = self._settings.resolved_embedding_model
        generation_model = self._settings.resolved_chat_model

        candidates, timings = self._retrieve_candidates(
            db=db,
            query=retrieval_query,
            strategy=strategy,
            document_ids=effective_doc_ids,
            top_k=top_k,
        )
        if not candidates:
            reason = "No relevant passages were retrieved from the selected papers."
            telemetry = RagMetadataSummary(
                retrieval_strategy=strategy,
                embedding_model=embedding_model,
                generation_model=generation_model,
                contextualize_prompt_version=ctx_prompt_version,
                qa_prompt_version=GROUNDED_QA_PROMPT_VERSION,
                rewritten_query=rewritten_query,
                retrieval_latency_ms=float(timings["retrieval_latency_ms"] or 0.0),
                embed_latency_ms=timings["embed_latency_ms"],
                dense_search_latency_ms=timings["dense_search_latency_ms"],
                bm25_search_latency_ms=timings["bm25_search_latency_ms"],
                fusion_latency_ms=timings["fusion_latency_ms"],
                prompt_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                total_tokens=usage.get("total_tokens", 0),
            )
            return (
                GroundedAnswerResponse(
                    abstained=True,
                    abstention_reason=reason,
                    grounded=False,
                    answer_sections=AnswerSectionsResponse(
                        direct_evidence=[],
                        explanation="",
                        conflicts_or_gaps=None,
                    ),
                    citations=[],
                ),
                telemetry,
            )

        hydrated_chunks = self._hydration_service.hydrate(
            db=db,
            candidates=candidates,
            allowed_document_ids=effective_doc_ids,
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
        )
        if hydrated_out is not None and hydrated_chunks:
            hydrated_out.extend(hydrated_chunks)
        if not hydrated_chunks:
            reason = "No eligible passages could be verified in the selected papers."
            telemetry = RagMetadataSummary(
                retrieval_strategy=strategy,
                embedding_model=embedding_model,
                generation_model=generation_model,
                contextualize_prompt_version=ctx_prompt_version,
                qa_prompt_version=GROUNDED_QA_PROMPT_VERSION,
                rewritten_query=rewritten_query,
                retrieval_latency_ms=float(timings["retrieval_latency_ms"] or 0.0),
                embed_latency_ms=timings["embed_latency_ms"],
                dense_search_latency_ms=timings["dense_search_latency_ms"],
                bm25_search_latency_ms=timings["bm25_search_latency_ms"],
                fusion_latency_ms=timings["fusion_latency_ms"],
                retrieved_chunks_count=len(candidates),
                hydrated_chunks_count=0,
                prompt_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                total_tokens=usage.get("total_tokens", 0),
            )
            return (
                GroundedAnswerResponse(
                    abstained=True,
                    abstention_reason=reason,
                    grounded=False,
                    answer_sections=AnswerSectionsResponse(
                        direct_evidence=[],
                        explanation="",
                        conflicts_or_gaps=None,
                    ),
                    citations=[],
                ),
                telemetry,
            )

        hydrated_by_cid: dict[str, HydratedChunk] = {}
        all_prompt_chunks: list[EvidencePromptChunk] = []
        for idx, hchunk in enumerate(hydrated_chunks, start=1):
            cid = f"C{idx}"
            hydrated_by_cid[cid] = hchunk
            all_prompt_chunks.append(
                EvidencePromptChunk(
                    citation_id=cid,
                    document_id=str(hchunk.document_id),
                    page_number=hchunk.page_number,
                    content=hchunk.content,
                    title=hchunk.document_title,
                    section_name=hchunk.section_name,
                    authors=hchunk.authors,
                    publication_year=hchunk.publication_year,
                )
            )

        _formatted_preview, budgeted_prompt_chunks = build_grounded_qa_contents(
            question=question,
            evidence_chunks=all_prompt_chunks,
            chat_history=history,
            max_history_turns=self._settings.RAG_MAX_HISTORY_TURNS,
            max_chunks=self._settings.RAG_MAX_CONTEXT_CHUNKS,
            max_chars=self._settings.RAG_MAX_CONTEXT_CHARS,
        )
        budgeted_cids = {chunk.citation_id for chunk in budgeted_prompt_chunks}
        context_chars_used = sum(len(chunk.content) for chunk in budgeted_prompt_chunks)

        gen_result = self._generation_provider.generate_grounded_answer(
            question=question,
            evidence_chunks=budgeted_prompt_chunks,
            chat_history=history,
        )

        prompt_tokens = usage.get("prompt_tokens", 0) + gen_result.usage.get("prompt_tokens", 0)
        output_tokens = usage.get("output_tokens", 0) + gen_result.usage.get("output_tokens", 0)
        total_tokens = usage.get("total_tokens", 0) + gen_result.usage.get("total_tokens", 0)

        telemetry = RagMetadataSummary(
            retrieval_strategy=strategy,
            embedding_model=embedding_model,
            generation_model=gen_result.model or generation_model,
            contextualize_prompt_version=ctx_prompt_version,
            qa_prompt_version=gen_result.prompt_version,
            rewritten_query=rewritten_query,
            retrieval_latency_ms=float(timings["retrieval_latency_ms"] or 0.0),
            embed_latency_ms=timings["embed_latency_ms"],
            dense_search_latency_ms=timings["dense_search_latency_ms"],
            bm25_search_latency_ms=timings["bm25_search_latency_ms"],
            fusion_latency_ms=timings["fusion_latency_ms"],
            generation_latency_ms=gen_result.latency_ms,
            retrieved_chunks_count=len(candidates),
            hydrated_chunks_count=len(hydrated_chunks),
            context_chunks_used=len(budgeted_prompt_chunks),
            context_chars_used=context_chars_used,
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )

        if gen_result.answer.abstained:
            reason = (
                gen_result.answer.abstention_reason
                or gen_result.answer.explanation
                or "Insufficient evidence in retrieved research papers."
            )
            return (
                GroundedAnswerResponse(
                    abstained=True,
                    abstention_reason=reason,
                    grounded=False,
                    answer_sections=AnswerSectionsResponse(
                        direct_evidence=[],
                        explanation="",
                        conflicts_or_gaps=None,
                    ),
                    citations=[],
                ),
                telemetry,
            )

        allowed_doc_set = set(effective_doc_ids)
        verified_cids: list[str] = []
        seen_cids: set[str] = set()
        for raw_cid in gen_result.used_citation_ids:
            cid = raw_cid.strip()
            if cid not in budgeted_cids or cid not in hydrated_by_cid:
                raise AppError(
                    f"Citation '{cid}' failed verification against context budget.",
                    code="CITATION_VERIFICATION_FAILED",
                    status_code=502,
                )
            if hydrated_by_cid[cid].document_id not in allowed_doc_set:
                raise AppError(
                    f"Citation '{cid}' belongs to an unauthorized document scope.",
                    code="CITATION_VERIFICATION_FAILED",
                    status_code=502,
                )
            if cid not in seen_cids:
                seen_cids.add(cid)
                verified_cids.append(cid)

        for item in gen_result.answer.direct_evidence:
            if not item.citation_ids or any(cid not in budgeted_cids for cid in item.citation_ids):
                raise AppError(
                    "Direct evidence item contains unverified citation IDs.",
                    code="CITATION_VERIFICATION_FAILED",
                    status_code=502,
                )

        if not verified_cids or not gen_result.answer.direct_evidence:
            raise AppError(
                "Grounded answer contained no verifiable supporting citations.",
                code="CITATION_VERIFICATION_FAILED",
                status_code=502,
            )

        claims_by_cid: dict[str, list[str]] = defaultdict(list)
        for item in gen_result.answer.direct_evidence:
            for raw_cid in item.citation_ids:
                cid_clean = raw_cid.strip()
                if cid_clean in budgeted_cids:
                    claims_by_cid[cid_clean].append(item.statement)

        for expl_sentence in _SENTENCE_SPLIT_RE.split(gen_result.answer.explanation or ""):
            for cid in verified_cids:
                if f"[{cid}]" in expl_sentence and not claims_by_cid.get(cid):
                    claims_by_cid[cid].append(expl_sentence)

        citations = [
            CitationSourceMetadata(
                citation_id=cid,
                chunk_id=hydrated_by_cid[cid].chunk_id,
                document_id=hydrated_by_cid[cid].document_id,
                document_title=hydrated_by_cid[cid].document_title,
                original_filename=hydrated_by_cid[cid].original_filename,
                authors=hydrated_by_cid[cid].authors,
                publication_year=hydrated_by_cid[cid].publication_year,
                page_number=hydrated_by_cid[cid].page_number,
                section_name=hydrated_by_cid[cid].section_name,
                chunk_index=hydrated_by_cid[cid].chunk_index,
                excerpt=build_deterministic_excerpt(
                    hydrated_by_cid[cid].content,
                    query=retrieval_query,
                    claim_texts=claims_by_cid.get(cid, ()),
                ),
                retrieval_sources=hydrated_by_cid[cid].retrieval_sources,
                dense_score=hydrated_by_cid[cid].dense_score,
                bm25_score=hydrated_by_cid[cid].bm25_score,
                rrf_score=hydrated_by_cid[cid].rrf_score,
                verified=True,
            )
            for cid in verified_cids
        ]

        answer_sections = AnswerSectionsResponse(
            direct_evidence=[
                DirectEvidenceCitation(
                    statement=item.statement,
                    citation_ids=list(item.citation_ids),
                )
                for item in gen_result.answer.direct_evidence
            ],
            explanation=gen_result.answer.explanation,
            conflicts_or_gaps=gen_result.answer.conflicts_or_gaps,
        )

        return (
            GroundedAnswerResponse(
                abstained=False,
                abstention_reason=None,
                grounded=True,
                answer_sections=answer_sections,
                citations=citations,
            ),
            telemetry,
        )

    def _compare_single_paper(
        self,
        *,
        db: Session,
        document_id: uuid.UUID,
        query_text: str,
        strategy: RetrievalStrategy,
        top_k: int,
        actor_user_id: uuid.UUID | None,
    ) -> ComparePaperResult:
        """Extract strictly scoped, citation-verified evidence for one paper slot."""
        doc = db.get(Document, document_id)
        if doc is None or (
            actor_user_id is not None and doc.owner_id != actor_user_id
        ):
            raise ResourceNotFoundError(
                f"Document '{document_id}' not found.",
                details={"document_id": str(document_id)},
            )

        require_embedded = strategy_requires_embeddings(strategy)
        effective_doc_ids, empty_scope_reason = self._resolve_effective_scope(
            db=db,
            request_document_ids=[document_id],
            conversation_scope_ids=[],
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
        )
        fallback_telemetry = RagMetadataSummary(
            retrieval_strategy=strategy,
            embedding_model=self._settings.resolved_embedding_model,
            generation_model=self._settings.resolved_chat_model,
            qa_prompt_version=GROUNDED_QA_PROMPT_VERSION,
        )

        if empty_scope_reason is not None or not effective_doc_ids:
            return ComparePaperResult(
                document_id=doc.id,
                document_title=doc.title,
                original_filename=doc.original_filename,
                authors=doc.authors,
                publication_year=doc.publication_year,
                answer=GroundedAnswerResponse(
                    abstained=True,
                    abstention_reason=empty_scope_reason
                    or "Insufficient evidence: document is not yet eligible for retrieval.",
                    grounded=False,
                    answer_sections=AnswerSectionsResponse(
                        direct_evidence=[],
                        explanation="",
                        conflicts_or_gaps=None,
                    ),
                    citations=[],
                ),
                telemetry=fallback_telemetry,
            )

        try:
            answer, telemetry = self._run_grounded_pipeline(
                db=db,
                question=query_text,
                retrieval_query=query_text,
                strategy=strategy,
                effective_doc_ids=effective_doc_ids,
                top_k=top_k,
                history=(),
                actor_user_id=actor_user_id,
                require_embedded=require_embedded,
            )
        except AppError as exc:
            if exc.code not in {"CITATION_VERIFICATION_FAILED", "GEMINI_INVALID_CITATIONS"}:
                raise
            answer = GroundedAnswerResponse(
                abstained=True,
                abstention_reason="Insufficient verifiable evidence in the selected paper for this dimension.",
                grounded=False,
                answer_sections=AnswerSectionsResponse(
                    direct_evidence=[],
                    explanation="",
                    conflicts_or_gaps=None,
                ),
                citations=[],
            )
            telemetry = fallback_telemetry

        return ComparePaperResult(
            document_id=doc.id,
            document_title=doc.title,
            original_filename=doc.original_filename,
            authors=doc.authors,
            publication_year=doc.publication_year,
            answer=answer,
            telemetry=telemetry,
        )

    def compare_documents(
        self,
        *,
        db: Session,
        request: CompareRequest,
        actor_user_id: uuid.UUID | None = None,
    ) -> CompareResponse:
        """Compare two papers independently on a structured dimension without persisting chat history."""
        strategy = request.retrieval_strategy or RetrievalStrategy.HYBRID
        dimension_label, query_text = COMPARISON_DIMENSION_SPECS[request.dimension]

        paper_1 = self._compare_single_paper(
            db=db,
            document_id=request.paper_1_id,
            query_text=query_text,
            strategy=strategy,
            top_k=request.top_k,
            actor_user_id=actor_user_id,
        )
        paper_2 = self._compare_single_paper(
            db=db,
            document_id=request.paper_2_id,
            query_text=query_text,
            strategy=strategy,
            top_k=request.top_k,
            actor_user_id=actor_user_id,
        )

        return CompareResponse(
            dimension=request.dimension,
            dimension_label=dimension_label,
            query_used=query_text,
            paper_1=paper_1,
            paper_2=paper_2,
        )

    def evaluate_query_stateless(
        self,
        *,
        db: Session,
        question: str,
        document_ids: Sequence[uuid.UUID] | None = None,
        retrieval_strategy: RetrievalStrategy | None = None,
        top_k: int | None = None,
        actor_user_id: uuid.UUID | None = None,
    ) -> tuple[GroundedAnswerResponse, RagMetadataSummary, list[HydratedChunk]]:
        """Run production RAG pipeline for offline/benchmark evaluation without persisting chat history."""
        strategy = retrieval_strategy or RetrievalStrategy.HYBRID
        resolved_top_k = top_k if top_k is not None else self._settings.RETRIEVAL_TOP_K
        require_embedded = strategy_requires_embeddings(strategy)
        effective_doc_ids, empty_scope_reason = self._resolve_effective_scope(
            db=db,
            request_document_ids=document_ids,
            conversation_scope_ids=[],
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
        )
        if empty_scope_reason is not None or not effective_doc_ids:
            reason = empty_scope_reason or "No eligible documents are in scope."
            telemetry = RagMetadataSummary(
                retrieval_strategy=strategy,
                embedding_model=self._settings.resolved_embedding_model,
                generation_model=self._settings.resolved_chat_model,
                qa_prompt_version=GROUNDED_QA_PROMPT_VERSION,
            )
            return (
                GroundedAnswerResponse(
                    abstained=True,
                    abstention_reason=reason,
                    grounded=False,
                    answer_sections=AnswerSectionsResponse(
                        direct_evidence=[],
                        explanation="",
                        conflicts_or_gaps=None,
                    ),
                    citations=[],
                ),
                telemetry,
                [],
            )

        hydrated_chunks: list[HydratedChunk] = []
        answer, telemetry = self._run_grounded_pipeline(
            db=db,
            question=question,
            retrieval_query=question,
            strategy=strategy,
            effective_doc_ids=effective_doc_ids,
            top_k=resolved_top_k,
            history=(),
            actor_user_id=actor_user_id,
            require_embedded=require_embedded,
            hydrated_out=hydrated_chunks,
        )
        return answer, telemetry, hydrated_chunks
