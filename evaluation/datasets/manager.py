"""Benchmark dataset loading, saving, manual review promotion, and coverage reporting."""

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid

from evaluation.datasets.schema import (
    BenchmarkDataset,
    BenchmarkQuestion,
    DatasetCoverageReport,
    DifficultyLevel,
    QuestionCategory,
    RelevanceGrade,
    ReviewStatus,
)


class BenchmarkDatasetManager:
    """Manages benchmark dataset persistence, human review transitions, and coverage metrics."""

    def load(self, path: Path) -> BenchmarkDataset:
        """Load and schema-validate a benchmark dataset JSON file."""
        if not path.exists():
            raise FileNotFoundError(f"Benchmark dataset file not found: {path}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        return BenchmarkDataset.model_validate(raw)

    def save(self, dataset: BenchmarkDataset, path: Path) -> None:
        """Persist a validated benchmark dataset cleanly formatted as JSON."""
        dataset.updated_at = datetime.now(timezone.utc)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(dataset.model_dump(mode="json"), indent=2) + "\n",
            encoding="utf-8",
        )

    def add_question(
        self, dataset: BenchmarkDataset, question: BenchmarkQuestion
    ) -> BenchmarkDataset:
        """Append a question while enforcing unique question_id."""
        if any(q.question_id == question.question_id for q in dataset.questions):
            raise ValueError(f"Duplicate question_id '{question.question_id}'.")
        updated = dataset.model_copy(
            update={
                "questions": [*dataset.questions, question],
                "updated_at": datetime.now(timezone.utc),
            }
        )
        return BenchmarkDataset.model_validate(updated.model_dump())

    def approve_question(
        self,
        dataset: BenchmarkDataset,
        question_id: str,
        *,
        reviewer: str,
        expected_answer: str | None = None,
        relevance_grade: RelevanceGrade | None = None,
        review_notes: str | None = None,
    ) -> BenchmarkDataset:
        """Manually verify and promote a question from UNREVIEWED/REJECTED to APPROVED."""
        new_questions: list[BenchmarkQuestion] = []
        found = False
        for q in dataset.questions:
            if q.question_id != question_id:
                new_questions.append(q)
                continue
            found = True
            updated_q = BenchmarkQuestion.model_validate(
                {
                    **q.model_dump(),
                    "review_status": ReviewStatus.APPROVED,
                    "reviewer": reviewer,
                    "reviewed_at": datetime.now(timezone.utc),
                    "expected_answer": (
                        expected_answer if expected_answer is not None else q.expected_answer
                    ),
                    "relevance_grade": (
                        relevance_grade if relevance_grade is not None else q.relevance_grade
                    ),
                    "review_notes": review_notes if review_notes is not None else q.review_notes,
                }
            )
            new_questions.append(updated_q)

        if not found:
            raise KeyError(f"Question '{question_id}' not found in dataset.")

        return BenchmarkDataset(
            dataset_name=dataset.dataset_name,
            dataset_version=dataset.dataset_version,
            description=dataset.description,
            created_at=dataset.created_at,
            updated_at=datetime.now(timezone.utc),
            questions=new_questions,
        )

    def reject_question(
        self,
        dataset: BenchmarkDataset,
        question_id: str,
        *,
        reviewer: str,
        review_notes: str | None = None,
    ) -> BenchmarkDataset:
        """Mark a candidate question as REJECTED with reviewer attribution."""
        if not reviewer.strip():
            raise ValueError("Reviewer name is required when rejecting a question.")
        new_questions: list[BenchmarkQuestion] = []
        found = False
        for q in dataset.questions:
            if q.question_id != question_id:
                new_questions.append(q)
                continue
            found = True
            new_questions.append(
                q.model_copy(
                    update={
                        "review_status": ReviewStatus.REJECTED,
                        "reviewer": reviewer.strip(),
                        "reviewed_at": datetime.now(timezone.utc),
                        "review_notes": review_notes,
                    }
                )
            )
        if not found:
            raise KeyError(f"Question '{question_id}' not found in dataset.")

        return dataset.model_copy(
            update={
                "questions": new_questions,
                "updated_at": datetime.now(timezone.utc),
            }
        )

    def filter_questions(
        self,
        dataset: BenchmarkDataset,
        *,
        review_status: ReviewStatus | None = None,
        category: QuestionCategory | None = None,
        difficulty: DifficultyLevel | None = None,
    ) -> list[BenchmarkQuestion]:
        """Return questions matching optional review status, category, and difficulty."""
        items = dataset.questions
        if review_status is not None:
            items = [q for q in items if q.review_status == review_status]
        if category is not None:
            items = [q for q in items if q.question_category == category]
        if difficulty is not None:
            items = [q for q in items if q.difficulty == difficulty]
        return items

    def coverage_report(self, dataset: BenchmarkDataset) -> DatasetCoverageReport:
        """Compute category, difficulty, relevance, document, and review-status coverage."""
        status_counts = Counter(q.review_status.value for q in dataset.questions)
        category_counts = Counter(q.question_category.value for q in dataset.questions)
        approved_cat_counts = Counter(
            q.question_category.value
            for q in dataset.questions
            if q.review_status == ReviewStatus.APPROVED
        )
        difficulty_counts = Counter(q.difficulty.value for q in dataset.questions)
        grade_counts = Counter(str(int(q.relevance_grade)) for q in dataset.questions)

        doc_ids: set[uuid.UUID] = set()
        chunk_ids: set[uuid.UUID] = set()
        by_document: Counter[str] = Counter()
        single_document_count = 0
        multi_document_count = 0
        answerable_count = 0
        questions_with_source_excerpts = 0
        questions_with_expected_answer = 0

        for q in dataset.questions:
            unique_q_docs = list(dict.fromkeys(q.relevant_document_ids))
            doc_ids.update(unique_q_docs)
            chunk_ids.update(q.relevant_chunk_ids)
            for doc_id in unique_q_docs:
                by_document[str(doc_id)] += 1

            if q.question_category != QuestionCategory.UNANSWERABLE:
                answerable_count += 1
                if len(unique_q_docs) == 1:
                    single_document_count += 1
                elif len(unique_q_docs) > 1:
                    multi_document_count += 1
                if any(ex.strip() for ex in q.source_excerpts):
                    questions_with_source_excerpts += 1

            if q.expected_answer.strip():
                questions_with_expected_answer += 1

        approved_count = status_counts.get(ReviewStatus.APPROVED.value, 0)

        return DatasetCoverageReport(
            dataset_name=dataset.dataset_name,
            dataset_version=dataset.dataset_version,
            total_questions=len(dataset.questions),
            approved_questions=approved_count,
            unreviewed_questions=status_counts.get(ReviewStatus.UNREVIEWED.value, 0),
            rejected_questions=status_counts.get(ReviewStatus.REJECTED.value, 0),
            distinct_documents_referenced=len(doc_ids),
            distinct_chunks_referenced=len(chunk_ids),
            by_document=dict(sorted(by_document.items())),
            single_document_count=single_document_count,
            multi_document_count=multi_document_count,
            answerable_count=answerable_count,
            questions_with_source_excerpts=questions_with_source_excerpts,
            questions_with_expected_answer=questions_with_expected_answer,
            by_category={cat.value: category_counts.get(cat.value, 0) for cat in QuestionCategory},
            approved_by_category={
                cat.value: approved_cat_counts.get(cat.value, 0) for cat in QuestionCategory
            },
            by_difficulty={
                diff.value: difficulty_counts.get(diff.value, 0) for diff in DifficultyLevel
            },
            by_relevance_grade=dict(sorted(grade_counts.items())),
            unanswerable_count=category_counts.get(QuestionCategory.UNANSWERABLE.value, 0),
            meets_initial_target_30_to_50=30 <= approved_count <= 50 or approved_count > 50,
        )
