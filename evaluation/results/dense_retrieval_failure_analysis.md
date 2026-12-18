# ResearchLens AI — Phase 8.2: Dense Retrieval Failure Analysis

**Analyzed Artifacts (Read-Only):**
- Live baseline JSON: [baseline_dense_v1_20261217T160010Z.json](file:///c:/Users/Garvit%20Jain/OneDrive/Desktop/DocuMind/DocuMind-AI/evaluation/results/baseline_dense_v1_20261217T160010Z.json)
- Live baseline Markdown: [baseline_dense_v1_20261217T160010Z.md](file:///c:/Users/Garvit%20Jain/OneDrive/Desktop/DocuMind/DocuMind-AI/evaluation/results/baseline_dense_v1_20261217T160010Z.md)
- Frozen benchmark: [benchmark_v1.json](file:///c:/Users/Garvit%20Jain/OneDrive/Desktop/DocuMind/DocuMind-AI/evaluation/datasets/benchmark_v1.json) (`SHA-256: E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`)
- Extracted 181-chunk corpus reference: `corpus_dump.txt` (5 papers, 181 embedded chunks)

**Corpus Document Legend:**
| Short Label | Document UUID | Paper File | Short Description |
| --- | --- | --- | --- |
| `Erkek2026` | `fedb2d6f-73f3-4783-818e-bdf3e50bd9f7` | `s10207-026-01274-6.pdf` | Hydroelectric digital twin + IF/EE/OC-SVM/LOF ensemble + SHAP (37 chunks) |
| `Meli2024` | `f0b3653d-b989-4577-9b6d-0c98a9bf2154` | `2404.09871v4.pdf` | PCMCI causal discovery + OUAD on SWaT & Pepper (17 chunks) |
| `Pinto2024` | `a3b40c30-2988-4a7f-a8db-c407a76479b5` | `s44196-024-00644-z.pdf` | VAE-LSTM (115 features) unsupervised anomaly detection on SWaT (39 chunks) |
| `Siddique2025` | `5f6ec740-ca0e-4b34-af2a-2412a742e98a` | `1-s2.0-S2773186325000714-main.pdf` | GAN-LSTM IDS with Chi-Square/PCA/scaling on SWaT & WADI (52 chunks) |
| `Birihanu2025` | `2801c206-b94a-48af-a17b-6ee72329319a` | `frai-7-1508821.pdf` | Correlation-based (LCM/LCV) + MGD + SHAP on SWaT, HIL-HAI, IoT-Modbus (36 chunks) |

---

## Executive Summary

Across all **35 answerable questions** (`35/35` succeeded, `0` API errors, `limit=10`, unrestricted collection `researchlens_gemini_embedding_001_384`), pure Gemini dense retrieval (`gemini-embedding-001`, `384d`) exhibits a sharp split between **paper-level localization** and **chunk-level evidence precision**:

- **Document localization is near-ceiling (`DocRecall@10 = 0.9848`, `DocRecall@1 = 0.8010`), while chunk recall is moderate (`Recall@1 = 0.2576`, `Recall@5 = 0.5005`, `Recall@10 = 0.6206`, `MRR@10 = 0.6073`, `nDCG@10 = 0.5218`).**
- **33 of 35 questions** achieve `DocRecall@10 = 1.0000` (retrieving the right paper(s) in top-10), yet **17 of those 33** miss some or all target chunks (`11` partial chunk recall; **`6` complete zero-hit failures** at `@10`: `rl-003`, `rl-010`, `rl-011`, `rl-013`, `rl-020`, `rl-031`).
- **Strongest categories:** `numerical_result` (`Recall@10 = 1.0000`, `MRR@10 = 0.9000`, `nDCG@10 = 0.8741`) and `dataset_identification` (`Recall@10 = 0.8833`, `MRR@10 = 0.7667`). Dense retrieval performs reliably when queries match dense numerical/dataset summary blocks.
- **Weakest categories:** `cross_paper_comparison` / `multi_document` (`Recall@10 = 0.1744`, `nDCG@10 = 0.2219`), `limitations` (`Recall@10 = 0.3667`, `MRR@10 = 0.2556`, `nDCG@10 = 0.2339`), `multi_hop` (`Recall@10 = 0.6200`, `nDCG@10 = 0.4697`), and `methodology_identification` (`Recall@10 = 0.5000`, `nDCG@10 = 0.4838`).
- **Primary empirical failure drivers:**
  1. **Cross-paper SWaT terminology collision:** `4` of the `5` papers evaluate SWaT; dense embeddings frequently surface generic SWaT preprocessing/attack passages from another paper (`rl-011`, `rl-013`, `rl-003`, `rl-010`).
  2. **Intro/Lit-Review/Abstract dominance & single-paper monopolization in multi-document queries (`rl-031`):** High-level conceptual chunks (`Abstract`, `Section 2`, `Conclusions`) outrank implementation and quantitative sections, and one paper (`Erkek2026`) consumes up to `9/10` slots.
  3. **Chunk boundary misalignment & topic dilution (`rl-003`, `rl-010`, `rl-020`):** Long multi-topic chunks (e.g., all 5 limitations + preceding Conclusion text in `rl-020`; Pepper analysis + Conclusion + References in `rl-010`) dilute 384d vectors, allowing adjacent/summary chunks (`#1`–`#2`) to outscore the exact gold chunk.
  4. **Lexical identifier & table/appendix specificity mismatches (`rl-011`, `rl-013`):** Exact identifiers (`P501`, `UV401`, `51/40/15/115` in Appendix `Step 1`) lack sparse lexical weighting in pure dense search.

---

## 1. Investigation of the Six Zero-Hit Questions (`Recall@10 = 0.0000`)

All six zero-hit queries achieved **`DocRecall@10 = 1.0000`** — meaning the correct paper was present in top-10 in every single case, yet the exact ground-truth chunk(s) fell outside the top-10 ranking.

### 1.1 `rl-003` (`methodology_identification` | `medium` | `single_document`)
- **Question:** *"Which four unsupervised anomaly detectors are combined in Erkek & Irmak's weighted voting ensemble, and how are their outputs fused?"*
- **Expected Document:** `fedb2d6f-73f3-4783-818e-bdf3e50bd9f7` (`Erkek2026`), pages `[3, 7, 10]`
- **Expected Relevant Chunks (`3`):**
  1. `8c6bc5f2-47e4-4513-adf5-8fccbf0fffe8` (p. 3, `idx=5`) — Fig. 1 overview + weighted voting contribution bullets (IF, EE, OC-SVM, LOF).
  2. `61977c78-81f4-42fa-bdf0-3c1cc60b436d` (p. 7, `idx=12`) — Sec. 3.1 formal equations Eqs. (1)–(5): binary outputs $b_i(t)\in\{0,1\}$, weighted sum $S_t=\sum(w_i,b_i(t))$, threshold $\tau$.
  3. `7efe0ead-e139-4c99-85c7-174046735775` (p. 10, `idx=20`) — Sec. 3.6 validation-based weights & linear combination of model outputs.

| Rank | Score | Chunk ID | Paper / Doc ID | Page | Rel Doc | Retrieved Concept & Evidence Gap |
| ---: | ---: | --- | --- | ---: | :---: | --- |
| 1 | `0.728225` | `45915509-fc8c-433d-a5bc-0dd3e02b822b` | `Erkek2026` (`fedb2d6f...`) | 10 | Yes | **Sec. 3.5** lists IF/EE/OC-SVM/LOF & starts **Sec. 3.6**, stopping right before weights/fusion sentence |
| 2 | `0.727252` | `8b13f179-c9fc-4ba9-9e97-542d61b95606` | `Erkek2026` (`fedb2d6f...`) | 14 | Yes | Fig. 4 SHAP heatmap stating ensemble compensates for single-model oversensitivity (no fusion weights/formula) |
| 3 | `0.721205` | `f73bd025-b745-449b-b4f3-dd8aeed6c200` | `Pinto2024` (`a3b40c30...`) | 7 | No | Unsupervised Isolation Forest baseline description |
| 4 | `0.714970` | `10ae3a11-48b7-45ed-a2b0-a0f0b1bb7a0b` | `Birihanu2025` (`2801c206...`) | 2 | No | LCV / MGD anomaly detection overview |
| 5 | `0.706923` | `aac33f1a-9f89-4f9f-a45f-732f1b7a625c` | `Meli2024` (`f0b3653d...`) | 6 | No | Bibliography / references list |
| 6 | `0.706121` | `1639a62f-fce1-4698-aa33-7dff40f3f7ff` | `Birihanu2025` (`2801c206...`) | 13 | No | Author contributions boilerplate |
| 7 | `0.706107` | `d221e9cd-8373-4c64-b6ef-5d427d6968e1` | `Pinto2024` (`a3b40c30...`) | 13 | No | Lagged features & Table 4 metrics |
| 8 | `0.704182` | `fadde1d8-022b-4654-9ec3-2afc9f82fa76` | `Pinto2024` (`a3b40c30...`) | 8 | No | Table 2 hyperparameter search (mentions LOF/IF) |
| 9 | `0.701281` | `21ae1c0c-d3db-4497-ae4b-e21a8f5ab8fe` | `Pinto2024` (`a3b40c30...`) | 4 | No | MST-DVGAN related work summary |
| 10 | `0.693519` | `c25d70e6-9907-450a-afc5-7ba25e508a0a` | `Erkek2026` (`fedb2d6f...`) | 1 | Yes | Title + Abstract (mentions heterogeneous ensemble & weighted voting without binary fusion or weight rules) |

- **Why retrieved differed from expected:** Rank `#1` (`45915509`, `idx=19`) sits **immediately before** gold chunk `7efe0ead` (`idx=20`) on p. 10 and contains all four detector subsections (`3.5.1–3.5.4`) plus the `3.6 Weighted voting ensemble strategy` heading, stopping right at `"weights are assigned based"`. Meanwhile `61977c78` (p. 7) contains extracted math symbols (`t = Xt − Xˆt`, `bi(t)`, `St = k i=1 wi, bi(t)`) alongside `Fig. 2`, reducing prose similarity to the question, while cross-paper unsupervised detector chunks (`#3`–`#9`) crowd out ranks 3–9.

---

### 1.2 `rl-010` (`limitations` | `medium` | `single_document`)
- **Question:** *"Why does Meli (2024) exclude SWaT attacks lasting less than ~3 minutes, and what specific directions for future work are identified regarding causal model complexity and alarm-threshold sensitivity?"*
- **Expected Document:** `f0b3653d-b989-4577-9b6d-0c98a9bf2154` (`Meli2024`), pages `[2, 3, 6]`
- **Expected Relevant Chunks (`3`):**
  1. `13a2b8d5-cd7a-4a76-831f-58dfa130b890` (p. 2, `idx=4`) — Sec. III Algorithm 1 Lines 3–4 subsampling by main frequency components.
  2. `c1b33c44-b592-4044-a217-d5988ae23cf7` (p. 3, `idx=7`) — Sec. IV-A statement that adequate SWaT sampling interval is $\approx 3$ min, excluding shorter attacks.
  3. `69547a8b-c4f0-4101-9ff6-2e010134c439` (p. 6, `idx=14`) — Sec. VI future work on non-linear/nonanalytical causal structures and alarm threshold $\bar{e}$.

| Rank | Score | Chunk ID | Paper / Doc ID | Page | Rel Doc | Retrieved Concept & Evidence Gap |
| ---: | ---: | --- | --- | ---: | :---: | --- |
| 1 | `0.749138` | `c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9` | `Meli2024` (`f0b3653d...`) | 1 | Yes | Title + Abstract summarizing causal discovery for CPS (no 3-min rule or future work) |
| 2 | `0.740378` | `ae9b21ff-4a0d-4292-a8c2-ac825f820a4a` | `Meli2024` (`f0b3653d...`) | 4 | Yes | Table I list of SWaT attack scenarios + Pepper overview (no subsampling reason) |
| 3 | `0.739096` | `ceab8329-ba5f-43e4-84a4-9793094b919d` | `Pinto2024` (`a3b40c30...`) | 3 | No | Discussion of attack detection on SWaT in Pinto et al. |
| 4 | `0.738242` | `8880c18d-60e3-48b8-8c26-bb4dc0c11ee3` | `Siddique2025` (`5f6ec740...`) | 17 | No | Siddique Conclusion & Future Work (cross-paper future-work collision) |
| 5 | `0.737294` | `751551f7-180c-4421-aa39-c60c4b97f793` | `Birihanu2025` (`2801c206...`) | 12 | No | Birihanu MGD limitations/conclusions (cross-paper collision) |
| 6 | `0.736254` | `01103619-d7a4-4681-ba5a-b5064b819e14` | `Meli2024` (`f0b3653d...`) | 6 | Yes | References `[11]–[25]` |
| 7 | `0.732966` | `8ed87a6c-1aa1-474a-b934-c5951ce91f91` | `Siddique2025` (`5f6ec740...`) | 5 | No | SWaT vs. WADI thresholding discussion |
| 8 | `0.732242` | `ec0d7b69-b956-40dc-96fe-51eb4b1ffc57` | `Pinto2024` (`a3b40c30...`) | 6 | No | Pinto Table 1 SWaT attack catalog |
| 9 | `0.732047` | `24bc834e-fb28-4c0c-af02-445c2aec26a2` | `Erkek2026` (`fedb2d6f...`) | 17 | No | Erkek Declarations / Limitations / Code Availability |
| 10 | `0.731715` | `266f77eb-7c00-4a27-a068-309d6ed35e0c` | `Meli2024` (`f0b3653d...`) | 4 | Yes | Normal causal models & Table II metrics |

- **Why retrieved differed from expected:** Compound two-part query (`"exclude SWaT attacks lasting less than ~3 minutes"` + `"future work"` + `"causal model complexity"` + `"alarm-threshold"`). Every sub-topic matched generic chunks across all 5 papers (`Siddique2025` future work `#4`, `Birihanu2025` conclusions `#5`, `Erkek2026` limitations `#9`, `Meli2024` abstract/Table I `#1–#2`). Meanwhile, in `69547a8b` (p. 6), the two future-work sentences are buried below ~70% Pepper LED/Joints/Wheels text and above `REFERENCES [1]-[3]`, and in `c1b33c44` (p. 3), `≈3 min` appears briefly between Pearson linear math and Pepper description.

---

### 1.3 `rl-011` (`factual` | `easy` | `single_document`)
- **Question:** *"Why did Pinto et al. (2024) deliberately retain zero/low-variance features and highly correlated variables (such as P501 and UV401) in SWaT preprocessing?"*
- **Expected Document:** `a3b40c30-2988-4a7f-a8db-c407a76479b5` (`Pinto2024`), pages `[7, 16]`
- **Expected Relevant Chunks (`2`):**
  1. `1cc332c8-23d7-4337-af14-2329c3f84b4b` (p. 7, `idx=15`) — Sec. 4.2 explaining all features can potentially become attack surfaces and correlated sensors capture interconnected pump/tank behavior.
  2. `5ee267d4-256f-4348-b98d-35a103f99068` (p. 16, `idx=34`) — Conclusion discussion mentioning retaining all features despite correlation (`P501`, `UV401`).

| Rank | Score | Chunk ID | Paper / Doc ID | Page | Rel Doc | Retrieved Concept & Evidence Gap |
| ---: | ---: | --- | --- | ---: | :---: | --- |
| 1 | `0.762594` | `c89627b1-02d8-414c-8e7f-9f17a451c931` | `Siddique2025` (`5f6ec740...`) | 5 | No | **Siddique Sec. 3.2 Dataset preprocessing** (Chi-Square feature selection removing features, SWaT tag legend `FIT504`, `P101`) |
| 2 | `0.734756` | `88aaeb68-555c-450f-9c08-5c21d99e99da` | `Siddique2025` (`5f6ec740...`) | 6 | No | Siddique Table 2 SWaT/WADI attack types |
| 3 | `0.734160` | `c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a` | `Birihanu2025` (`2801c206...`) | 6 | No | Birihanu Sec. 4.1 SWaT dataset description |
| 4 | `0.731627` | `ef2b87c3-a2ec-4c32-beb9-0303023d35ab` | `Birihanu2025` (`2801c206...`) | 6 | No | Birihanu combined dataset counts |
| 5 | `0.730992` | `8ed87a6c-1aa1-474a-b934-c5951ce91f91` | `Siddique2025` (`5f6ec740...`) | 5 | No | Siddique WADI/SWaT attack complexity |
| 6 | `0.726914` | `266f77eb-7c00-4a27-a068-309d6ed35e0c` | `Meli2024` (`f0b3653d...`) | 4 | No | Meli SWaT causal variable selection (33/51) |
| 7 | `0.724775` | `9669c420-c210-46e0-94ac-90d88d5b69e2` | `Pinto2024` (`a3b40c30...`) | 5 | Yes | Pinto excluded SWaT attack scenarios (no variance/correlation rationale) |
| 8 | `0.718384` | `c1b33c44-b592-4044-a217-d5988ae23cf7` | `Meli2024` (`f0b3653d...`) | 3 | No | Meli Pearson correlation / SWaT dataset intro |
| 9 | `0.717152` | `784d24c1-60bb-4445-8242-187d513760c7` | `Siddique2025` (`5f6ec740...`) | 5 | No | Siddique SWaT plant facility intro |
| 10 | `0.717069` | `1c3f05ca-287a-4220-9ee0-02090f2087bf` | `Pinto2024` (`a3b40c30...`) | 5 | Yes | Pinto 10-dataset screening list (no preprocessing rationale) |

- **Why retrieved differed from expected:** Classic **cross-paper SWaT preprocessing collision + literal identifier blindness**. `"SWaT preprocessing"` plus sensor/pump identifiers (`P501`, `UV401`) matched `Siddique2025` (`#1`, `0.762594`) where the explicit heading `3.2. Dataset preprocessing` and SWaT sensor/actuator tag legend (`FIT504`, `P101`) sit at the top of the chunk — even though Siddique *eliminates* features via Chi-Square while Pinto *retains* them! Conversely, `Pinto2024` gold chunk `1cc332c8` opens with header boilerplate and `"first six hours of traffic ... hydroelectric plant"` before mentioning variance/correlation mid-chunk.

---

### 1.4 `rl-013` (`methodology_identification` | `medium` | `single_document`)
- **Question:** *"How does Pinto et al. (2024) describe combining original, Rolling Window Statistics (RWSF), and time-shifted features to build the stated 115-feature dataset?"*
- **Expected Document:** `a3b40c30-2988-4a7f-a8db-c407a76479b5` (`Pinto2024`), page `[14]`
- **Expected Relevant Chunk (`1`):**
  1. `146d5776-ce27-4f62-9572-07f71e8cd18a` (p. 14, `idx=28`) — Step 1 Appendix list detailing `51` original + `40` RWSF (mean, median, std, max, min over 120s) + `15` TF (10/20/30s lags) = stated `115` features.

| Rank | Score | Chunk ID | Paper / Doc ID | Page | Rel Doc | Retrieved Concept & Evidence Gap |
| ---: | ---: | --- | --- | ---: | :---: | --- |
| 1 | `0.704315` | `ef2b87c3-a2ec-4c32-beb9-0303023d35ab` | `Birihanu2025` (`2801c206...`) | 6 | No | Birihanu combined normal+attack feature dataset discussion |
| 2 | `0.685079` | `b7724eb5-0a8e-473c-abac-1534ea5ee5ad` | `Birihanu2025` (`2801c206...`) | 7 | No | Birihanu fixed-size window segmentation & preprocessing |
| 3 | `0.682921` | `0e7d94ff-8abf-482b-a0cd-826799663125` | `Pinto2024` (`a3b40c30...`) | 7 | Yes | **Pinto Sec. 4.2/4.3 summary**: literally states `115 features, with 51 original, 40 RWSF (120 s), 15 TF (10, 20, 30 s)`, lacking the 5 summary statistics list from p. 14 |
| 4 | `0.680988` | `c89627b1-02d8-414c-8e7f-9f17a451c931` | `Siddique2025` (`5f6ec740...`) | 5 | No | Siddique Sec. 3.2 preprocessing techniques |
| 5 | `0.680916` | `d221e9cd-8373-4c64-b6ef-5d427d6968e1` | `Pinto2024` (`a3b40c30...`) | 13 | Yes | Discusses lagged features enabling temporal dependencies + Table 4 |
| 6 | `0.677393` | `1cc332c8-23d7-4337-af14-2329c3f84b4b` | `Pinto2024` (`a3b40c30...`) | 7 | Yes | Defines RWSF (mean/median/std/max/min) & TF definitions + `115` summary |
| 7 | `0.676884` | `ebca26dc-58ff-42f5-994a-4f127e3239d9` | `Siddique2025` (`5f6ec740...`) | 8 | No | Siddique sliding window technique & feature scaling |
| 8 | `0.672432` | `773eb532-cc04-47f7-948a-950c238f27c6` | `Siddique2025` (`5f6ec740...`) | 11 | No | Operational framework & Table 7 metrics |
| 9 | `0.672100` | `88aaeb68-555c-450f-9c08-5c21d99e99da` | `Siddique2025` (`5f6ec740...`) | 6 | No | Table 2 SWaT/WADI attack classes |
| 10 | `0.670377` | `c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a` | `Birihanu2025` (`2801c206...`) | 6 | No | Birihanu SWaT overview |

- **Why retrieved differed from expected:** Notably, **Ranks `#3` (`0e7d94ff`, p. 7) and `#6` (`1cc332c8`, p. 7) DO contain Pinto's core `51 + 40 RWSF + 15 TF = 115` evidence**, but `rl-013` tags only p. 14 (`146d5776`, Step 1 bullet outline) as its gold chunk. That reveals a dual cause: (a) dense embeddings scored Birihanu's window/dataset chunks (`#1–#2`) slightly higher (`0.7043` vs `0.6829`), and (b) within Pinto itself, the cleaner prose chunks on p. 7 outranked the bulleted Step 1 outline on p. 14 (`0.6829` & `0.6774`).

---

### 1.5 `rl-020` (`limitations` | `medium` | `single_document`)
- **Question:** *"What five model limitations—covering lower WADI recall, static anomaly thresholding, computational complexity and training time, hyperparameter sensitivity including mode collapse, and potential overfitting to training data—does Siddique et al. (2025) identify in Section 5.2?"*
- **Expected Document:** `5f6ec740-ca0e-4b34-af2a-2412a742e98a` (`Siddique2025`), page `[15]`
- **Expected Relevant Chunk (`1`):**
  1. `8bf1c54e-f915-4514-ad61-126425f8c69c` (p. 15, `idx=40`) — Entire Section `5.2. Limitations of the research` listing all 5 bullets.

| Rank | Score | Chunk ID | Paper / Doc ID | Page | Rel Doc | Retrieved Concept & Evidence Gap |
| ---: | ---: | --- | --- | ---: | :---: | --- |
| 1 | `0.756202` | `a75a08de-b99d-4295-8717-a178c9cb8a12` | `Siddique2025` (`5f6ec740...`) | 14 | Yes | **Sec. 5.1 bullet**: `"Excellent Recall in SWaT but Lower Recall in WADI"` + Table 8 (covers only 1 of 5 limitations) |
| 2 | `0.748128` | `3fb8e28e-660b-4fc0-9db4-cf68fc73bddf` | `Siddique2025` (`5f6ec740...`) | 15 | Yes | Continuation of **5th bullet** (`"overfitting to specific dataset characteristics..."`) + Sec. `5.3` deployment challenges |
| 3 | `0.741829` | `8880c18d-60e3-48b8-8c26-bb4dc0c11ee3` | `Siddique2025` (`5f6ec740...`) | 17 | Yes | Future research scope |
| 4 | `0.734282` | `80a8e7d4-1705-4041-84f8-f796a0dc8714` | `Siddique2025` (`5f6ec740...`) | 9 | Yes | Optimization/hyperparameter Table 5 (SGD/Adam) |
| 5 | `0.733078` | `e7e11998-d67f-4c8b-97c1-3585959421d9` | `Siddique2025` (`5f6ec740...`) | 18 | Yes | References (including WADI citation) |
| 6 | `0.730089` | `b4ce1bc5-60d5-4ec4-a8a0-9aa164c7532c` | `Siddique2025` (`5f6ec740...`) | 16 | Yes | SME deployment cost / complexity discussion |
| 7 | `0.729791` | `b57d37ec-68d4-45bc-a693-9bafacf4f846` | `Siddique2025` (`5f6ec740...`) | 3 | Yes | Motivation/gaps in prior univariate models |
| 8 | `0.729057` | `8a2f3742-b093-49e4-85bc-8bc981f616a4` | `Siddique2025` (`5f6ec740...`) | 12 | Yes | SWaT vs. WADI optimization note + Sec. 4.3 |
| 9 | `0.723209` | `c895fc8d-1f92-4cb1-affe-69cadd64f464` | `Siddique2025` (`5f6ec740...`) | 15 | Yes | Sec. 5.4 privacy concerns |
| 10 | `0.721240` | `edad405c-6de6-4207-bdb1-46050cdb7f82` | `Siddique2025` (`5f6ec740...`) | 16 | Yes | Sec. 5.4 anonymization discussion |

- **Why retrieved differed from expected:** All 10/10 hits landed in `Siddique2025` (`DocR@10=1.0`), and the retriever literally hit the **chunks immediately before (`idx=38`, `#1`) and immediately after (`idx=41`, `#2`)** the gold chunk (`idx=40`, `8bf1c54e`)! Two verified factors explain why `8bf1c54e` lost to its neighbors and even to `References` (`#5`):
  1. `8bf1c54e` opens with 3 lines from Section 5.1 conclusion praise (`"outperforms existing approaches like MAD-GAN and has strong potential..."`), then spans all 5 detailed limitations (~2,400 chars), diluting any single theme in 384d dense pooling while suffering Elsevier mid-word soft-hyphens (`nega­ tive`, `process­ ing`, `conver­ gence`, `general­ ization`).
  2. Notice `rl-020` explicitly includes `"Section 5.2"`, which cannot be cleanly anchored lexically without BM25 or metadata/section matching (`sec=5.2...` is not boosted by vector-only search).

---

### 1.6 `rl-031` (`cross_paper_comparison` | `hard` | `multi_document`)
- **Question:** *"Compare how Erkek & Irmak (2026) and Birihanu & Lendák (2025) integrate SHAP for explainable CPS/ICS anomaly detection."*
- **Expected Documents (`2`):** `Erkek2026` (`fedb2d6f...`) & `Birihanu2025` (`2801c206...`), pages `[3, 4, 6, 12, 13]`
- **Expected Relevant Chunks (`6`):**
  - `Erkek2026`: `8c6bc5f2` (p. 3), `1616b576` (p. 13), `5368281b` (p. 13)
  - `Birihanu2025`: `c0f8b302` (p. 6), `34b101d5` (p. 4), `7c5dc97a` (p. 12)

| Rank | Score | Chunk ID | Paper / Doc ID | Page | Rel Doc | Retrieved Concept & Evidence Gap |
| ---: | ---: | --- | --- | ---: | :---: | --- |
| 1 | `0.781741` | `0c45008e-6d7d-4044-9f49-c32bef12e42f` | `Erkek2026` (`fedb2d6f...`) | 5 | Yes | **Sec. 2.3 XAI literature review** discussing SHAP generally (not Erkek's pipeline or Birihanu) |
| 2 | `0.774557` | `0541997e-0747-4db4-974b-413001f6fef0` | `Birihanu2025` (`2801c206...`) | 1 | Yes | Title + editorial header + abstract opening (generic high-level summary) |
| 3 | `0.773223` | `4fab5821-4a7d-45a7-b38c-01b62e81d17d` | `Erkek2026` (`fedb2d6f...`) | 16 | Yes | Fig. 6 SHAP plots on normal data (misses anomaly comparison on p. 13) |
| 4 | `0.770330` | `af89b1da-c8f4-42dc-a1c4-b2a3f6731cb3` | `Erkek2026` (`fedb2d6f...`) | 6 | Yes | Sec. 2.4 research gaps on XAI/DT (literature critique, not implementation) |
| 5 | `0.763952` | `648674b3-07af-47bd-be2f-68fccb6cfe69` | `Erkek2026` (`fedb2d6f...`) | 2 | Yes | Sec. 1 Intro general XAI motivation |
| 6 | `0.758969` | `c908fc2d-76f6-478f-b708-334347f7aee9` | `Erkek2026` (`fedb2d6f...`) | 2 | Yes | Sec. 1 Intro general SHAP/hydroelectric illustration |
| 7 | `0.758640` | `c25d70e6-9907-450a-afc5-7ba25e508a0a` | `Erkek2026` (`fedb2d6f...`) | 1 | Yes | Title + Abstract (brief mention of SHAP explainability layer) |
| 8 | `0.757994` | `64f100f3-1539-4606-bf3e-bebdc364ebea` | `Erkek2026` (`fedb2d6f...`) | 4 | Yes | Paper organization roadmap ("Section 3 presents...") |
| 9 | `0.755014` | `3520c320-9a3b-4deb-a8e0-071dbee0abe9` | `Erkek2026` (`fedb2d6f...`) | 18 | Yes | Bibliography references (`[12]` SHAP paper citation) |
| 10 | `0.745865` | `ff76fd23-9283-4d4b-8aa4-ea18c1698e1d` | `Erkek2026` (`fedb2d6f...`) | 17 | Yes | Sec. 6 Conclusion high-level summary |

- **Why retrieved differed from expected:** Two decisive dense-retrieval failure modes intersect here:
  1. **Literature-review & introductory bias:** Both `rl-031` query phrasing (*"integrate SHAP for explainable CPS/ICS anomaly detection"*) and Erkek's `Sec. 1 / Sec. 2.3 / Sec. 2.4 / Abstract / Conclusion` share almost identical high-level vocabulary (`"SHAP"`, `"explainable"`, `"CPS"`, `"anomaly detection"`), allowing conceptual framing chunks (`#1, #4–#10`) to outrank technical attribution chunks (`p. 3, 12, 13`).
  2. **Single-paper monopolization in unrestricted `top_k=10`:** Because `Erkek2026` mentions `"CPS"` and `"SHAP"` extensively in Sec. 1–2, it captured **`9/10` top slots**, leaving `Birihanu2025` only `#2` (p. 1 boilerplate/abstract) and crowding out `Birihanu2025`'s actual SHAP chunks (`34b101d5` p. 4, `7c5dc97a` p. 12).

---

## 2. Weak Category Analysis & Recurring Failure Patterns

| Weak Category (`n=5` each) | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | HitRate@10 | Avg Gold Chunks / Q | Total Missed Chunks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `cross_paper_comparison` | `0.0700` | `0.1300` | `0.1744` | `0.5286` | `0.2219` | `0.8000` | `6.8` (`4–10`) | `28 / 34` |
| `limitations` | `0.1000` | `0.1000` | `0.3667` | `0.2556` | `0.2339` | `0.6000` | `2.2` (`1–3`) | `7 / 11` |
| `methodology_identification` | `0.2333` | `0.4333` | `0.5000` | `0.6000` | `0.4838` | `0.6000` | `2.4` (`1–3`) | `6 / 12` |
| `multi_hop` | `0.0667` | `0.4733` | `0.6200` | `0.5333` | `0.4697` | `1.0000` | `3.2` (`2–5`) | `6 / 16` |

*(Contrast with strong categories: `numerical_result` `Recall@10=1.0000, MRR@10=0.9000`; `dataset_identification` `Recall@10=0.8833, MRR@10=0.7667`; `factual` `Recall@10=0.8000, MRR@10=0.6667`.)*

### Category Breakdown & Representative Examples
- **`cross_paper_comparison` (`rl-031` to `rl-035`):**
  - Low `Recall@10` (`0.1744`) stems partly from structural multi-chunk cardinality (`rl-032` requires `10` gold chunks across 3 papers, mathematically capping `Recall@10 <= 1.0` with zero irrelevant tolerance, while `rl-034` requires `9` across 2 papers), and critically from **per-paper slot crowding**: in `rl-032` (3 target papers), `Siddique2025` occupies `7/10` slots, `Pinto2024` `2/10`, and `Meli2024` `0/10` (`DocR@10=0.667`); in `rl-035` (5 target papers), `Siddique2025` takes `6/10` slots and `Erkek2026` `0/10` (`DocR@10=0.800`).
  - Only `rl-031` hit `0` gold chunks (`MRR@10=0.0000`); `rl-032` and `rl-033` achieved `MRR@10=1.0000` on their rank-1 hit while missing remaining comparison chunks (`8/10` and `3/4` missed).
- **`limitations` (`rl-005`, `rl-010`, `rl-015`, `rl-020`, `rl-025`):**
  - Worst `MRR@10` (`0.2556`) and worst `Precision@5` (`0.0400`) across all categories. Only `rl-005` (`Erkek2026` R2=-360.3563 numerical anomaly — unique numbers `360.3563`, `1.7158%`) succeeded cleanly (`1.0000`). The remaining four (`rl-010`, `rl-015`, `rl-020`, `rl-025`) suffered severe ranking failures (`MRR@10` of `0.0000`, `0.1111`, `0.0000`, `0.1667`). Limitation passages sit near paper ends (`Conclusions`, `Future Work`, `Limitations`) with generic vocabulary (`overfitting`, `computational`, `offline`, `future research`) shared across all 5 papers and crowded by `References` chunks.
- **`methodology_identification` (`rl-003`, `rl-008`, `rl-013`, `rl-018`, `rl-023`):**
  - Polarized performance: `rl-008` and `rl-023` scored `Recall@10=1.0000, MRR@10=1.0000`, `rl-018` hit `0.5000` (`MRR=1.0`), whereas `rl-003` and `rl-013` scored `0.0000` due to boundary splits (`45915509` vs `7efe0ead`), formal equations, and Appendix (`p. 14`) vs. summary (`p. 7`) competition.
- **`multi_hop` (`rl-026` to `rl-030`):**
  - `HitRate@10 = 1.0000` (all 5 retrieved at least one gold chunk in top-10, with `DocR@10 = 1.0000`), but `Recall@1 = 0.0667` because long compound queries (`33–44` words) combine sub-questions from distant pages (`p. 5` + `pp. 14, 16` in `rl-028`; `p. 12` Table 2 + `p. 13` SHAP in `rl-026`; `p. 5` + `p. 9` + `p. 14` in `rl-029`). One sub-topic dominates ranks `#1–#3` while secondary-page evidence drops to ranks `#6–#10` or outside top-10 (`2/3` missed in `rl-028`, `2/5` missed in `rl-029`).

### Cross-Cutting Failure Patterns (Verified Observations)
1. **Technical Identifiers & Exact Tags:** Pure dense 384d vectors under-weight exact tags (`P501`, `UV401`, `DPIT-301`, `RWSF`, `115`, `Section 5.2`) when competing papers share `"SWaT"`, `"preprocessing"`, or `"SHAP"` (`rl-011`, `rl-013`, `rl-020`).
2. **Numerical / Table vs. Conceptual Prose:** Contrary to expectations that tables always hurt dense retrieval, `numerical_result` actually **scored best overall** (`Recall@10=1.0000`, `MRR@10=0.9000`, `nDCG@10=0.8741`, covering `rl-004`, `rl-009`, `rl-014`, `rl-019`, `rl-024`) because queries explicitly mention unique paper numbers (`Table 4`, `0.87`, `VAE-LSTM`, `W=128`, `W=256`, `SWaT/Pepper`). Dense failures concentrate instead in **abstract/conceptual method & limitations prose** and **multi-paper comparisons**.
3. **PDF Extraction Artifacts:** Elsevier soft-hyphens (`nega­ tive`, `process­ ing`, `conver­ gence` in `8bf1c54e` / `rl-020`), Springer word-gluing (`andreservoirheight` in `1616b576` / `rl-026`), mathematical symbol loss (`t = Xt − Xˆt` missing $\Delta$ in `61977c78` / `rl-003`), and mixed `REFERENCES` / running page headers (`International Journal of Computational Intelligence Systems (2024) 17:236...`) alter token boundaries inside chunks.
4. **Cross-Paper Terminology Overlap:** `4` of `5` corpus papers analyze SWaT (`Meli2024`, `Pinto2024`, `Siddique2025`, `Birihanu2025`), and `4` use `SHAP` or `IF/EE/OC-SVM/LOF` baselines. Without author/paper scoping or lexical anchoring on author-unique cues (`Pinto et al.`, `Meli`, `Section 5.2`), a single query pulls wrong-paper SWaT chunks (`rl-011`, `rl-013`, `rl-003`).
5. **Long/Compound Queries & Gold Cardinality:** Mean word count for weak multi-part queries (`rl-026`–`rl-030` `33–44` words; `rl-032`/`rl-033` `42–48` words) creates multi-topic embedding averaging, favoring broad overview chunks over sparse individual hops.
6. **Relevant Passages Outside Top-10:** Because the baseline evaluation ran with `limit=10`, ranks `11+` are not logged in the JSON output; however, `corpus_dump.txt` confirms all missed chunks exist and are embedded in Qdrant, and `DocRecall@10 = 1.0` on all 6 zero-hit queries confirms retrieval surfaced the target document(s) without placing those exact chunks inside top-10.

---

## 3. Document-Level vs. Chunk-Level Retrieval (`DocRecall@10` vs. `Recall@10`)

Across the 35 answerable queries:

| Outcome Bucket | Count | Questions | Pattern |
| --- | ---: | --- | --- |
| `DocRecall@10 = 1.0` & `Recall@10 = 1.0` | **16** | `rl-001`, `rl-002`, `rl-004`, `rl-005`, `rl-006`, `rl-008`, `rl-009`, `rl-012`, `rl-014`, `rl-016`, `rl-017`, `rl-019`, `rl-021`, `rl-023`, `rl-024`, `rl-030` | All target paper(s) and 100% of gold chunks retrieved |
| `DocRecall@10 = 1.0` & `0 < Recall@10 < 1` | **11** | `rl-007` (`0.667`), `rl-015` (`0.500`), `rl-018` (`0.500`), `rl-022` (`0.750`), `rl-025` (`0.333`), `rl-026` (`0.500`), `rl-027` (`0.667`), `rl-028` (`0.333`), `rl-029` (`0.600`), `rl-033` (`0.250`), `rl-034` (`0.222`) | Correct paper(s) found, but secondary/distant/multi-hop chunks missed |
| `DocRecall@10 = 1.0` & `Recall@10 = 0.0` | **6** | `rl-003`, `rl-010`, `rl-011`, `rl-013`, `rl-020`, `rl-031` | **Correct paper(s) in top-10 (`DocR@10=1.0`), 0 gold chunks retrieved** |
| `DocRecall@10 < 1.0` | **2** | `rl-032` (`DocR=0.667`, `R=0.200`), `rl-035` (`DocR=0.800`, `R=0.200`) | Multi-paper queries (3 and 5 docs) where dense top-10 dropped 1 target paper (`Meli2024` / `Erkek2026`) |

**Key takeaway:** With `DocRecall@10 = 0.9848` (`33/35` at `1.0`), **document identification is NOT the primary bottleneck** in this 5-paper corpus. Almost all baseline error occurs in **intra-document chunk ranking** (`17/35` queries had all target documents in top-10 yet missed chunks) plus **slot crowding on 3-to-5 paper comparisons** (`rl-032`, `rl-035`).

---

## 4. Similarity Score Distributions & Latency Analysis

### 4.1 Similarity Score Distribution (`350` hits across `35` queries)

| Subset | Count | Min | P25 | Median | Mean | P75 | P95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All retrieved hits | 350 | `0.6513` | `0.7084` | `0.7314` | `0.7300` | `0.7489` | `0.7850` | `0.8265` |
| **Relevant hits** (`is_relevant=True`) | 52 | `0.6687` | `0.7277` | `0.7483` | `0.7491` | `0.7747` | `0.8057` | `0.8265` |
| **Irrelevant hits** (`is_relevant=False`) | 298 | `0.6513` | `0.7069` | `0.7289` | `0.7267` | `0.7459` | `0.7767` | `0.8150` |
| Rank-1 hits (when relevant) | 17 | `0.7317` | `0.7595` | `0.7724` | `0.7760` | `0.7919` | `0.8256` | `0.8265` |
| Rank-1 hits (when irrelevant) | 18 | `0.6720` | `0.7227` | `0.7527` | `0.7478` | `0.7621` | `0.7985` | `0.8150` |

*(Cosine similarity scores are uncalibrated inner products on normalized 384d embeddings, not calibrated probabilities.)*

**Observations:**
1. **Heavily compressed score band & distribution overlap:** Across all 350 hits, cosine scores cluster tightly between `0.6513` and `0.8265` (`IQR = 0.0405`), and the median difference between relevant (`0.7483`) and irrelevant (`0.7289`) hits is only **`+0.0194`**. Because all 5 papers share dense ICS/cybersecurity/SWaT vocabulary, irrelevant same-domain chunks reach up to `0.8150` (`rank-1 irrelevant`), while relevant chunks score as low as `0.6687`.
2. **Global score thresholding would fail:** A static `score_threshold` around `0.73` would reject over 25% of true relevant chunks (`P25 = 0.7277`), while letting through over 50% of irrelevant top-10 distractors (`median = 0.7289`).

### 4.2 Latency Analysis Across 35 Queries

| Metric (`n=35`) | Min | P25 | Median (P50) | Mean | P75 | P95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini `embed_query` (ms) | `416.33` | `471.31` | `527.57` | `668.83` | `641.60` | `1261.36` | `2387.43` |
| Qdrant `search_vectors` (ms) | `606.84` | `722.13` | `869.84` | `1008.98` | `1145.11` | `1756.88` | `2128.87` |
| End-to-end total (ms) | `1067.67` | — | `1562.27` | `1677.81` | — | `2839.82` | `3845.47` |

- **Gemini `embed_query` latency:** Predominantly fast and consistent (`median = 527.57 ms`, `IQR = 471.31–641.60 ms`), inflated toward `mean = 668.83 ms` by first-call cold-start / client initialization on the first 3 queries (`2387.43 ms`, `1520.58 ms`, `1150.3 ms`) and two occasional spikes (`1071.94 ms`, `974.64 ms`).
- **Qdrant `search_vectors` latency:** **Consistently elevated (~`722–1145 ms` IQR) across the entire 35-query run**, NOT solely caused by isolated outliers:
  - `15 / 35` queries exceeded `1000 ms`, `4 / 35` exceeded `1500 ms`, and `1` reached `2128.87 ms`, distributed evenly across the sequence (`rl-004` `2128.9`, `rl-015` `1783.7`, `rl-034` `1745.4`, `rl-032` `1409.4`, `rl-035` `1326.7`).
  - **Likely cause (verified from `vector_store.py` code inspection):** `QdrantVectorStore.search_vectors` performs **three sequential synchronous network round trips per query** (`client.collection_exists(...)`, `client.get_collection(...)`, and `client.query_points(...)`) over HTTPS to Qdrant Cloud rather than caching collection validation per store instance! Over ~300ms RTT to cloud, 3 HTTPS calls naturally produce `~700–1100+ ms` baseline search latency per query.

---

## 5. Verified Findings vs. Root-Cause Hypotheses

| Strictly Verified Empirical Findings | Root-Cause Hypotheses (For Testing in Phase 9+) |
| --- | --- |
| `DocRecall@10 = 0.9848` (`33/35` at `1.0`) vs. `Recall@10 = 0.6206`; all 6 zero-hit queries had `DocRecall@10 = 1.0`. | Re-ranking and lexical matching inside retrieved candidate sets will recover missed chunks much more than coarse doc filtering. |
| `rl-003` `#1` hit (`45915509`) sits adjacent (`idx=19`) to gold `7efe0ead` (`idx=20`) right at the Sec. 3.5/3.6 split; `rl-020` `#1` & `#2` (`idx=38, 41`) bracket gold `8bf1c54e` (`idx=40`). | Structure/section-aware chunking + slight neighbor-chunk expansion or cross-encoder reranking over top-`20/30` candidates will recover bracketed misses. |
| Irrelevant top-10 distractors overlap heavily in cosine score (`0.7069–0.7459` IQR vs. `0.7277–0.7747` for gold) due to shared SWaT/SHAP terminology across 5 papers. | Sparse BM25 fusion (RRF) on exact tokens (`P501`, `UV401`, `Section 5.2`, `115`, `Pinto`, `Meli`) and author-aware or multi-query decomposition will break intra-domain score ties. |
| `rl-031` put 9/10 slots in `Erkek2026` (mostly Sec. 1–2 Lit Review); `rl-032`/`rl-035` dropped 1 target paper each within 10 slots. | Sub-query decomposition (`multi_query` per paper/concept) or larger pre-rerank candidate pool (`K=25–30`) will prevent single-paper monopolization. |
| `QdrantVectorStore.search_vectors` makes 3 HTTPS calls per query (`collection_exists`, `get_collection`, `query_points`), matching the `722–1145 ms` IQR latency. | Caching verified collection dimensions once per session would eliminate ~2/3 of per-query Qdrant network RTT (to be tested separately; do not alter baseline evaluation settings). |

---

## 6. Ranked Improvement Recommendations (Expected Benefit vs. Complexity)

| Rank | Approach | Expected Benefit | Implementation Complexity | Failures Addressed & Rationale |
| :---: | --- | :---: | :---: | --- |
| **1** | **Dense + BM25 Hybrid Retrieval** (Reciprocal Rank Fusion over Gemini dense + PostgreSQL/BM25 sparse) | **Very High** | **Medium** | Directly addresses **exact-token & author-cue misses** (`rl-011` `P501`/`UV401`/Pinto retention, `rl-013` `115`/`RWSF`, `rl-020` `Section 5.2` despite soft hyphens, `rl-003` Sec. `3.6`) while preserving `numerical_result` dense strengths (`MRR=0.90`). Best all-around Phase 9 upgrade matching `HybridRetrieverProtocol`. |
| **2** | **Cross-Encoder Reranking** (top-`25/30` candidates -> reranked top-`10`) | **High** | **Low–Medium** | Directly resolves **lit-review vs. implementation inversions** (`rl-031` Sec. 2.3 outscoring Sec. 3/4), **bracketed neighbor inversions** (`rl-020` `idx=38/41` beating `idx=40`), and **same-score SWaT collisions** (`rl-011`, `rl-015`, `rl-025`), because joint query-passage attention penalizes generic abstracts/references. *(Requires wider candidate retrieval `top_k >= 25` first so gold chunks enter the pool.)* |
| **3** | **Multi-Query Retrieval / Sub-Question Decomposition** | **High** (for `cross_paper` & `multi_hop`) | **Medium** | Directly solves **multi-paper slot crowding** (`rl-031`–`rl-035`) and **compound two-part dilution** (`rl-010` 3-min subsampling + future work; `rl-026` Table 2 + SHAP; `rl-028` p. 5 + p. 14/16), issuing balanced sub-queries per paper/clause before merging top-10. |
| **4** | **BM25 Lexical Retrieval Alone** | **Moderate** (strong diagnostic baseline) | **Low** | Essential ablation benchmark for Phase 9: isolates exact keyword gains (`rl-011`, `rl-013`, `rl-020`) vs. synonym/paraphrase regressions where dense succeeds (`rl-004`, `rl-016`, `rl-030`). Insufficient alone for paraphrased queries or OCR/word-glued PDF artifacts (`andreservoirheight`). |
| **5** | **Chunking Improvements** (section-boundary alignment, reference filtering, soft-hyphen cleanup) | **Medium–High** (long-term), **High Cost** | **High** (requires DB re-ingestion & re-embedding + remapping gold `chunk_id`s) | Fixes `rl-003` (`45915509` vs `7efe0ead` mid-section split), `rl-010` (References + Pepper tail burying future work), and `rl-020` (430-token multi-bullet dilution + soft hyphens). Defer to post-benchmark ingestion revision because modifying chunks invalidates frozen `benchmark_v1.json` UUIDs. |
| **6** | **Query Rewriting** (single-shot LLM rewrite/expansion) | **Low–Medium** (risky on precise benchmarks) | **Low–Medium** | Can clarify conversational history later in Phase 10 RAG (`CONTEXTUALIZE_QUESTION_SYSTEM_PROMPT`), but standalone query rewriting adds LLM latency and risks dropping exact benchmark terminology (`RWSF`, `τ`, `PCMCI`) unless constrained by hybrid/multi-query fusion. |
