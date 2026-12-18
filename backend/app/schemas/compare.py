"""Pydantic schemas for grounded two-paper comparison across structured dimensions."""

from enum import StrEnum
import uuid

from pydantic import BaseModel, Field, model_validator

from app.schemas.chat import (
    GroundedAnswerResponse,
    RagMetadataSummary,
    RetrievalStrategy,
)


class ComparisonDimension(StrEnum):
    """Supported side-by-side paper comparison dimensions."""

    METHODOLOGY = "methodology"
    DATASETS_BENCHMARKS = "datasets_benchmarks"
    KEY_FINDINGS = "key_findings"
    LIMITATIONS = "limitations"


COMPARISON_DIMENSION_SPECS: dict[ComparisonDimension, tuple[str, str]] = {
    ComparisonDimension.METHODOLOGY: (
        "Methodology",
        "What methodology, models, algorithms, and system architecture are proposed or used in this paper?",
    ),
    ComparisonDimension.DATASETS_BENCHMARKS: (
        "Datasets & Benchmarks",
        "Which datasets, testbeds, features, preprocessing steps, and evaluation benchmarks are used in this paper?",
    ),
    ComparisonDimension.KEY_FINDINGS: (
        "Key Findings",
        "What are the main experimental results, quantitative metrics, and key findings reported in this paper?",
    ),
    ComparisonDimension.LIMITATIONS: (
        "Limitations",
        "What limitations, threats to validity, assumptions, failure cases, or future work constraints are reported in this paper?",
    ),
}


class CompareRequest(BaseModel):
    """Request payload for comparing two distinct indexed research papers."""

    paper_1_id: uuid.UUID
    paper_2_id: uuid.UUID
    dimension: ComparisonDimension = ComparisonDimension.METHODOLOGY
    retrieval_strategy: RetrievalStrategy | None = None
    top_k: int = Field(default=10, ge=1, le=50)

    @model_validator(mode="after")
    def validate_distinct_papers(self) -> "CompareRequest":
        """Reject selecting the same document in both comparison slots."""
        if self.paper_1_id == self.paper_2_id:
            raise ValueError("Select two different papers for comparison.")
        return self


class ComparePaperResult(BaseModel):
    """Grounded evidence and verification provenance for a single paper in a comparison."""

    document_id: uuid.UUID
    document_title: str | None = None
    original_filename: str
    authors: list[str] | None = None
    publication_year: int | None = None
    answer: GroundedAnswerResponse
    telemetry: RagMetadataSummary


class CompareResponse(BaseModel):
    """Side-by-side grounded comparison result across two selected papers."""

    dimension: ComparisonDimension
    dimension_label: str
    query_used: str
    paper_1: ComparePaperResult
    paper_2: ComparePaperResult
