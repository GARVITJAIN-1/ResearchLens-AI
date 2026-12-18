# ResearchLens AI — Phase 10 End-to-End RAG Evaluation Report

> [!NOTE]
> Automated answer-correctness and faithfulness metrics are deterministic machine proxies (`is_human_verified: false`). Review the accompanying `*_human_review.md` file before recording human-confirmed scores.

## 1. Benchmark Integrity & Run Configuration

- **Dataset:** `researchlens-v1-reviewed-draft` v`1.0.0` (`evaluation/datasets/benchmark_v1.json`)
- **SHA-256 Verified (Before):** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`
- **SHA-256 Verified (After):** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`
- **Retrieval Strategy:** `hybrid` (top_k=10, corpus_all_eligible_documents)
- **Started (UTC):** `2026-12-18T13:36:13.706807+00:00`
- **Completed (UTC):** `2026-12-18T13:43:30.818416+00:00`

## 2. Execution Coverage

- Total Questions Targeted: **40**
- Succeeded: **39** (Answerable: 34, Unanswerable: 5)
- Failed: **1**
- Not Executed (Budget Cap): **0**

## 3. Retrieval Quality (Separate from Generation Quality)

| Metric | Score |
| --- | ---: |
| Recall@1 | 0.3240 |
| Recall@3 | 0.5250 |
| Recall@5 | 0.6358 |
| Recall@10 | 0.7487 |
| MRR@10 | 0.7015 |
| nDCG@10 | 0.6415 |
| HitRate@10 | 0.9118 |
| DocRecall@10 | 0.9745 |

## 4. Answer Quality, Faithfulness, Citations & Abstention

- **Answer Correctness Proxy (`n=34`, `is_human_verified=False`):** Key-Term Recall=0.6408, Completeness=0.6393, Question Relevance=0.6906, Token F1=0.3279
- **Faithfulness (`n=31`):** Supported Claims=208/211 (micro=0.9858, macro=0.9843, unsupported=3)
- **Citation Quality (`n=31`):** Valid=68/68, Invalid=0, Missing-Citation Claims=44, Doc Precision=1.0000, Chunk Coverage=0.7385, Citation-to-Claim Support=0.6948
- **Abstention Quality:** Unanswerable (`n=5`): Correct Abstention Rate=1.0, False Answer Rate=0.0, Unsupported Answer Rate=0.0 | Answerable (`n=34`): Incorrect Abstention Rate=0.088235

## 5. Latency, Tokens & Cost

| Stage | Count | Median (ms) | P95 (ms) | Mean (ms) |
| --- | ---: | ---: | ---: | ---: |
| Query Embedding | 39 | 856.6 | 1521.0 | 923.9 |
| Retrieval | 39 | 2057.0 | 3780.3 | 2450.5 |
| Gemini Generation | 39 | 4057.5 | 15513.7 | 6557.4 |
| Total End-to-End | 39 | 7874.1 | 20188.2 | 9540.9 |

- **Tokens:** Prompt=229082, Output=15853, Total=244935
- **API Cost:** None (Estimated cost is omitted (None) because verified per-token API pricing was not supplied.)

## 6. Errors & Failures

- `rl-029` (`GEMINI_API_ERROR`): Gemini API failed after retries (HTTP 503): 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}

## 7. Per-Question Summary

