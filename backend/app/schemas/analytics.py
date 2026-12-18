"""Pydantic schemas for the Research Analytics overview endpoint."""

from datetime import datetime
import uuid

from pydantic import BaseModel, Field


class DocumentAnalyticsItem(BaseModel):
    """Per-document ingestion and embedding summary for analytics."""

    id: uuid.UUID
    title: str | None = None
    original_filename: str
    publication_year: int | None = None
    total_pages: int = Field(ge=0)
    total_chunks: int = Field(ge=0)
    embedded_chunks_count: int = Field(ge=0)
    processing_status: str
    embedding_status: str
    embedding_model: str | None = None
    embedding_collection: str | None = None
    created_at: datetime


class CorpusAnalyticsSummary(BaseModel):
    """Corpus counts derived directly from Neon PostgreSQL documents and chunks."""

    total_documents: int = Field(ge=0)
    completed_documents: int = Field(ge=0)
    embedded_documents: int = Field(ge=0)
    total_pages: int = Field(ge=0)
    total_chunks: int = Field(ge=0)
    actual_chunk_rows: int = Field(ge=0)
    embedded_chunks: int = Field(ge=0)
    processing_status_breakdown: dict[str, int] = Field(default_factory=dict)
    embedding_status_breakdown: dict[str, int] = Field(default_factory=dict)
    documents: list[DocumentAnalyticsItem] = Field(default_factory=list)


class QdrantCollectionAnalytics(BaseModel):
    """Qdrant Cloud collection status snapshot."""

    collection_name: str
    model_name: str
    exists: bool
    vectors_count: int = Field(ge=0)
    expected_dimension: int
    actual_dimension: int | None = None
    dimension_valid: bool | None = None
    status: str = "UNKNOWN"


class QdrantAnalyticsSummary(BaseModel):
    """Live Qdrant Cloud connectivity and collection summary."""

    connected: bool
    connection_mode: str
    error: str | None = None
    total_vectors: int = Field(ge=0)
    collections: list[QdrantCollectionAnalytics] = Field(default_factory=list)


class EmbeddingExperimentAnalyticsItem(BaseModel):
    """Single EmbeddingExperiment telemetry record from Neon."""

    id: uuid.UUID
    document_id: uuid.UUID | None = None
    embedding_model: str
    collection_name: str
    num_chunks: int = Field(ge=0)
    embedding_time_seconds: float = Field(ge=0.0)
    total_vector_count: int = Field(ge=0)
    status: str
    error_message: str | None = None
    created_at: datetime


class EmbeddingTelemetrySummary(BaseModel):
    """Document-embedding throughput telemetry (kept separate from query latency)."""

    total_runs: int = Field(ge=0)
    completed_runs: int = Field(ge=0)
    failed_runs: int = Field(ge=0)
    total_chunks_processed: int = Field(ge=0)
    median_embedding_time_seconds: float | None = None
    recent_runs: list[EmbeddingExperimentAnalyticsItem] = Field(default_factory=list)


class RagQueryTelemetrySummary(BaseModel):
    """Live RAG query and generation telemetry aggregated from persisted assistant turns."""

    total_conversations: int = Field(ge=0)
    total_assistant_turns: int = Field(ge=0)
    executed_retrieval_turns: int = Field(ge=0)
    abstained_turns: int = Field(ge=0)
    median_retrieval_latency_ms: float | None = None
    p95_retrieval_latency_ms: float | None = None
    median_generation_latency_ms: float | None = None
    total_tokens_used: int = Field(ge=0)
    strategy_counts: dict[str, int] = Field(default_factory=dict)


class EvaluationRunSummary(BaseModel):
    """Verified retrieval evaluation run parsed from evaluation/results JSON files."""

    filename: str
    experiment_name: str
    retrieval_mode: str
    dataset_name: str | None = None
    benchmark_sha256: str | None = None
    completed_at_utc: str | None = None
    evaluated_questions: int = Field(ge=0)
    succeeded_questions: int = Field(ge=0)
    failed_questions: int = Field(ge=0)
    recall_at_1: float | None = None
    recall_at_3: float | None = None
    recall_at_5: float | None = None
    recall_at_10: float | None = None
    precision_at_5: float | None = None
    mrr_at_10: float | None = None
    ndcg_at_10: float | None = None
    hit_rate_at_5: float | None = None
    hit_rate_at_10: float | None = None
    doc_recall_at_10: float | None = None
    median_eval_latency_ms: float | None = None


class SweepConfigSummary(BaseModel):
    """Exploratory RRF weight/candidate_k sweep configuration from Phase 8.4 JSON."""

    config_id: str
    is_preserved_reference: bool = False
    dense_weight: float
    bm25_weight: float
    candidate_k: int = Field(ge=1)
    recall_at_5: float | None = None
    recall_at_10: float | None = None
    mrr_at_10: float | None = None
    ndcg_at_10: float | None = None
    hit_rate_at_10: float | None = None


class EvaluationAnalyticsSummary(BaseModel):
    """Historical benchmark evaluation metrics loaded safely from evaluation/results."""

    source_directory: str
    benchmark_sha256: str | None = None
    primary_eval_run: EvaluationRunSummary | None = None
    runs: list[EvaluationRunSummary] = Field(default_factory=list)
    sweep_configs: list[SweepConfigSummary] = Field(default_factory=list)
    sweep_caution: str | None = None
    error: str | None = None


class AnalyticsOverviewResponse(BaseModel):
    """Complete live Research Analytics payload."""

    generated_at: datetime
    corpus: CorpusAnalyticsSummary
    qdrant: QdrantAnalyticsSummary
    embedding_telemetry: EmbeddingTelemetrySummary
    rag_telemetry: RagQueryTelemetrySummary
    evaluation: EvaluationAnalyticsSummary
