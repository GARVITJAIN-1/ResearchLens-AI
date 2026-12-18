# ResearchLens AI — Phase 10 End-to-End RAG Evaluation Report

> [!NOTE]
> Automated answer-correctness and faithfulness metrics are deterministic machine proxies (`is_human_verified: false`). Review the accompanying `*_human_review.md` file before recording human-confirmed scores.

## 1. Benchmark Integrity & Run Configuration

- **Dataset:** `researchlens-v1-reviewed-draft` v`1.0.0` (`evaluation/datasets/benchmark_v1.json`)
- **SHA-256 Verified (Before):** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`
- **SHA-256 Verified (After):** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`
- **Retrieval Strategy:** `hybrid` (top_k=10, corpus_all_eligible_documents)
- **Started (UTC):** `2026-12-18T13:09:22.174861+00:00`
- **Completed (UTC):** `2026-12-18T13:09:52.648571+00:00`

## 2. Execution Coverage

- Total Questions Targeted: **3**
- Succeeded: **3** (Answerable: 2, Unanswerable: 1)
- Failed: **0**
- Not Executed (Budget Cap): **0**

## 3. Retrieval Quality (Separate from Generation Quality)

| Metric | Score |
| --- | ---: |
| Recall@1 | 0.2500 |
| Recall@3 | 0.5000 |
| Recall@5 | 0.5000 |
| Recall@10 | 0.6000 |
| MRR@10 | 0.5833 |
| nDCG@10 | 0.5604 |
| HitRate@10 | 1.0000 |
| DocRecall@10 | 0.9000 |

## 4. Answer Quality, Faithfulness, Citations & Abstention

- **Answer Correctness Proxy (`n=2`, `is_human_verified=False`):** Key-Term Recall=0.6977, Completeness=0.6884, Question Relevance=0.8973, Token F1=0.2914
- **Faithfulness (`n=2`):** Supported Claims=18/18 (micro=1.0000, macro=1.0000, unsupported=0)
- **Citation Quality (`n=2`):** Valid=6/6, Invalid=0, Missing-Citation Claims=5, Doc Precision=1.0000, Chunk Coverage=0.6000, Citation-to-Claim Support=0.5938
- **Abstention Quality:** Unanswerable (`n=1`): Correct Abstention Rate=1.0, False Answer Rate=0.0, Unsupported Answer Rate=0.0 | Answerable (`n=2`): Incorrect Abstention Rate=0.0

## 5. Latency, Tokens & Cost

| Stage | Count | Median (ms) | P95 (ms) | Mean (ms) |
| --- | ---: | ---: | ---: | ---: |
| Query Embedding | 3 | 885.1 | 1425.3 | 965.3 |
| Retrieval | 3 | 3220.1 | 3871.7 | 2946.4 |
| Gemini Generation | 3 | 5046.1 | 7276.8 | 5329.8 |
| Total End-to-End | 3 | 9582.4 | 9975.2 | 9417.5 |

_Sample size is small (< 20); interpret median and p95 as indicative only._

- **Tokens:** Prompt=17370, Output=1088, Total=18458
- **API Cost:** None (Estimated cost is omitted (None) because verified per-token API pricing was not supplied.)

## 6. Errors & Failures

_No failed questions recorded in this run._

## 7. Per-Question Summary

| ID | Category | Status | Abstained | Faithfulness | Cit-Claim Support | End-to-End (ms) |
| --- | --- | --- | --- | ---: | ---: | ---: |
| rl-001 | factual | SUCCEEDED | False | 1.000 | 0.500 | 10018.9 |
| rl-035 | cross_paper_comparison | SUCCEEDED | False | 1.000 | 0.688 | 8651.2 |
| rl-036 | unanswerable | SUCCEEDED | True | 1.000 | 1.000 | 9582.4 |
