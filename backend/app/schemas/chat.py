"""Pydantic v2 request and response schemas for grounded RAG conversations (Phase 9.2)."""

from __future__ import annotations

from enum import StrEnum
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.conversation import MessageResponse


class RetrievalStrategy(StrEnum):
    """Supported retrieval strategies exposed to grounded RAG queries."""

    HYBRID = "hybrid"
    BM25 = "bm25"
    DENSE = "dense"


class ChatTurnRequest(BaseModel):
    """Validated user request for submitting a RAG question in a conversation.

    Forbids extra fields so clients cannot inject server-controlled properties
    such as ``abstained``, ``rag_metadata_json``, generation model metadata, or
    citation verification flags.
    """

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=4000)
    document_ids: list[uuid.UUID] | None = Field(default=None)
    retrieval_strategy: RetrievalStrategy | None = None
    top_k: int = Field(default=10, ge=1, le=50)

    @field_validator("question")
    @classmethod
    def validate_question_text(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank-only queries."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question must not be empty or whitespace-only.")
        if len(cleaned) > 4000:
            raise ValueError("Question must not exceed 4000 characters.")
        return cleaned

    @field_validator("document_ids")
    @classmethod
    def deduplicate_document_ids(
        cls, value: list[uuid.UUID] | None
    ) -> list[uuid.UUID] | None:
        """Deduplicate UUIDs while preserving explicit empty scope [] vs None."""
        if value is None:
            return None
        return list(dict.fromkeys(value))


class DirectEvidenceCitation(BaseModel):
    """Factual evidence claim paired with verified citation IDs."""

    statement: str = Field(min_length=1)
    citation_ids: list[str] = Field(min_length=1)


class CitationSourceMetadata(BaseModel):
    """Provenance record for a cited chunk hydrated from Neon PostgreSQL."""

    citation_id: str = Field(min_length=1)
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str | None = None
    original_filename: str | None = None
    authors: list[str] | None = None
    publication_year: int | None = None
    page_number: int = Field(ge=1)
    section_name: str | None = None
    chunk_index: int = Field(ge=0)
    excerpt: str = Field(min_length=1)
    retrieval_sources: list[str] = Field(default_factory=list)
    dense_score: float | None = None
    bm25_score: float | None = None
    rrf_score: float | None = None
    verified: bool = True


class AnswerSectionsResponse(BaseModel):
    """Structured separation of verbatim-grounded evidence from generated explanation."""

    direct_evidence: list[DirectEvidenceCitation] = Field(default_factory=list)
    explanation: str = ""
    conflicts_or_gaps: str | None = None


class GroundedAnswerResponse(BaseModel):
    """Server-verified assistant answer payload including citations and abstention state."""

    abstained: bool = False
    abstention_reason: str | None = None
    grounded: bool = True
    answer_sections: AnswerSectionsResponse
    citations: list[CitationSourceMetadata] = Field(default_factory=list)


class RagMetadataSummary(BaseModel):
    """Sanitized retrieval and generation telemetry persisted on assistant messages."""

    retrieval_strategy: RetrievalStrategy
    embedding_model: str = Field(min_length=1)
    generation_model: str = Field(min_length=1)
    contextualize_prompt_version: str | None = None
    qa_prompt_version: str = Field(min_length=1)
    rewritten_query: str | None = None
    retrieval_latency_ms: float = Field(default=0.0, ge=0.0)
    embed_latency_ms: float | None = Field(default=None, ge=0.0)
    dense_search_latency_ms: float | None = Field(default=None, ge=0.0)
    bm25_search_latency_ms: float | None = Field(default=None, ge=0.0)
    fusion_latency_ms: float | None = Field(default=None, ge=0.0)
    generation_latency_ms: float = Field(default=0.0, ge=0.0)
    retrieved_chunks_count: int = Field(default=0, ge=0)
    hydrated_chunks_count: int = Field(default=0, ge=0)
    context_chunks_used: int = Field(default=0, ge=0)
    context_chars_used: int = Field(default=0, ge=0)
    prompt_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)


class ChatTurnResponse(BaseModel):
    """Complete server response for a persisted grounded RAG conversation turn."""

    conversation_id: uuid.UUID
    user_message: MessageResponse
    assistant_message: MessageResponse
    answer: GroundedAnswerResponse
    telemetry: RagMetadataSummary


class ConversationHistoryResponse(BaseModel):
    """Ordered conversation thread view with document scope and message history."""

    conversation_id: uuid.UUID
    title: str
    document_scope_ids: list[str] = Field(default_factory=list)
    messages: list[MessageResponse] = Field(default_factory=list)
    total_messages: int = Field(ge=0)
