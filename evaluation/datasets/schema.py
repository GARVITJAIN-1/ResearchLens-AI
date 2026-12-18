"""Pydantic schemas and invariants for the ResearchLens AI retrieval benchmark dataset."""

from datetime import datetime, timezone
from enum import IntEnum, StrEnum
import uuid

from pydantic import BaseModel, Field, field_validator, model_validator


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class QuestionCategory(StrEnum):
    """Supported multi-document research evaluation question categories."""

    FACTUAL = "factual"
    DATASET_IDENTIFICATION = "dataset_identification"
    METHODOLOGY_IDENTIFICATION = "methodology_identification"
    NUMERICAL_RESULT = "numerical_result"
    LIMITATIONS = "limitations"
    CROSS_PAPER_COMPARISON = "cross_paper_comparison"
    MULTI_HOP = "multi_hop"
    UNANSWERABLE = "unanswerable"


class DifficultyLevel(StrEnum):
    """Query reasoning complexity."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class RelevanceGrade(IntEnum):
    """Graded relevance label for retrieved chunks/documents."""

    IRRELEVANT = 0
    PARTIALLY_RELEVANT = 1
    RELEVANT = 2
    HIGHLY_RELEVANT = 3


class ReviewStatus(StrEnum):
    """Human verification state required before benchmark promotion."""

    UNREVIEWED = "UNREVIEWED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class BenchmarkQuestion(BaseModel):
    """Single benchmark evaluation item grounded in PostgreSQL documents and chunks."""

    question_id: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1, max_length=2000)
    relevant_document_ids: list[uuid.UUID] = Field(default_factory=list)
    relevant_chunk_ids: list[uuid.UUID] = Field(default_factory=list)
    relevant_page_numbers: list[int] = Field(default_factory=list)
    relevance_grade: RelevanceGrade
    question_category: QuestionCategory
    expected_answer: str = Field(default="", max_length=5000)
    difficulty: DifficultyLevel

    review_status: ReviewStatus = ReviewStatus.UNREVIEWED
    reviewer: str | None = Field(default=None, max_length=120)
    reviewed_at: datetime | None = None
    review_notes: str | None = Field(default=None, max_length=1000)
    source_excerpts: list[str] = Field(default_factory=list)

    @field_validator("question_id", "question")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace-only.")
        return cleaned

    @field_validator("relevant_page_numbers")
    @classmethod
    def validate_positive_pages(cls, pages: list[int]) -> list[int]:
        for page in pages:
            if page < 1:
                raise ValueError(f"Page numbers must be 1-based (>= 1); got {page}.")
        return sorted(set(pages))

    @model_validator(mode="after")
    def validate_category_and_review_invariants(self) -> "BenchmarkQuestion":
        """Enforce consistency for unanswerable items and manually approved ground truth."""
        if self.question_category == QuestionCategory.UNANSWERABLE:
            if self.relevance_grade != RelevanceGrade.IRRELEVANT:
                raise ValueError(
                    "Unanswerable questions must have relevance_grade=0 (IRRELEVANT)."
                )
            if self.relevant_chunk_ids or self.relevant_document_ids or self.relevant_page_numbers:
                raise ValueError(
                    "Unanswerable questions must not list relevant_document_ids, "
                    "relevant_chunk_ids, or relevant_page_numbers."
                )

        if self.review_status == ReviewStatus.APPROVED:
            if not self.reviewer or not self.reviewer.strip():
                raise ValueError("Approved benchmark items require a non-empty reviewer.")
            if not self.expected_answer.strip():
                raise ValueError("Approved benchmark items require a non-empty expected_answer.")
            if self.question_category != QuestionCategory.UNANSWERABLE:
                if not self.relevant_document_ids:
                    raise ValueError(
                        "Approved answerable questions require at least one relevant_document_id."
                    )
                if not self.relevant_chunk_ids:
                    raise ValueError(
                        "Approved answerable questions require at least one relevant_chunk_id."
                    )
                if not self.relevant_page_numbers:
                    raise ValueError(
                        "Approved answerable questions require at least one relevant_page_number."
                    )
                if self.relevance_grade == RelevanceGrade.IRRELEVANT:
                    raise ValueError(
                        "Approved answerable questions cannot have relevance_grade=0."
                    )
            if (
                self.question_category == QuestionCategory.CROSS_PAPER_COMPARISON
                and len(set(self.relevant_document_ids)) < 2
            ):
                raise ValueError(
                    "Approved cross_paper_comparison questions must reference at least 2 distinct documents."
                )

        return self


class BenchmarkDataset(BaseModel):
    """Versioned collection of ground-truth and candidate benchmark questions."""

    dataset_name: str = Field(min_length=1, max_length=200)
    dataset_version: str = Field(default="1.0.0", min_length=1, max_length=50)
    description: str = Field(default="", max_length=2000)
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)
    questions: list[BenchmarkQuestion] = Field(default_factory=list)

    @model_validator(mode="after")
    def ensure_unique_question_ids(self) -> "BenchmarkDataset":
        seen: set[str] = set()
        duplicates: list[str] = []
        for item in self.questions:
            if item.question_id in seen:
                duplicates.append(item.question_id)
            seen.add(item.question_id)
        if duplicates:
            raise ValueError(f"Duplicate question_id(s) detected: {sorted(set(duplicates))}")
        return self


class DatasetCoverageReport(BaseModel):
    """Coverage and manual-review readiness summary for a benchmark dataset."""

    dataset_name: str
    dataset_version: str
    total_questions: int
    approved_questions: int
    unreviewed_questions: int
    rejected_questions: int
    distinct_documents_referenced: int
    distinct_chunks_referenced: int
    by_document: dict[str, int] = Field(default_factory=dict)
    single_document_count: int = 0
    multi_document_count: int = 0
    answerable_count: int = 0
    questions_with_source_excerpts: int = 0
    questions_with_expected_answer: int = 0
    by_category: dict[str, int]
    approved_by_category: dict[str, int]
    by_difficulty: dict[str, int]
    by_relevance_grade: dict[str, int]
    unanswerable_count: int
    meets_initial_target_30_to_50: bool
