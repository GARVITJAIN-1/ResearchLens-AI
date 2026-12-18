"""Unit and database validation tests for the Phase 4 benchmark dataset module."""

from pathlib import Path
import uuid

import pytest
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.session import build_engine
from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from app.services.chunking_service import ChunkingService
from app.services.pdf_extractor import PDFExtractorService
from evaluation.datasets.candidate_generator import generate_candidate_questions_from_db
from evaluation.datasets.manager import BenchmarkDatasetManager
from evaluation.datasets.schema import (
    BenchmarkDataset,
    BenchmarkQuestion,
    DifficultyLevel,
    QuestionCategory,
    RelevanceGrade,
    ReviewStatus,
)
from evaluation.datasets.validator import validate_dataset_against_db
from tests.pdf_fixtures import build_research_paper_pdf


def _ingest_two_papers_into_session(db: Session, tmp_path: Path) -> tuple[Document, Document]:
    """Ingest two generated multi-page PDFs into SQLite via Phase 2 services."""
    extractor = PDFExtractorService()
    chunker = ChunkingService()
    config = chunker.build_config(chunk_size=300, chunk_overlap=50)

    specs = [
        (
            "paper_a.pdf",
            "Dense Retrieval with Bi-Encoders",
            "Ada Lovelace",
            "arXiv:2401.00001 2024",
        ),
        (
            "paper_b.pdf",
            "Cross-Paper Citation Verification",
            "Alan Turing",
            "arXiv:2402.00002 2024",
        ),
    ]

    docs: list[Document] = []
    for idx, (fname, title, author, year_hint) in enumerate(specs):
        pdf_path = tmp_path / fname
        pdf_path.write_bytes(
            build_research_paper_pdf(title=title, authors=author, year_hint=year_hint)
        )
        extraction = extractor.extract(pdf_path)

        doc = Document(
            filename=f"stored_{idx}_{fname}",
            original_filename=fname,
            file_hash=f"{idx}" * 64,
            file_size=pdf_path.stat().st_size,
            title=title,
            authors=[author],
            publication_year=2024,
            total_pages=extraction.total_pages,
            processing_status=ProcessingStatus.COMPLETED,
            storage_path=str(pdf_path),
        )
        db.add(doc)
        db.flush()

        chunks = chunker.chunk_pages(document_id=doc.id, pages=extraction.pages, config=config)
        chunk_rows = [
            DocumentChunk(
                document_id=doc.id,
                chunk_index=c.chunk_index,
                page_number=c.page_number,
                section_name=c.section_name,
                content=c.content,
                character_count=c.character_count,
                token_count=c.token_count,
                chunk_metadata=c.metadata,
            )
            for c in chunks
        ]
        doc.total_chunks = len(chunk_rows)
        db.add_all(chunk_rows)
        db.commit()
        db.refresh(doc)
        docs.append(doc)

    return docs[0], docs[1]


def test_schema_validation_rejects_empty_question_bad_pages_and_invalid_unanswerable() -> None:
    """BenchmarkQuestion enforces non-empty text, 1-based pages, and unanswerable rules."""
    doc_id = uuid.uuid4()
    chunk_id = uuid.uuid4()

    with pytest.raises(ValueError, match="empty"):
        BenchmarkQuestion(
            question_id="q-1",
            question="   ",
            relevant_document_ids=[doc_id],
            relevant_chunk_ids=[chunk_id],
            relevant_page_numbers=[1],
            relevance_grade=RelevanceGrade.RELEVANT,
            question_category=QuestionCategory.FACTUAL,
            difficulty=DifficultyLevel.EASY,
        )

    with pytest.raises(ValueError, match="1-based"):
        BenchmarkQuestion(
            question_id="q-2",
            question="Valid question?",
            relevant_document_ids=[doc_id],
            relevant_chunk_ids=[chunk_id],
            relevant_page_numbers=[0],
            relevance_grade=RelevanceGrade.RELEVANT,
            question_category=QuestionCategory.FACTUAL,
            difficulty=DifficultyLevel.EASY,
        )

    with pytest.raises(ValueError, match="Unanswerable"):
        BenchmarkQuestion(
            question_id="q-3",
            question="Out of scope question?",
            relevant_document_ids=[doc_id],
            relevant_chunk_ids=[],
            relevant_page_numbers=[],
            relevance_grade=RelevanceGrade.IRRELEVANT,
            question_category=QuestionCategory.UNANSWERABLE,
            difficulty=DifficultyLevel.HARD,
        )


def test_duplicate_question_ids_rejected_on_load_and_add(tmp_path: Path) -> None:
    """Duplicate question IDs fail validation in BenchmarkDataset and BenchmarkDatasetManager."""
    q = BenchmarkQuestion(
        question_id="dup-001",
        question="Out of corpus question?",
        relevance_grade=RelevanceGrade.IRRELEVANT,
        question_category=QuestionCategory.UNANSWERABLE,
        difficulty=DifficultyLevel.HARD,
    )

    with pytest.raises(ValueError, match="Duplicate question_id"):
        BenchmarkDataset(dataset_name="dup-test", questions=[q, q])

    manager = BenchmarkDatasetManager()
    ds = BenchmarkDataset(dataset_name="single", questions=[q])
    with pytest.raises(ValueError, match="Duplicate question_id"):
        manager.add_question(ds, q)

    out_path = tmp_path / "bench.json"
    manager.save(ds, out_path)
    loaded = manager.load(out_path)
    assert loaded.dataset_name == "single"
    assert len(loaded.questions) == 1


