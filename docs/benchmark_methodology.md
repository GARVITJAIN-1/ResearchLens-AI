# Retrieval Benchmark Annotation & Evaluation Methodology

## Purpose

Before implementing Phase 4 hybrid retrieval (BM25 + dense + reranking), **ResearchLens AI** uses a manually verified, retrieval-engine-independent ground-truth dataset in `evaluation/datasets/` to measure retrieval recall, ranking quality, page-level provenance, and abstention accuracy.

---

## Dataset Schema (`evaluation/datasets/schema.py`)

Each item in `BenchmarkDataset.questions` contains:

| Field | Type | Description |
| --- | --- | --- |
| `question_id` | `str` | Unique identifier across the dataset (e.g., `q-001`) |
| `question` | `str` | Non-empty research query |
| `relevant_document_ids` | `list[UUID]` | PostgreSQL `documents.id` values supporting the answer |
| `relevant_chunk_ids` | `list[UUID]` | PostgreSQL `document_chunks.id` values containing evidence |
| `relevant_page_numbers` | `list[int]` | 1-based page numbers matching the referenced chunks |
| `relevance_grade` | `0 \| 1 \| 2 \| 3` | `0` Irrelevant/Unanswerable, `1` Partial, `2` Relevant, `3` Highly Relevant |
| `question_category` | `QuestionCategory` | One of the 8 supported evaluation categories |
| `expected_answer` | `str` | Ground-truth reference answer (verified for `APPROVED` items) |
| `difficulty` | `easy \| medium \| hard` | Reasoning complexity |
| `review_status` | `UNREVIEWED \| APPROVED \| REJECTED` | Human verification gate |
| `reviewer` / `reviewed_at` | `str \| datetime` | Audit attribution recorded upon manual verification |

---

## Supported Question Categories

1. `factual`: Direct fact or definition stated in a single paper.
2. `dataset_identification`: Datasets, corpora, or benchmarks used in a study.
3. `methodology_identification`: Model architecture, algorithm, or experimental design.
4. `numerical_result`: Quantitative metrics, scores, counts, or thresholds.
5. `limitations`: Explicitly reported caveats, failure modes, or future work.
6. `cross_paper_comparison`: Contrasting approaches/findings across `>= 2` distinct documents.
7. `multi_hop`: Synthesizing evidence across multiple chunks/pages within or across papers.
8. `unanswerable`: Out-of-corpus queries with `relevance_grade = 0` and empty document/chunk/page references, used to measure whether the retrieval/RAG system correctly abstains instead of hallucinating.

---

## Annotation & Manual Verification Workflow

1. **Ingest Real Papers (Phase 2):** Upload academic PDFs via `POST /api/documents/upload` so PostgreSQL `documents` and `document_chunks` exist as the source of truth.
2. **Generate Unreviewed Candidates:**
   ```powershell
   & "D:\ResearchLens-AI\backend\.venv\Scripts\python.exe" evaluation\generate_candidates.py --output evaluation\datasets\candidates_unreviewed.json
   ```
   All generated items are grounded in real DB `document_id`, `chunk_id`, and `page_number` rows with verbatim `source_excerpts` and strictly tagged `review_status: "UNREVIEWED"`.
3. **Human Verification:** A human annotator inspects each candidate against its `source_excerpts` and PDF pages, writes/verifies `expected_answer`, adjusts `relevant_chunk_ids` / `relevance_grade` if needed, and promotes the item via `BenchmarkDatasetManager.approve_question(...)` (`UNREVIEWED` → `APPROVED`) or `reject_question(...)`.
   - Approval enforces non-empty `reviewer`, non-empty `expected_answer`, `>= 2` distinct documents for `cross_paper_comparison`, and empty references + `relevance_grade=0` for `unanswerable`.
4. **Target Coverage:** Aim for **30–50 `APPROVED` questions** spanning multiple papers, all 8 categories, and ~10–15% `unanswerable` abstention cases.
5. **Referential Integrity Validation:**
   ```powershell
   & "D:\ResearchLens-AI\backend\.venv\Scripts\python.exe" evaluation\validate_dataset.py --dataset evaluation\datasets\sample_benchmark.json
   ```
   Verifies every referenced document and chunk exists in PostgreSQL, every chunk belongs to a declared document, every declared page number matches the referenced chunks, and no duplicate `question_id`s exist.
6. **Coverage Report:**
   ```powershell
   & "D:\ResearchLens-AI\backend\.venv\Scripts\python.exe" evaluation\report_dataset.py --dataset evaluation\datasets\sample_benchmark.json
   ```