| ID | Category | Status | Abstained | Faithfulness | Cit-Claim Support | End-to-End (ms) |
| --- | --- | --- | --- | ---: | ---: | ---: |
| rl-001 | factual | SUCCEEDED | False | 1.000 | 0.500 | 11395.6 |
| rl-002 | dataset_identification | SUCCEEDED | False | 1.000 | 0.833 | 5877.6 |
| rl-003 | methodology_identification | SUCCEEDED | False | 1.000 | 0.800 | 7706.5 |
| rl-004 | numerical_result | SUCCEEDED | False | 1.000 | 0.833 | 21751.2 |
| rl-005 | limitations | SUCCEEDED | False | 1.000 | 0.750 | 4909.8 |
| rl-006 | factual | SUCCEEDED | False | 1.000 | 0.800 | 12662.0 |
| rl-007 | dataset_identification | SUCCEEDED | False | 0.714 | 0.571 | 19035.5 |
| rl-008 | methodology_identification | SUCCEEDED | False | 1.000 | 0.778 | 9239.1 |
| rl-009 | numerical_result | SUCCEEDED | False | 0.800 | 0.800 | 13199.6 |
| rl-010 | limitations | SUCCEEDED | True | 1.000 | 1.000 | 7874.1 |
| rl-011 | factual | SUCCEEDED | False | 1.000 | 0.600 | 9848.4 |
| rl-012 | dataset_identification | SUCCEEDED | False | 1.000 | 0.750 | 4381.2 |
| rl-013 | methodology_identification | SUCCEEDED | False | 1.000 | 0.375 | 12113.0 |
| rl-014 | numerical_result | SUCCEEDED | False | 1.000 | 0.333 | 6002.6 |
| rl-015 | limitations | SUCCEEDED | False | 1.000 | 0.714 | 9444.0 |
| rl-016 | factual | SUCCEEDED | False | 1.000 | 0.778 | 6349.0 |
| rl-017 | dataset_identification | SUCCEEDED | False | 1.000 | 0.571 | 3984.9 |
| rl-018 | methodology_identification | SUCCEEDED | False | 1.000 | 1.000 | 12730.9 |
| rl-019 | numerical_result | SUCCEEDED | False | 1.000 | 0.400 | 16090.0 |
| rl-020 | limitations | SUCCEEDED | False | 1.000 | 0.714 | 4618.3 |
| rl-021 | factual | SUCCEEDED | False | 1.000 | 0.667 | 20014.5 |
| rl-022 | dataset_identification | SUCCEEDED | False | 1.000 | 0.727 | 32092.4 |
| rl-023 | methodology_identification | SUCCEEDED | False | 1.000 | 0.857 | 4681.4 |
| rl-024 | numerical_result | SUCCEEDED | False | 1.000 | 0.875 | 4655.8 |
| rl-025 | limitations | SUCCEEDED | False | 1.000 | 0.857 | 6238.0 |
| rl-026 | multi_hop | SUCCEEDED | True | 1.000 | 1.000 | 4321.5 |
| rl-027 | multi_hop | SUCCEEDED | False | 1.000 | 0.667 | 13339.0 |
| rl-028 | multi_hop | SUCCEEDED | False | 1.000 | 0.875 | 4974.0 |
| rl-029 | multi_hop | FAILED | None | — | — | 23031.6 |
| rl-030 | multi_hop | SUCCEEDED | False | 1.000 | 0.750 | 5275.4 |
| rl-031 | cross_paper_comparison | SUCCEEDED | False | 1.000 | 0.778 | 4769.8 |
| rl-032 | cross_paper_comparison | SUCCEEDED | True | 1.000 | 1.000 | 5762.2 |
| rl-033 | cross_paper_comparison | SUCCEEDED | False | 1.000 | 0.455 | 4337.0 |
| rl-034 | cross_paper_comparison | SUCCEEDED | False | 1.000 | 0.429 | 10804.7 |
| rl-035 | cross_paper_comparison | SUCCEEDED | False | 1.000 | 0.700 | 5324.9 |
| rl-036 | unanswerable | SUCCEEDED | True | 1.000 | 1.000 | 8179.9 |
| rl-037 | unanswerable | SUCCEEDED | True | 1.000 | 1.000 | 8684.9 |
| rl-038 | unanswerable | SUCCEEDED | True | 1.000 | 1.000 | 7356.3 |
| rl-039 | unanswerable | SUCCEEDED | True | 1.000 | 1.000 | 14047.5 |
| rl-040 | unanswerable | SUCCEEDED | True | 1.000 | 1.000 | 8023.9 |