def test_sample_benchmark_manifest_loads_cleanly() -> None:
    """Committed starter sample_benchmark.json loads cleanly with valid schema."""
    repo_root = Path(__file__).resolve().parents[2]
    sample_path = repo_root / "evaluation" / "datasets" / "sample_benchmark.json"
    manager = BenchmarkDatasetManager()
    ds = manager.load(sample_path)
    report = manager.coverage_report(ds)

    assert ds.dataset_name == "researchlens-retrieval-benchmark"
    assert report.total_questions == 0
    assert report.meets_initial_target_30_to_50 is False


def test_manual_approval_workflow_and_cross_paper_invariant() -> None:
    """Candidate questions require reviewer & verified answer before promotion to APPROVED."""
    doc1, doc2 = uuid.uuid4(), uuid.uuid4()
    c1, c2 = uuid.uuid4(), uuid.uuid4()
    manager = BenchmarkDatasetManager()

    cand = BenchmarkQuestion(
        question_id="cmp-001",
        question="Compare paper A and paper B methodologies.",
        relevant_document_ids=[doc1],  # Only 1 doc initially -> cannot be approved as comparison!
        relevant_chunk_ids=[c1],
        relevant_page_numbers=[1],
        relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
        question_category=QuestionCategory.CROSS_PAPER_COMPARISON,
        expected_answer="",
        difficulty=DifficultyLevel.HARD,
        review_status=ReviewStatus.UNREVIEWED,
    )
    ds = BenchmarkDataset(dataset_name="review-flow", questions=[cand])

    # Promoting without expected_answer or < 2 docs fails
    with pytest.raises(ValueError, match="expected_answer"):
        manager.approve_question(ds, "cmp-001", reviewer="garvit")

    with pytest.raises(ValueError, match="2 distinct documents"):
        manager.approve_question(
            ds,
            "cmp-001",
            reviewer="garvit",
            expected_answer="Paper A uses X while Paper B uses Y.",
        )

    # Fix document list and approve cleanly
    fixed_cand = cand.model_copy(
        update={
            "relevant_document_ids": [doc1, doc2],
            "relevant_chunk_ids": [c1, c2],
            "relevant_page_numbers": [1, 2],
        }
    )
    ds2 = BenchmarkDataset(dataset_name="review-flow", questions=[fixed_cand])
    approved_ds = manager.approve_question(
        ds2,
        "cmp-001",
        reviewer="garvit",
        expected_answer="Paper A focuses on dense retrieval while Paper B evaluates citations.",
    )
    assert approved_ds.questions[0].review_status == ReviewStatus.APPROVED
    assert approved_ds.questions[0].reviewer == "garvit"


def test_db_validator_detects_missing_docs_chunks_and_page_mismatches(tmp_path: Path) -> None:
    """validate_dataset_against_db catches invalid doc IDs, chunk IDs, ownership, and page numbers."""
    engine = build_engine("sqlite+pysqlite:///:memory:")
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            doc_a, doc_b = _ingest_two_papers_into_session(db, tmp_path)
            chunk_a = doc_a.chunks[0]
            chunk_b = doc_b.chunks[0]

            valid_q = BenchmarkQuestion(
                question_id="valid-1",
                question="What is discussed on page 1 of Paper A?",
                relevant_document_ids=[doc_a.id],
                relevant_chunk_ids=[chunk_a.id],
                relevant_page_numbers=[chunk_a.page_number],
                relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                expected_answer="Dense retrieval with bi-encoders.",
                difficulty=DifficultyLevel.EASY,
                review_status=ReviewStatus.APPROVED,
                reviewer="garvit",
            )
            bad_doc_q = BenchmarkQuestion(
                question_id="bad-doc",
                question="Missing doc?",
                relevant_document_ids=[uuid.uuid4()],
                relevant_chunk_ids=[chunk_a.id],
                relevant_page_numbers=[1],
                relevance_grade=RelevanceGrade.RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                difficulty=DifficultyLevel.EASY,
            )
            bad_chunk_q = BenchmarkQuestion(
                question_id="bad-chunk",
                question="Missing chunk?",
                relevant_document_ids=[doc_a.id],
                relevant_chunk_ids=[uuid.uuid4()],
                relevant_page_numbers=[1],
                relevance_grade=RelevanceGrade.RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                difficulty=DifficultyLevel.EASY,
            )
            mismatch_owner_q = BenchmarkQuestion(
                question_id="bad-owner",
                question="Chunk belongs to doc_b not doc_a?",
                relevant_document_ids=[doc_a.id],
                relevant_chunk_ids=[chunk_b.id],
                relevant_page_numbers=[chunk_b.page_number],
                relevance_grade=RelevanceGrade.RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                difficulty=DifficultyLevel.MEDIUM,
            )
            bad_page_q = BenchmarkQuestion(
                question_id="bad-page",
                question="Wrong page number declared?",
                relevant_document_ids=[doc_a.id],
                relevant_chunk_ids=[chunk_a.id],
                relevant_page_numbers=[99],
                relevance_grade=RelevanceGrade.RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                difficulty=DifficultyLevel.EASY,
            )

            valid_ds = BenchmarkDataset(dataset_name="valid", questions=[valid_q])
            valid_report = validate_dataset_against_db(valid_ds, db)
            assert valid_report.valid is True
            assert valid_report.errors == []

            invalid_ds = BenchmarkDataset(
                dataset_name="invalid",
                questions=[bad_doc_q, bad_chunk_q, mismatch_owner_q, bad_page_q],
            )
            invalid_report = validate_dataset_against_db(invalid_ds, db)
            assert invalid_report.valid is False
            error_codes = {err.code for err in invalid_report.errors}
            assert {
                "DOCUMENT_NOT_FOUND",
                "CHUNK_NOT_FOUND",
                "CHUNK_DOCUMENT_MISMATCH",
                "PAGE_NUMBER_MISMATCH",
                "PAGE_OUT_OF_RANGE",
            }.issubset(error_codes)
    finally:
        engine.dispose()


