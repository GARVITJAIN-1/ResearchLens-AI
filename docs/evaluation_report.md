# ResearchLens AI — End-to-End RAG Evaluation Report (Benchmark v1)

> [!IMPORTANT]
> **Automated Proxy Notice:** Answer-correctness and claim-faithfulness numbers below are deterministic lexical/numeric proxies (`is_human_verified: false`), **not** semantic accuracy or human-verified ground truth. Complete manual review using [full_e2e_rag_v1_20261218T134330Z_human_review.md](../evaluation/results/phase10/full_e2e_rag_v1_20261218T134330Z_human_review.md) before claiming human-verified accuracy.

---

## 1. Run Configuration & Integrity

- **Benchmark Dataset:** `evaluation/datasets/benchmark_v1.json` (`researchlens-v1-reviewed-draft` v`1.0.0`, 40 human-approved questions: 35 answerable across 7 categories + 5 unanswerable)
- **Frozen SHA-256 (Before & After):** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7` (verified unchanged)
- **Run Label & Timestamp (UTC):** `full_e2e_rag_v1` (`2026-12-18T13:36:13Z` → `2026-12-18T13:43:30Z`)
- **Pipeline Configuration:** Production stateless hook (`RagService.evaluate_query_stateless`), `strategy=hybrid` (Dense Gemini `gemini-embedding-001` 384-d on Qdrant Cloud + In-Memory Okapi BM25 from Neon PostgreSQL, RRF fusion), `top_k=10`, unrestricted corpus scope (`document_ids=None`), generation model `gemini-3.5-flash-lite` (`temperature=0.1`)
- **Stateless Database Isolation:** Verified `0` evaluation conversations or messages written to Neon (`documents=5`, `chunks=181`, `conversations=2`, `messages=4`).
- **Prior Run Preservation:** The earlier 3-question smoke test (`smoke_e2e_rag_v1_20261218T130952Z_*`) remains untouched.

### Execution Coverage
- **Targeted:** `40 / 40` questions (`35` answerable, `5` unanswerable)
- **Succeeded:** `39 / 40` (`34 / 35` answerable, `5 / 5` unanswerable)
- **Failed:** `1 / 40` — `rl-029` (`multi_hop`, `GEMINI_API_ERROR`: upstream `HTTP 503 UNAVAILABLE` persisted after automated SDK retries; omitted from generation/retrieval denominators cleanly with no fabricated score)
- **Not Executed (Budget Cap):** `0 / 40` (token budget cap `350,000` was not exceeded)

---

## 2. Answer Quality, Faithfulness, Citation & Abstention Metrics

### 2.1 Answer Correctness Proxies (`is_human_verified: false`)

| Metric | Score | Numerator / Denominator | Calculation & Interpretation |
| --- | ---: | --- | --- |
| **Factual Key-Term Recall** | **0.6408** | Macro mean across `34` answerable succeeded runs (`0` assigned on 3 incorrect abstentions) | Automated lexical proxy: unique normalized reference content tokens in `expected_answer` present in non-abstained answer text, averaged across `n = 34` answerable queries. Not semantic correctness. |
| **Completeness Proxy** | **0.6393** | Macro mean across `34` answerable succeeded runs | Automated lexical/numeric proxy: `0.7 × key_term_recall + 0.3 × numeric_match_rate` when expected answer contains numbers (`31` queries), otherwise `key_term_recall`. |
| **Question Relevance Proxy** | **0.6906** | Macro mean across `34` answerable succeeded runs | Automated lexical proxy: fraction of unique non-stopword query tokens addressed in generated answer text. |
| **Expected Token F1 Proxy** | **0.3279** | Macro mean across `34` answerable succeeded runs | Automated lexical token F1 overlap (`2PR/(P+R)`) between generated answer and concise benchmark reference text. Penalized naturally when generated grounded responses provide fuller cited explanations. |
| **Numeric Match Rate Proxy** | **0.6191** | Macro mean across `31` answerable runs with numeric expected tokens (`31 / 34`) | Exact normalized numeric token recall against expected numbers; `rl-010`, `rl-026`, `rl-032` scored `0.0` due to incorrect abstention. |

### 2.2 Faithfulness & Citation Verification

Computed over **31** non-abstained, succeeded answerable responses (34 answerable succeeded minus 3 abstentions: `rl-010`, `rl-026`, `rl-032`):

| Metric | Score | Numerator / Denominator | Verification Basis & Calculation |
| --- | ---: | --- | --- |
| **Micro Faithfulness Proxy** | **0.9858** | `208 / 211` atomic claims supported | Automated proxy (`is_human_verified: false`): fraction of extracted `direct_evidence` + non-duplicate `explanation` claims supported (`>= 0.45` token overlap or >=3 matching tokens + 100% numeric token match) by retrieved Neon chunk text (`3` claims unsupported: partial numeric/lexical mismatch in `rl-007` and `rl-009`). |
| **Macro Faithfulness Proxy** | **0.9843** | Mean per-question ratio across `n = 31` | Unweighted mean of per-question claim support ratios (`is_human_verified: false`). |
| **Citation Validity Rate** | **1.0000** | `68 / 68` emitted citations valid (`0` invalid) | **Deterministic / system-verified:** every emitted citation passed strict backend provenance verification (`verified === true`, mapped to a real hydrated PostgreSQL `DocumentChunk` in context). |
| **Citation Document Precision** | **1.0000** | Mean across `n = 31` (`100%` of cited chunks match benchmark docs) | Every valid citation came from the relevant ground-truth `relevant_document_ids` for that question. |
| **Citation Document Coverage** | **0.9871** | Mean across `n = 31` | Fraction of each question's `relevant_document_ids` represented among verified citations. |
| **Citation Chunk Precision** | **0.7935** | Mean across `n = 31` | Fraction of emitted valid citations whose `chunk_id` is in the benchmark's pre-annotated `relevant_chunk_ids`. |
| **Citation Chunk Coverage** | **0.7385** | Mean across `n = 31` | Fraction of benchmark `relevant_chunk_ids` cited in the final answer. |
| **Citation-to-Claim Support** | **0.6948** (macro) / **0.7062** (micro) | `149 / 211` extracted claims directly supported by their specific cited chunk (`44` claims missing inline `[C#]` tag or insufficiently overlapping the individual cited chunk) | Automated proxy: checks whether each claim is supported specifically by the chunk(s) cited on that claim (`direct_evidence` items carry explicit citations; explanatory prose sentences without inline `[C#]` tags count toward missing-citation claims). |

### 2.3 Abstention Performance

| Subset & Metric | Score | Numerator / Denominator | Notes |
| --- | ---: | --- | --- |
| **Unanswerable — Correct Abstention Rate** | **1.0000** | `5 / 5` (`rl-036`–`rl-040`) | Deterministic check: abstained (`abstained=True`) with `0` fabricated citations (`False Answer Rate = 0 / 5 = 0.0`, `Unsupported Answer Rate = 0 / 5 = 0.0`). |
| **Answerable — Incorrect Abstention Rate** | **0.0882** | `3 / 34` (`rl-010`, `rl-026`, `rl-032`) | Model conservatively abstained when multi-chunk/cross-paper or nuanced limitation evidence was incomplete or strict grounding criteria triggered abstention. |

---

## 3. Retrieval Quality Breakdown (Separated from Generation Metrics)

Computed over the **34** succeeded answerable queries (`rl-029` excluded because upstream generation failed after retrieval was wrapped in the same call record):

- **Recall@1 / @3 / @5 / @10:** `0.3240` / `0.5250` / `0.6358` / **`0.7487`**
- **Precision@1 / @3 / @5 / @10:** `0.5882` / `0.3529` / `0.2706` / `0.1735`
- **MRR@10:** **`0.7015`** | **nDCG@10:** **`0.6415`**
- **HitRate@10:** **`0.9118`** (`31 / 34` found >= 1 relevant chunk in top 10)
- **DocRecall@10:** **`0.9745`**

---

## 4. Category Performance Summary

| Category | Succeeded / Total | Key-Term Recall Proxy | Faithfulness (Supported / Total) | Valid Citations | Incorrect Abstentions (Ans) / Correct Abstentions (Unans) |
| --- | :---: | ---: | :---: | :---: | :---: |
| `factual` | `5 / 5` | `0.8523` | `27 / 27` | `8 / 8` | `0 / 5` incorrect |
| `numerical_result` | `5 / 5` | `0.8327` | `26 / 27` | `8 / 8` | `0 / 5` incorrect |
| `dataset_identification` | `5 / 5` | `0.7973` | `33 / 35` | `9 / 9` | `0 / 5` incorrect |
| `limitations` | `5 / 5` | `0.5933` | `25 / 25` | `9 / 9` | `1 / 5` incorrect (`rl-010`) |
| `methodology_identification` | `5 / 5` | `0.5734` | `38 / 38` | `11 / 11` | `0 / 5` incorrect |
| `multi_hop` | `4 / 5` (`rl-029` failed 503) | `0.4753` | `22 / 22` | `10 / 10` | `1 / 4` incorrect (`rl-026`) |
| `cross_paper_comparison` | `5 / 5` | `0.3282` | `37 / 37` | `13 / 13` | `1 / 5` incorrect (`rl-032`) |
| `unanswerable` | `5 / 5` | `—` | `—` | `0` emitted (expected) | `5 / 5` correct abstentions |

---

## 5. Latency, Token Usage & Cost

Measured across **39** succeeded requests (unsuccessful retry latency on `rl-029` was `23,031.6 ms` end-to-end):

| Stage | Count | Median (P50, ms) | P95 (ms) | Mean (ms) |
| --- | ---: | ---: | ---: | ---: |
| **Query Embedding** (Gemini `gemini-embedding-001`) | `39` | `856.6` | `1,521.0` | `923.9` |
| **Hybrid Retrieval & Hydration** (Qdrant + BM25 + Neon) | `39` | `2,057.0` | `3,780.3` | `2,450.5` |
| **Gemini Generation** (`gemini-3.5-flash-lite`) | `39` | `4,057.5` | `15,513.7` | `6,557.4` |
| **Total End-to-End** | `39` | `7,874.1` | `20,188.2` | `9,540.9` |

- **Token Consumption (`39` succeeded calls):** Prompt = `229,082` tokens, Output = `15,853` tokens, Total = **`244,935` tokens** (budget cap: `350,000`).
- **Estimated API Cost:** `None` (omitted because verified per-token pricing for `gemini-3.5-flash-lite` / `gemini-embedding-001` was not supplied to the evaluation runner).

---

## 6. Artifact Index

- Per-Question JSON: [full_e2e_rag_v1_20261218T134330Z_per_question.json](../evaluation/results/phase10/full_e2e_rag_v1_20261218T134330Z_per_question.json)
- Aggregate Metrics JSON: [full_e2e_rag_v1_20261218T134330Z_aggregate.json](../evaluation/results/phase10/full_e2e_rag_v1_20261218T134330Z_aggregate.json)
- Generated Summary Markdown: [full_e2e_rag_v1_20261218T134330Z_report.md](../evaluation/results/phase10/full_e2e_rag_v1_20261218T134330Z_report.md)
- Human-Review Templates: [full_e2e_rag_v1_20261218T134330Z_human_review.json](../evaluation/results/phase10/full_e2e_rag_v1_20261218T134330Z_human_review.json) and [full_e2e_rag_v1_20261218T134330Z_human_review.md](../evaluation/results/phase10/full_e2e_rag_v1_20261218T134330Z_human_review.md)
