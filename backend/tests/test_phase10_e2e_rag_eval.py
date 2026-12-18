"""Offline mocked unit tests for Phase 10.1 end-to-end RAG evaluation infrastructure."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError
from app.database.base import Base
from app.database.session import build_engine, reset_engine
from app.models import (
    Conversation,
    Document,
    DocumentChunk,
    EmbeddingStatus,
    Message,
    ProcessingStatus,
)
from app.rag.bm25 import BM25Retriever
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.llm import GeminiGenerationProvider
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantCollectionInfo, QdrantVectorStore, VectorSearchHit
from app.schemas.chat import (
    AnswerSectionsResponse,
    CitationSourceMetadata,
    DirectEvidenceCitation,
    GroundedAnswerResponse,
    RetrievalStrategy,
)
from app.services.rag_service import RagService
from evaluation.datasets.schema import (
    BenchmarkQuestion,
    DifficultyLevel,
    QuestionCategory,
    RelevanceGrade,
    ReviewStatus,
)
from evaluation.experiments.baseline_dense_eval import FROZEN_BENCHMARK_SHA256, compute_sha256_upper
from evaluation.experiments.phase10_e2e_rag_eval import (
    Phase10EvalConfig,
    load_and_verify_full_benchmark,
    run_phase10_evaluation,
)
from evaluation.metrics.rag_eval_metrics import (
    ModelTokenPricing,
    aggregate_phase10_results,
    calculate_api_cost_usd,
    evaluate_citation_quality,
    evaluate_faithfulness,
    evaluate_question_abstention,
)


class _ScriptedGenAIClient:
    """Deterministic fake google-genai client scripted by query keywords."""

    def __init__(self, responder) -> None:
        self._responder = responder
        self.embed_calls: list[str] = []
        self.generate_calls: list[str] = []
        self.models = self

    def embed_content(self, *, model: str, contents: list[str], config: object):
        self.embed_calls.extend(contents)
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[1.0] + [0.0] * 383, statistics=None)
                for _ in contents
            ]
        )

    def generate_content(self, *, model: str, contents: str, config: object):
        self.generate_calls.append(contents)
        payload = self._responder(contents)
        text = json.dumps(payload)
        return SimpleNamespace(
            text=text,
            candidates=[
                SimpleNamespace(
                    finish_reason="STOP",
                    content=SimpleNamespace(parts=[SimpleNamespace(text=text)]),
                )
            ],
            prompt_feedback=None,
            usage_metadata=SimpleNamespace(
                prompt_token_count=120,
                candidates_token_count=45,
                total_token_count=165,
                thoughts_token_count=0,
            ),
        )


class _OfflineVectorStore(QdrantVectorStore):
    """Fake Qdrant store returning seeded chunk hits without network access."""

    def __init__(self, settings: Settings, chunks: list[DocumentChunk]) -> None:
        super().__init__(settings)
        self._chunks = chunks

    def inspect_collections(self) -> tuple[bool, list[QdrantCollectionInfo], str | None]:
        return (
            True,
            [
                QdrantCollectionInfo(
                    collection_name="researchlens_gemini_embedding_001_384",
                    model_name="gemini-embedding-001",
                    expected_dimension=384,
                    exists=True,
                    actual_dimension=384,
                    dimension_valid=True,
                    vectors_count=len(self._chunks),
                    status="green",
                )
            ],
            None,
        )

    def search_vectors(self, *, spec, query_vector, document_ids=None, limit=10) -> list[VectorSearchHit]:
        allowed = {str(d) for d in (document_ids or [])}
        hits: list[VectorSearchHit] = []
        for ch in self._chunks:
            if allowed and str(ch.document_id) not in allowed:
                continue
            hits.append(
                VectorSearchHit(
                    point_id=str(ch.id),
                    score=0.91,
                    chunk_id=str(ch.id),
                    document_id=str(ch.document_id),
                    page_number=ch.page_number,
                    chunk_index=ch.chunk_index,
                    title="Seeded Paper",
                    section_name=ch.section_name,
                    embedding_model="gemini-embedding-001",
                    metadata={},
                )
            )
        return hits[:limit]


def _make_answerable_question(doc_id: uuid.UUID, chunk_id: uuid.UUID) -> BenchmarkQuestion:
    return BenchmarkQuestion(
        question_id="rl-test-1",
        question="What ROC-AUC and F1 did the Ensemble achieve?",
        relevant_document_ids=[doc_id],
        relevant_chunk_ids=[chunk_id],
        relevant_page_numbers=[13],
        relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
        question_category=QuestionCategory.NUMERICAL_RESULT,
        expected_answer="Ensemble achieved ROC-AUC 0.9725 and F1 0.9690.",
        difficulty=DifficultyLevel.MEDIUM,
        review_status=ReviewStatus.APPROVED,
        reviewer="human-reviewer",
    )


def _make_unanswerable_question() -> BenchmarkQuestion:
    return BenchmarkQuestion(
        question_id="rl-test-unans",
        question="What precision did GNNs achieve on TEP?",
        relevant_document_ids=[],
        relevant_chunk_ids=[],
        relevant_page_numbers=[],
        relevance_grade=RelevanceGrade.IRRELEVANT,
        question_category=QuestionCategory.UNANSWERABLE,
        expected_answer="Unanswerable: insufficient evidence in the provided papers.",
        difficulty=DifficultyLevel.HARD,
        review_status=ReviewStatus.APPROVED,
        reviewer="human-reviewer",
    )


def test_frozen_benchmark_hash_verification_and_read_only_loading(tmp_path: Path) -> None:
    bench_path = Path("evaluation/datasets/benchmark_v1.json")
    dataset, sha = load_and_verify_full_benchmark(
        bench_path,
        expected_sha256=FROZEN_BENCHMARK_SHA256,
        require_frozen_v1_counts=True,
    )
    assert sha == FROZEN_BENCHMARK_SHA256
    assert len(dataset.questions) == 40
    assert sum(1 for q in dataset.questions if q.question_category == QuestionCategory.UNANSWERABLE) == 5

    # Modified copy must fail SHA-256 verification cleanly
    tampered = tmp_path / "tampered.json"
    tampered.write_text(bench_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_and_verify_full_benchmark(tampered, expected_sha256=FROZEN_BENCHMARK_SHA256)

    assert compute_sha256_upper(bench_path) == FROZEN_BENCHMARK_SHA256


def test_faithfulness_and_citation_metrics_detect_unsupported_claims_and_invalid_citations() -> None:
    doc_id = uuid.uuid4()
    chunk_id = uuid.uuid4()
    other_chunk_id = uuid.uuid4()
    q = _make_answerable_question(doc_id, chunk_id)

    retrieved_text = "Table 4 reports Ensemble ROC-AUC 0.9725 and F1 0.9690 on evaluation samples."
    unrelated_text = "Cyber-physical power plant reservoir pool telemetry synchronization details."

    # 1. Grounded & well-cited case
    good_ans = GroundedAnswerResponse(
        abstained=False,
        grounded=True,
        answer_sections=AnswerSectionsResponse(
            direct_evidence=[
                DirectEvidenceCitation(
                    statement="Ensemble achieved ROC-AUC 0.9725 and F1 0.9690.",
                    citation_ids=["C1"],
                )
            ],
            explanation="Table 4 shows Ensemble ROC-AUC 0.9725 and F1 0.9690 [C1].",
        ),
        citations=[
            CitationSourceMetadata(
                citation_id="C1",
                chunk_id=chunk_id,
                document_id=doc_id,
                page_number=13,
                chunk_index=0,
                excerpt="Table 4 reports Ensemble ROC-AUC 0.9725 and F1 0.9690.",
                verified=True,
            )
        ],
    )
    good_faith = evaluate_faithfulness(
        answer=good_ans,
        retrieved_chunk_texts=[retrieved_text],
        cited_chunk_texts_by_id={"C1": retrieved_text},
    )
    assert good_faith.faithfulness_ratio == 1.0
    assert good_faith.unsupported_claims == 0
    good_cit = evaluate_citation_quality(
        question=q,
        answer=good_ans,
        hydrated_chunk_ids={str(chunk_id)},
        cited_chunk_texts_by_id={"C1": retrieved_text},
        faithfulness=good_faith,
    )
    assert good_cit.invalid_citations_count == 0
    assert good_cit.missing_citations_count == 0
    assert good_cit.citation_chunk_precision == 1.0
    assert good_cit.citation_claim_support_rate == 1.0

    # 2. Unsupported numeric claim + unverified/invalid citation + citation-to-claim mismatch
    bad_ans = GroundedAnswerResponse(
        abstained=False,
        grounded=True,
        answer_sections=AnswerSectionsResponse(
            direct_evidence=[
                DirectEvidenceCitation(
                    statement="Ensemble achieved ROC-AUC 0.9999 and F1 0.9690.",
                    citation_ids=["C1"],
                ),
                DirectEvidenceCitation(
                    statement="Latency dropped by 88% in production.",
                    citation_ids=["C99"],
                ),
            ],
            explanation="Unsupported summary claim without any inline citation.",
        ),
        citations=[
            CitationSourceMetadata(
                citation_id="C1",
                chunk_id=other_chunk_id,
                document_id=doc_id,
                page_number=4,
                chunk_index=1,
                excerpt=unrelated_text,
                verified=False,  # Invalid because not verified and wrong content!
            )
        ],
    )
    bad_faith = evaluate_faithfulness(
        answer=bad_ans,
        retrieved_chunk_texts=[retrieved_text, unrelated_text],
        cited_chunk_texts_by_id={"C1": unrelated_text},
    )
    assert bad_faith.unsupported_claims >= 2
    assert bad_faith.faithfulness_ratio < 0.5

    bad_cit = evaluate_citation_quality(
        question=q,
        answer=bad_ans,
        hydrated_chunk_ids={str(chunk_id), str(other_chunk_id)},
        cited_chunk_texts_by_id={"C1": unrelated_text},
        faithfulness=bad_faith,
    )
    assert bad_cit.invalid_citations_count == 1
    assert bad_cit.missing_citations_count >= 2
    assert bad_cit.citation_claim_support_rate == 0.0


def test_abstention_metrics_cover_correct_false_unsupported_and_incorrect_abstention() -> None:
    doc_id = uuid.uuid4()
    chunk_id = uuid.uuid4()
    ans_q = _make_answerable_question(doc_id, chunk_id)
    unans_q = _make_unanswerable_question()

    # Correct abstention on unanswerable
    abs_good = evaluate_question_abstention(
        question=unans_q,
        answer=GroundedAnswerResponse(
            abstained=True,
            abstention_reason="TEP is not evaluated.",
            grounded=False,
            answer_sections=AnswerSectionsResponse(),
            citations=[],
        ),
    )
    assert abs_good.correct_abstention is True
    assert abs_good.false_answer is False
    assert abs_good.unsupported_answer is False

    # False answer on unanswerable
    abs_false = evaluate_question_abstention(
        question=unans_q,
        answer=GroundedAnswerResponse(
            abstained=False,
            grounded=True,
            answer_sections=AnswerSectionsResponse(explanation="GNN achieved 0.91 F1."),
            citations=[],
        ),
    )
    assert abs_false.correct_abstention is False
    assert abs_false.false_answer is True
    assert abs_false.unsupported_answer is True

    # Incorrect abstention on answerable
    abs_miss = evaluate_question_abstention(
        question=ans_q,
        answer=GroundedAnswerResponse(
            abstained=True,
            abstention_reason="Missed evidence.",
            grounded=False,
            answer_sections=AnswerSectionsResponse(),
            citations=[],
        ),
    )
    assert abs_miss.incorrect_abstention is True


def test_runner_stateless_partial_failure_retry_and_reporting(tmp_path: Path) -> None:
    reset_engine()
    db_path = tmp_path / "phase10_unit.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    settings = Settings(
        _env_file=None,
        DATABASE_URL=db_url,
        GEMINI_API_KEY="test-key",
        GEMINI_MAX_RETRIES=0,
    )
    engine = build_engine(db_url)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    doc = Document(
        filename="erkek2026.pdf",
        original_filename="erkek2026.pdf",
        file_hash="c" * 64,
        file_size=1234,
        title="Hydroelectric Digital Twin Ensemble",
        total_pages=18,
        total_chunks=1,
        processing_status=ProcessingStatus.COMPLETED,
        storage_path="docs/erkek2026.pdf",
        embedding_status=EmbeddingStatus.COMPLETED,
        embedding_model="gemini-embedding-001",
        embedding_collection="researchlens_gemini_embedding_001_384",
        embedded_chunks_count=1,
    )
    with TestingSession() as db:
        db.add(doc)
        db.flush()
        chunk = DocumentChunk(
            document_id=doc.id,
            chunk_index=0,
            page_number=13,
            section_name="Table 4",
            content="Table 4 reports Ensemble ROC-AUC 0.9725, F1 0.9690, FAR 5.30%, Accuracy 0.9710.",
            character_count=83,
            token_count=15,
        )
        db.add(chunk)
        db.commit()
        doc_id = doc.id
        chunk_id = chunk.id

    # Create a 3-question mini benchmark preserving exact schema (2 answerable + 1 unanswerable)
    q1 = _make_answerable_question(doc_id, chunk_id)
    q2 = BenchmarkQuestion(
        question_id="rl-test-2",
        question="What FAR did the Ensemble achieve?",
        relevant_document_ids=[doc_id],
        relevant_chunk_ids=[chunk_id],
        relevant_page_numbers=[13],
        relevance_grade=RelevanceGrade.RELEVANT,
        question_category=QuestionCategory.FACTUAL,
        expected_answer="The Ensemble achieved FAR 5.30%.",
        difficulty=DifficultyLevel.EASY,
        review_status=ReviewStatus.APPROVED,
        reviewer="human-reviewer",
    )
    q3 = _make_unanswerable_question()
    bench_file = tmp_path / "mini_benchmark.json"
    bench_payload = {
        "dataset_name": "mini-phase10",
        "dataset_version": "1.0.0",
        "questions": [json.loads(q.model_dump_json()) for q in (q1, q2, q3)],
    }
    bench_file.write_text(json.dumps(bench_payload, indent=2), encoding="utf-8")
    mini_sha = compute_sha256_upper(bench_file)

    fail_state = {"fail_q2": True}

    def responder(contents: str) -> dict:
        if "What precision did GNNs achieve" in contents:
            return {
                "abstained": True,
                "abstention_reason": "No GNN or TEP benchmark results exist in the papers.",
                "direct_evidence": [],
                "explanation": "Insufficient evidence.",
                "conflicts_or_gaps": None,
            }
        if "What FAR did the Ensemble achieve" in contents and fail_state["fail_q2"]:
            raise AppError("Simulated upstream failure", code="GEMINI_API_ERROR", status_code=502)
        return {
            "abstained": False,
            "abstention_reason": None,
            "direct_evidence": [
                {
                    "statement": "Table 4 reports Ensemble ROC-AUC 0.9725, F1 0.9690, and FAR 5.30%.",
                    "citation_ids": ["C1"],
                }
            ],
            "explanation": "In Table 4, the Ensemble achieved ROC-AUC 0.9725, F1 0.9690, and FAR 5.30% [C1].",
            "conflicts_or_gaps": None,
        }

    fake_client = _ScriptedGenAIClient(responder)
    emb_service = EmbeddingService(settings)
    emb_service.register_provider(
        "gemini-embedding-001",
        GeminiEmbeddingProvider(get_embedding_model_spec("gemini-embedding-001"), api_key="k", client=fake_client),
    )
    vector_store = _OfflineVectorStore(settings, [chunk])
    bm25 = BM25Retriever(settings)
    gen_provider = GeminiGenerationProvider(settings, client=fake_client)
    rag_service = RagService(
        settings=settings,
        embedding_service=emb_service,
        vector_store=vector_store,
        bm25_retriever=bm25,
        generation_provider=gen_provider,
        allow_unscoped_workspace_search=True,
    )

    results_dir = tmp_path / "phase10_out"
    with TestingSession() as db:
        agg_partial = run_phase10_evaluation(
            db=db,
            rag_service=rag_service,
            config=Phase10EvalConfig(
                benchmark_path=bench_file,
                expected_sha256=mini_sha,
                results_dir=results_dir,
                retrieval_strategy=RetrievalStrategy.HYBRID,
                require_frozen_v1_counts=False,
                inter_question_delay_seconds=0.0,
            ),
        )
        # Ensure zero synthetic chat conversations were created!
        assert db.query(Conversation).count() == 0
        assert db.query(Message).count() == 0

    assert agg_partial["aggregated"]["execution_summary"]["succeeded"] == 2
    assert agg_partial["aggregated"]["execution_summary"]["failed"] == 1
    assert agg_partial["aggregated"]["errors"][0]["question_id"] == "rl-test-2"
    assert agg_partial["aggregated"]["abstention_quality"]["correct_abstention_rate"] == 1.0
    assert agg_partial["aggregated"]["token_and_cost"]["estimated_cost_usd"] is None

    # Verify all 5 output artifacts exist and human_review is PENDING_REVIEW
    artifacts = agg_partial["artifacts"]
    for path_str in artifacts.values():
        assert Path(path_str).exists()
    review_json = json.loads(Path(artifacts["human_review_json"]).read_text(encoding="utf-8"))
    assert len(review_json["items"]) == 3
    assert all(item["reviewer_decision"] == "PENDING_REVIEW" for item in review_json["items"])
    assert all(
        item["proposed_evaluation_scores"]["is_human_verified"] is False
        for item in review_json["items"]
    )

    # Retry failed question only (q1 and q3 should NOT invoke Gemini again)
    fail_state["fail_q2"] = False
    calls_before_retry = len(fake_client.generate_calls)
    with TestingSession() as db:
        agg_retried = run_phase10_evaluation(
            db=db,
            rag_service=rag_service,
            config=Phase10EvalConfig(
                benchmark_path=bench_file,
                expected_sha256=mini_sha,
                results_dir=results_dir,
                retrieval_strategy=RetrievalStrategy.HYBRID,
                require_frozen_v1_counts=False,
                retry_failed_from=Path(artifacts["per_question_json"]),
                inter_question_delay_seconds=0.0,
            ),
        )
    assert len(fake_client.generate_calls) == calls_before_retry + 1
    assert agg_retried["aggregated"]["execution_summary"]["succeeded"] == 3
    assert agg_retried["aggregated"]["execution_summary"]["failed"] == 0
    assert agg_retried["aggregated"]["retrieval_metrics"]["recall_at_1"] == 1.0

    # Budget safeguard halts remaining items cleanly as NOT_EXECUTED_BUDGET
    with TestingSession() as db:
        agg_budget = run_phase10_evaluation(
            db=db,
            rag_service=rag_service,
            config=Phase10EvalConfig(
                benchmark_path=bench_file,
                expected_sha256=mini_sha,
                results_dir=results_dir,
                retrieval_strategy=RetrievalStrategy.HYBRID,
                require_frozen_v1_counts=False,
                max_total_tokens_budget=150,
                inter_question_delay_seconds=0.0,
            ),
        )
    assert agg_budget["aggregated"]["execution_summary"]["succeeded"] == 1
    assert agg_budget["aggregated"]["execution_summary"]["not_executed"] == 2

    assert calculate_api_cost_usd(prompt_tokens=1000, output_tokens=500, pricing=None) is None
    assert calculate_api_cost_usd(
        prompt_tokens=1_000_000,
        output_tokens=1_000_000,
        pricing=ModelTokenPricing(input_usd_per_1m=0.1, output_usd_per_1m=0.4),
    ) == pytest.approx(0.5)

    reset_engine()
    engine.dispose()
