"""Candidate question generator grounded in actual ingested PostgreSQL documents & chunks."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk
from evaluation.datasets.schema import (
    BenchmarkDataset,
    BenchmarkQuestion,
    DifficultyLevel,
    QuestionCategory,
    RelevanceGrade,
    ReviewStatus,
)

_NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|ms|s|MB|GB|tokens?|F1|BLEU|MRR|Recall)\b", re.I)
_DATASET_HINT_PATTERN = re.compile(
    r"\b(?:dataset|benchmark|corpus|MMLU|SQuAD|BEIR|MS\s*MARCO|arXiv|PubMed|HotpotQA|Natural\s*Questions)\b",
    re.I,
)
_LIMITATION_HINT_PATTERN = re.compile(
    r"\b(?:limitation|drawback|future\s+work|fail|constraint|bottleneck|weakness)\b",
    re.I,
)
_METHOD_HINT_PATTERN = re.compile(
    r"\b(?:method|methodology|architecture|algorithm|pipeline|approach|framework|model)\b",
    re.I,
)

_OUT_OF_CORPUS_UNANSWERABLE_CANDIDATES = [
    (
        "What clinical trial dosage protocol was used in the phase-III randomized oncology study?",
        "Out-of-corpus biomedical protocol question to verify abstention.",
    ),
    (
        "What was the exact Q4 fiscal revenue reported in the 2025 SEC 10-K filing?",
        "Out-of-corpus financial filing question to verify abstention.",
    ),
    (
        "Which hardware accelerator achieved the lowest latency on a quantum error-correction circuit?",
        "Out-of-corpus hardware benchmark question to verify abstention.",
    ),
]


def _paper_label(doc: Document) -> str:
    return doc.title or doc.original_filename


def _excerpt(text: str, max_len: int = 280) -> str:
    compact = " ".join(text.split())
    return compact[:max_len] + ("..." if len(compact) > max_len else "")


def generate_candidate_questions_from_db(
    db: Session,
    *,
    dataset_name: str = "researchlens-benchmark-candidates",
    description: str = "Candidate benchmark questions generated from ingested PDF chunks (requires manual verification).",
) -> BenchmarkDataset:
    """Generate UNREVIEWED candidate questions strictly from real COMPLETED documents & chunks."""
    docs = list(
        db.scalars(
            select(Document)
            .where(Document.processing_status == ProcessingStatus.COMPLETED)
            .order_by(Document.created_at.asc())
        ).all()
    )

    candidates: list[BenchmarkQuestion] = []
    q_counter = 1

    def next_id() -> str:
        nonlocal q_counter
        val = f"cand-{q_counter:03d}"
        q_counter += 1
        return val

    doc_chunks_map: dict[Document, list[DocumentChunk]] = {}
    for doc in docs:
        chunks = list(
            db.scalars(
                select(DocumentChunk)
                .where(DocumentChunk.document_id == doc.id)
                .order_by(DocumentChunk.chunk_index.asc())
            ).all()
        )
        if chunks:
            doc_chunks_map[doc] = chunks

    for doc, chunks in doc_chunks_map.items():
        label = _paper_label(doc)

        # 1. Factual candidate from first substantive chunk
        first_chunk = chunks[0]
        candidates.append(
            BenchmarkQuestion(
                question_id=next_id(),
                question=f"What core problem or objective does '{label}' investigate?",
                relevant_document_ids=[doc.id],
                relevant_chunk_ids=[first_chunk.id],
                relevant_page_numbers=[first_chunk.page_number],
                relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
                question_category=QuestionCategory.FACTUAL,
                expected_answer="",
                difficulty=DifficultyLevel.EASY,
                review_status=ReviewStatus.UNREVIEWED,
                source_excerpts=[_excerpt(first_chunk.content)],
            )
        )

        # 2. Methodology candidate
        method_chunk = next(
            (
                c
                for c in chunks
                if (c.section_name and "method" in c.section_name.lower())
                or _METHOD_HINT_PATTERN.search(c.content)
            ),
            None,
        )
        if method_chunk is not None:
            candidates.append(
                BenchmarkQuestion(
                    question_id=next_id(),
                    question=f"What methodology or system architecture is proposed in '{label}'?",
                    relevant_document_ids=[doc.id],
                    relevant_chunk_ids=[method_chunk.id],
                    relevant_page_numbers=[method_chunk.page_number],
                    relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
                    question_category=QuestionCategory.METHODOLOGY_IDENTIFICATION,
                    expected_answer="",
                    difficulty=DifficultyLevel.MEDIUM,
                    review_status=ReviewStatus.UNREVIEWED,
                    source_excerpts=[_excerpt(method_chunk.content)],
                )
            )

        # 3. Dataset identification candidate
        dataset_chunk = next(
            (c for c in chunks if _DATASET_HINT_PATTERN.search(c.content)),
            None,
        )
        if dataset_chunk is not None:
            candidates.append(
                BenchmarkQuestion(
                    question_id=next_id(),
                    question=f"Which datasets or evaluation benchmarks are referenced in '{label}'?",
                    relevant_document_ids=[doc.id],
                    relevant_chunk_ids=[dataset_chunk.id],
                    relevant_page_numbers=[dataset_chunk.page_number],
                    relevance_grade=RelevanceGrade.RELEVANT,
                    question_category=QuestionCategory.DATASET_IDENTIFICATION,
                    expected_answer="",
                    difficulty=DifficultyLevel.MEDIUM,
                    review_status=ReviewStatus.UNREVIEWED,
                    source_excerpts=[_excerpt(dataset_chunk.content)],
                )
            )

        # 4. Numerical result candidate
        num_chunk = next(
            (c for c in chunks if _NUMBER_PATTERN.search(c.content)),
            None,
        )
        if num_chunk is not None:
            candidates.append(
                BenchmarkQuestion(
                    question_id=next_id(),
                    question=f"What quantitative metric or numerical configuration is reported in '{label}' (page {num_chunk.page_number})?",
                    relevant_document_ids=[doc.id],
                    relevant_chunk_ids=[num_chunk.id],
                    relevant_page_numbers=[num_chunk.page_number],
                    relevance_grade=RelevanceGrade.RELEVANT,
                    question_category=QuestionCategory.NUMERICAL_RESULT,
                    expected_answer="",
                    difficulty=DifficultyLevel.MEDIUM,
                    review_status=ReviewStatus.UNREVIEWED,
                    source_excerpts=[_excerpt(num_chunk.content)],
                )
            )

        # 5. Limitations candidate
        lim_chunk = next(
            (
                c
                for c in chunks
                if (c.section_name and "limitation" in c.section_name.lower())
                or _LIMITATION_HINT_PATTERN.search(c.content)
            ),
            None,
        )
        if lim_chunk is not None:
            candidates.append(
                BenchmarkQuestion(
                    question_id=next_id(),
                    question=f"What limitations or future work directions are noted in '{label}'?",
                    relevant_document_ids=[doc.id],
                    relevant_chunk_ids=[lim_chunk.id],
                    relevant_page_numbers=[lim_chunk.page_number],
                    relevance_grade=RelevanceGrade.RELEVANT,
                    question_category=QuestionCategory.LIMITATIONS,
                    expected_answer="",
                    difficulty=DifficultyLevel.MEDIUM,
                    review_status=ReviewStatus.UNREVIEWED,
                    source_excerpts=[_excerpt(lim_chunk.content)],
                )
            )

        # 6. Single-paper multi-hop candidate when paper spans >= 2 chunks on distinct pages
        distinct_page_chunks: list[DocumentChunk] = []
        seen_pages: set[int] = set()
        for c in chunks:
            if c.page_number not in seen_pages:
                distinct_page_chunks.append(c)
                seen_pages.add(c.page_number)
            if len(distinct_page_chunks) == 2:
                break
        if len(distinct_page_chunks) == 2:
            c1, c2 = distinct_page_chunks
            candidates.append(
                BenchmarkQuestion(
                    question_id=next_id(),
                    question=f"How do the findings or methods introduced on page {c1.page_number} of '{label}' connect to the conclusions on page {c2.page_number}?",
                    relevant_document_ids=[doc.id],
                    relevant_chunk_ids=[c1.id, c2.id],
                    relevant_page_numbers=sorted({c1.page_number, c2.page_number}),
                    relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
                    question_category=QuestionCategory.MULTI_HOP,
                    expected_answer="",
                    difficulty=DifficultyLevel.HARD,
                    review_status=ReviewStatus.UNREVIEWED,
                    source_excerpts=[_excerpt(c1.content), _excerpt(c2.content)],
                )
            )

    # 7. Cross-paper comparison candidate if >= 2 documents exist
    doc_list = list(doc_chunks_map.keys())
    if len(doc_list) >= 2:
        d1, d2 = doc_list[0], doc_list[1]
        c1, c2 = doc_chunks_map[d1][0], doc_chunks_map[d2][0]
        candidates.append(
            BenchmarkQuestion(
                question_id=next_id(),
                question=f"Compare the primary approach in '{_paper_label(d1)}' with '{_paper_label(d2)}'.",
                relevant_document_ids=[d1.id, d2.id],
                relevant_chunk_ids=[c1.id, c2.id],
                relevant_page_numbers=sorted({c1.page_number, c2.page_number}),
                relevance_grade=RelevanceGrade.HIGHLY_RELEVANT,
                question_category=QuestionCategory.CROSS_PAPER_COMPARISON,
                expected_answer="",
                difficulty=DifficultyLevel.HARD,
                review_status=ReviewStatus.UNREVIEWED,
                source_excerpts=[_excerpt(c1.content), _excerpt(c2.content)],
            )
        )

    # 8. Unanswerable abstention candidates (only when corpus has at least 1 paper)
    if doc_list:
        for question_text, note in _OUT_OF_CORPUS_UNANSWERABLE_CANDIDATES:
            candidates.append(
                BenchmarkQuestion(
                    question_id=next_id(),
                    question=question_text,
                    relevant_document_ids=[],
                    relevant_chunk_ids=[],
                    relevant_page_numbers=[],
                    relevance_grade=RelevanceGrade.IRRELEVANT,
                    question_category=QuestionCategory.UNANSWERABLE,
                    expected_answer="",
                    difficulty=DifficultyLevel.HARD,
                    review_status=ReviewStatus.UNREVIEWED,
                    review_notes=note,
                )
            )

    return BenchmarkDataset(
        dataset_name=dataset_name,
        description=description,
        questions=candidates,
    )
