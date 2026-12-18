"""Validation engine verifying benchmark datasets against PostgreSQL/SQLAlchemy state."""

from typing import Literal
import unicodedata
import uuid

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from evaluation.datasets.schema import (
    BenchmarkDataset,
    QuestionCategory,
    RelevanceGrade,
    ReviewStatus,
)


class ValidationIssue(BaseModel):
    """Single validation error or warning identified during dataset audit."""

    question_id: str | None = None
    field: str
    code: str
    message: str
    severity: Literal["error", "warning"] = "error"


class ValidationReport(BaseModel):
    """Summary of schema and database referential integrity checks."""

    valid: bool
    total_questions: int
    approved_count: int
    unreviewed_count: int
    rejected_count: int
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)


def validate_dataset_against_db(
    dataset: BenchmarkDataset,
    db: Session,
) -> ValidationReport:
    """Validate questions, documents, chunks, page numbers, and labels against the database."""
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    seen_ids: set[str] = set()
    all_doc_ids: set[uuid.UUID] = set()
    all_chunk_ids: set[uuid.UUID] = set()

    for q in dataset.questions:
        if q.question_id in seen_ids:
            errors.append(
                ValidationIssue(
                    question_id=q.question_id,
                    field="question_id",
                    code="DUPLICATE_QUESTION_ID",
                    message=f"Duplicate question_id '{q.question_id}'.",
                )
            )
        seen_ids.add(q.question_id)

        if not q.question.strip():
            errors.append(
                ValidationIssue(
                    question_id=q.question_id,
                    field="question",
                    code="EMPTY_QUESTION",
                    message="Question text cannot be empty.",
                )
            )

        all_doc_ids.update(q.relevant_document_ids)
        all_chunk_ids.update(q.relevant_chunk_ids)

    docs_by_id: dict[uuid.UUID, Document] = {}
    if all_doc_ids:
        doc_rows = list(db.scalars(select(Document).where(Document.id.in_(all_doc_ids))).all())
        docs_by_id = {d.id: d for d in doc_rows}

    chunks_by_id: dict[uuid.UUID, DocumentChunk] = {}
    if all_chunk_ids:
        chunk_rows = list(
            db.scalars(select(DocumentChunk).where(DocumentChunk.id.in_(all_chunk_ids))).all()
        )
        chunks_by_id = {c.id: c for c in chunk_rows}

    approved_count = 0
    unreviewed_count = 0
    rejected_count = 0
    unanswerable_count = 0

    for q in dataset.questions:
        if q.review_status == ReviewStatus.APPROVED:
            approved_count += 1
        elif q.review_status == ReviewStatus.UNREVIEWED:
            unreviewed_count += 1
        else:
            rejected_count += 1

        if q.question_category == QuestionCategory.UNANSWERABLE:
            unanswerable_count += 1
            if q.relevance_grade != RelevanceGrade.IRRELEVANT:
                errors.append(
                    ValidationIssue(
                        question_id=q.question_id,
                        field="relevance_grade",
                        code="INVALID_UNANSWERABLE_GRADE",
                        message="Unanswerable questions must have relevance_grade=0.",
                    )
                )
            continue

        # Answerable question checks
        if q.review_status == ReviewStatus.APPROVED and not q.expected_answer.strip():
            errors.append(
                ValidationIssue(
                    question_id=q.question_id,
                    field="expected_answer",
                    code="MISSING_EXPECTED_ANSWER",
                    message="Approved question must include a verified expected_answer.",
                )
            )

        if not q.relevant_document_ids:
            errors.append(
                ValidationIssue(
                    question_id=q.question_id,
                    field="relevant_document_ids",
                    code="MISSING_DOCUMENT_REFERENCES",
                    message="Answerable question must reference at least one document.",
                )
            )

        if not q.relevant_chunk_ids:
            errors.append(
                ValidationIssue(
                    question_id=q.question_id,
                    field="relevant_chunk_ids",
                    code="MISSING_CHUNK_REFERENCES",
                    message="Answerable question must reference at least one chunk.",
                )
            )

        missing_docs = [doc_id for doc_id in q.relevant_document_ids if doc_id not in docs_by_id]
        for missing_doc in missing_docs:
            errors.append(
                ValidationIssue(
                    question_id=q.question_id,
                    field="relevant_document_ids",
                    code="DOCUMENT_NOT_FOUND",
                    message=f"Referenced document '{missing_doc}' does not exist in database.",
                )
            )

        for doc_id in q.relevant_document_ids:
            doc = docs_by_id.get(doc_id)
            if doc is not None and doc.processing_status != ProcessingStatus.COMPLETED:
                errors.append(
                    ValidationIssue(
                        question_id=q.question_id,
                        field="relevant_document_ids",
                        code="DOCUMENT_NOT_COMPLETED",
                        message=f"Referenced document '{doc_id}' has status '{doc.processing_status}', expected COMPLETED.",
                    )
                )

        chunk_pages: set[int] = set()
        referenced_doc_set = set(q.relevant_document_ids)

        for chunk_id in q.relevant_chunk_ids:
            chunk = chunks_by_id.get(chunk_id)
            if chunk is None:
                errors.append(
                    ValidationIssue(
                        question_id=q.question_id,
                        field="relevant_chunk_ids",
                        code="CHUNK_NOT_FOUND",
                        message=f"Referenced chunk '{chunk_id}' does not exist in database.",
                    )
                )
                continue

            if chunk.document_id not in referenced_doc_set:
                errors.append(
                    ValidationIssue(
                        question_id=q.question_id,
                        field="relevant_chunk_ids",
                        code="CHUNK_DOCUMENT_MISMATCH",
                        message=(
                            f"Chunk '{chunk_id}' belongs to document '{chunk.document_id}', "
                            "which is not listed in relevant_document_ids."
                        ),
                    )
                )

            chunk_pages.add(chunk.page_number)

        # Page number consistency checks
        if q.relevant_chunk_ids and not missing_docs and chunk_pages:
            declared_pages = set(q.relevant_page_numbers)
            if declared_pages != chunk_pages:
                errors.append(
                    ValidationIssue(
                        question_id=q.question_id,
                        field="relevant_page_numbers",
                        code="PAGE_NUMBER_MISMATCH",
                        message=(
                            f"Declared relevant_page_numbers {sorted(declared_pages)} do not match "
                            f"actual chunk page numbers {sorted(chunk_pages)}."
                        ),
                    )
                )

        if q.relevant_document_ids and not missing_docs:
            max_pages = max((docs_by_id[d].total_pages for d in q.relevant_document_ids), default=0)
            for page_num in q.relevant_page_numbers:
                if page_num < 1 or (max_pages > 0 and page_num > max_pages):
                    errors.append(
                        ValidationIssue(
                            question_id=q.question_id,
                            field="relevant_page_numbers",
                            code="PAGE_OUT_OF_RANGE",
                            message=(
                                f"Page number {page_num} is outside document page bounds (1..{max_pages})."
                            ),
                        )
                    )

        # Grounding verification for source_excerpts against referenced chunk text
        if not q.source_excerpts:
            if q.review_status == ReviewStatus.APPROVED:
                warnings.append(
                    ValidationIssue(
                        question_id=q.question_id,
                        field="source_excerpts",
                        code="MISSING_SOURCE_EXCERPTS",
                        message="Answerable question has no verbatim source_excerpts recorded.",
                        severity="warning",
                    )
                )
        elif q.relevant_chunk_ids and not any(cid not in chunks_by_id for cid in q.relevant_chunk_ids):
            def _norm_pdf(raw: str) -> str:
                no_shy = raw.replace("\xad ", "").replace("\xad", "").replace("\u200b", "")
                return " ".join(unicodedata.normalize("NFKC", no_shy).split())

            normalized_sources = [
                _norm_pdf(chunks_by_id[cid].content) for cid in q.relevant_chunk_ids
            ]
            for idx, excerpt in enumerate(q.source_excerpts):
                norm_excerpt = _norm_pdf(excerpt).rstrip(".").strip()
                if not norm_excerpt:
                    continue
                if not any(norm_excerpt in src for src in normalized_sources):
                    errors.append(
                        ValidationIssue(
                            question_id=q.question_id,
                            field="source_excerpts",
                            code="EXCERPT_NOT_FOUND_IN_SOURCE_CHUNKS",
                            message=(
                                f"Source excerpt #{idx + 1} was not found verbatim in the "
                                "normalized content of the referenced chunks."
                            ),
                        )
                    )

    if len(dataset.questions) == 0:
        warnings.append(
            ValidationIssue(
                field="questions",
                code="EMPTY_DATASET",
                message="Dataset currently contains 0 questions.",
                severity="warning",
            )
        )
    elif approved_count < 30:
        warnings.append(
            ValidationIssue(
                field="review_status",
                code="BELOW_TARGET_APPROVED_COUNT",
                message=f"Dataset has {approved_count} APPROVED questions (initial target: 30-50).",
                severity="warning",
            )
        )

    if unreviewed_count > 0:
        warnings.append(
            ValidationIssue(
                field="review_status",
                code="UNREVIEWED_QUESTIONS_PRESENT",
                message=f"{unreviewed_count} candidate question(s) still require manual review.",
                severity="warning",
            )
        )

    if dataset.questions and unanswerable_count == 0:
        warnings.append(
            ValidationIssue(
                field="question_category",
                code="NO_UNANSWERABLE_QUESTIONS",
                message="No unanswerable questions included to evaluate abstention.",
                severity="warning",
            )
        )

    return ValidationReport(
        valid=len(errors) == 0,
        total_questions=len(dataset.questions),
        approved_count=approved_count,
        unreviewed_count=unreviewed_count,
        rejected_count=rejected_count,
        errors=errors,
        warnings=warnings,
    )