def test_candidate_generator_builds_unreviewed_db_grounded_candidates(tmp_path: Path) -> None:
    """Candidate generator creates UNREVIEWED items grounded in real DB chunks across categories."""
    engine = build_engine("sqlite+pysqlite:///:memory:")
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            _ingest_two_papers_into_session(db, tmp_path)
            candidates_ds = generate_candidate_questions_from_db(db)

            assert len(candidates_ds.questions) >= 10
            assert all(q.review_status == ReviewStatus.UNREVIEWED for q in candidates_ds.questions)

            categories_present = {q.question_category for q in candidates_ds.questions}
            assert QuestionCategory.FACTUAL in categories_present
            assert QuestionCategory.METHODOLOGY_IDENTIFICATION in categories_present
            assert QuestionCategory.CROSS_PAPER_COMPARISON in categories_present
            assert QuestionCategory.MULTI_HOP in categories_present
            assert QuestionCategory.UNANSWERABLE in categories_present

            report = validate_dataset_against_db(candidates_ds, db)
            assert report.valid is True
            assert report.approved_count == 0
            assert report.unreviewed_count == len(candidates_ds.questions)

            coverage = BenchmarkDatasetManager().coverage_report(candidates_ds)
            assert coverage.distinct_documents_referenced == 2
            assert coverage.unanswerable_count == 3
            assert coverage.single_document_count >= 1
            assert coverage.multi_document_count >= 1
            assert coverage.questions_with_source_excerpts == coverage.answerable_count
    finally:
        engine.dispose()


def test_validator_catches_ungrounded_excerpts_and_reports_per_doc_coverage(tmp_path: Path) -> None:
    """Validator flags fabricated source_excerpts while allowing normalized PDF ligature/soft-hyphen matches."""
    engine = build_engine("sqlite+pysqlite:///:memory:")
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            doc_a, _ = _ingest_two_papers_into_session(db, tmp_path)
            chunk_a = doc_a.chunks[0]
            first_words = " ".join(chunk_a.content.split()[:5])

            grounded_q = BenchmarkQuestion(
                question_id="grounded-1",
                question="Grounded check?",
                relevant_document_ids=[doc_a.id],
                relevant_chunk_ids=[chunk_a.id],
                relevant_page_numbers=[chunk_a.page_number],
                relevance_grade=RelevanceGrade.RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                difficulty=DifficultyLevel.EASY,
                source_excerpts=[first_words],
            )
            bad_excerpt_q = BenchmarkQuestion(
                question_id="ungrounded-1",
                question="Ungrounded check?",
                relevant_document_ids=[doc_a.id],
                relevant_chunk_ids=[chunk_a.id],
                relevant_page_numbers=[chunk_a.page_number],
                relevance_grade=RelevanceGrade.RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                difficulty=DifficultyLevel.EASY,
                source_excerpts=["completely fabricated sentence absent from source chunk"],
            )

            report_ok = validate_dataset_against_db(
                BenchmarkDataset(dataset_name="ok", questions=[grounded_q]), db
            )
            assert report_ok.valid is True
            assert report_ok.errors == []

            report_bad = validate_dataset_against_db(
                BenchmarkDataset(dataset_name="bad", questions=[bad_excerpt_q]), db
            )
            assert report_bad.valid is False
            assert {e.code for e in report_bad.errors} == {"EXCERPT_NOT_FOUND_IN_SOURCE_CHUNKS"}

            cov = BenchmarkDatasetManager().coverage_report(
                BenchmarkDataset(dataset_name="cov", questions=[grounded_q])
            )
            assert cov.by_document == {str(doc_a.id): 1}
            assert cov.single_document_count == 1
            assert cov.multi_document_count == 0
            assert cov.answerable_count == 1
            assert cov.questions_with_source_excerpts == 1
    finally:
        engine.dispose()
