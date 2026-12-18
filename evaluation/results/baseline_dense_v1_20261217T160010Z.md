# ResearchLens AI — Phase 8 Baseline Dense Retrieval Report

- **Dataset:** `researchlens-v1-reviewed-draft` (`v1.0.0`)
- **Benchmark SHA-256:** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`
- **Run Window (UTC):** `2026-12-17T15:59:11.756907Z` -> `2026-12-17T16:00:10.493053Z`
- **Configuration:** `gemini` / `gemini-embedding-001` (`384d`, `RETRIEVAL_QUERY`), collection `researchlens_gemini_embedding_001_384`, `limit=10`, `document_ids=None`, no thresholds/filters
- **Coverage:** `35/35` answerable succeeded (`0` failed; `5` unanswerable excluded)

## Aggregate Macro Metrics

| Metric | Value |
| --- | ---: |
| Recall@1 | 0.2576 |
| Recall@3 | 0.4029 |
| Recall@5 | 0.5005 |
| Recall@10 | 0.6206 |
| Precision@1 | 0.4857 |
| Precision@3 | 0.2857 |
| Precision@5 | 0.2229 |
| Precision@10 | 0.1486 |
| MRR@10 | 0.6073 |
| nDCG@10 | 0.5218 |
| HitRate@1 (diag) | 0.4857 |
| HitRate@3 (diag) | 0.7429 |
| HitRate@5 (diag) | 0.7429 |
| HitRate@10 (diag) | 0.8286 |
| DocRecall@1 (diag) | 0.8010 |
| DocRecall@3 (diag) | 0.9267 |
| DocRecall@5 (diag) | 0.9467 |
| DocRecall@10 (diag) | 0.9848 |

> Note: Question-level relevance_grade is applied uniformly to all relevant_chunk_ids for that question because benchmark_v1 does not define per-chunk grades.

## Latency Summary (ms)

| Stage | Count | Mean | Min | P50 | P95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini `embed_query` | 35 | 668.83 | 416.33 | 527.57 | 1261.36 | 2387.43 |
| Qdrant `search_vectors` | 35 | 1008.98 | 606.84 | 869.84 | 1756.88 | 2128.87 |
| Total per-query retrieval | 35 | 1677.81 | 1067.67 | 1562.27 | 2839.82 | 3845.47 |

## Breakdown by Category

| Group | Succeeded / Attempted | Recall@1 | Recall@5 | Recall@10 | Precision@5 | MRR@10 | nDCG@10 |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `cross_paper_comparison` | 5/5 | 0.0700 | 0.1300 | 0.1744 | 0.1600 | 0.5286 | 0.2219 |
| `dataset_identification` | 5/5 | 0.3667 | 0.8333 | 0.8833 | 0.3600 | 0.7667 | 0.7327 |
| `factual` | 5/5 | 0.2667 | 0.7333 | 0.8000 | 0.2800 | 0.6667 | 0.6369 |
| `limitations` | 5/5 | 0.1000 | 0.1000 | 0.3667 | 0.0400 | 0.2556 | 0.2339 |
| `methodology_identification` | 5/5 | 0.2333 | 0.4333 | 0.5000 | 0.2400 | 0.6000 | 0.4838 |
| `multi_hop` | 5/5 | 0.0667 | 0.4733 | 0.6200 | 0.2800 | 0.5333 | 0.4697 |
| `numerical_result` | 5/5 | 0.7000 | 0.8000 | 1.0000 | 0.2000 | 0.9000 | 0.8741 |

## Breakdown by Difficulty

| Group | Succeeded / Attempted | Recall@1 | Recall@5 | Recall@10 | Precision@5 | MRR@10 | nDCG@10 |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `easy` | 10/10 | 0.3167 | 0.7833 | 0.8417 | 0.3200 | 0.7167 | 0.6847 |
| `hard` | 10/10 | 0.0683 | 0.3017 | 0.3972 | 0.2200 | 0.5310 | 0.3458 |
| `medium` | 15/15 | 0.3444 | 0.4444 | 0.6222 | 0.1600 | 0.5852 | 0.5306 |

## Breakdown by Scope

| Group | Succeeded / Attempted | Recall@1 | Recall@5 | Recall@10 | Precision@5 | MRR@10 | nDCG@10 |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `multi_document` | 5/5 | 0.0700 | 0.1300 | 0.1744 | 0.1600 | 0.5286 | 0.2219 |
| `single_document` | 30/30 | 0.2889 | 0.5622 | 0.6950 | 0.2333 | 0.6204 | 0.5718 |
