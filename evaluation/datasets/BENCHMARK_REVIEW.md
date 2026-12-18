# ResearchLens AI — Benchmark Candidate Review Document

- **Source file:** `evaluation/datasets/candidates_unreviewed.json` (`sha256`: `248bda9913264791...`)
- **Dataset name:** `researchlens-phase7-benchmark-candidates` (`v1.0.0`)
- **Total candidates:** `40` (all currently `UNREVIEWED` — **not approved or modified**)
- **Review rule:** Inspect each draft answer against its exact chunk excerpt and original PDF page before promoting to `APPROVED` or marking `REJECTED`.

---

## Indexed Source Papers Reference

| Document ID | Filename | Paper Title |
|---|---|---|
| `fedb2d6f-73f3-4783-818e-bdf3e50bd9f7` | `s10207-026-01274-6.pdf` | Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security |
| `f0b3653d-b989-4577-9b6d-0c98a9bf2154` | `2404.09871v4.pdf` | Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* |
| `a3b40c30-2988-4a7f-a8db-c407a76479b5` | `s44196-024-00644-z.pdf` | Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection |
| `5f6ec740-ca0e-4b34-af2a-2412a742e98a` | `1-s2.0-S2773186325000714-main.pdf` | An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks |
| `2801c206-b94a-48af-a17b-6ee72329319a` | `frai-7-1508821.pdf` | Explainable correlation-based anomaly detection for Industrial Control Systems |

---

## Batch 1: `rl-001` to `rl-010` (Papers 1 & 2 Single-Document Core)

> [!NOTE]
> **Review Scope Notice:** Batch 1 human review decisions recorded below apply solely to this Markdown review working document (`BENCHMARK_REVIEW.md`). All original candidate fields, draft expected answers, chunk IDs, and verbatim source excerpts are preserved unchanged, and `evaluation/datasets/candidates_unreviewed.json` remains unmodified (`UNREVIEWED`).

### Batch 1 Review Decision Summary

| Question ID | Decision | Category | Source Paper & Page(s) | Action Required |
|---|---|---|---|---|
| `rl-001` | **APPROVE** | `factual` | `s10207-026-01274-6.pdf` (p. 8) | Ready for future JSON approval batch (no wording edits needed) |
| `rl-002` | **REVISE** | `dataset_identification` | `s10207-026-01274-6.pdf` (pp. 11, 12) | Apply suggested Table 1 wording; re-verify split counts before approval |
| `rl-003` | **APPROVE** | `methodology_identification` | `s10207-026-01274-6.pdf` (pp. 3, 7, 10) | Visually verified Eq. (2)–(5) ($\Delta_t = \lvert X_t - \hat{X}_t \rvert$ corrected from $\epsilon$; unusual Eq. 4 comma `sum(w_i, b_i(t))` flagged) & Sec. 3.6 weights |
| `rl-004` | **APPROVE** | `numerical_result` | `s10207-026-01274-6.pdf` (p. 13, Table 4) | Flattened-table check complete; all Ensemble, AE, and LSTM-AE values visually verified |
| `rl-005` | **REVISE** | `limitations` | `s10207-026-01274-6.pdf` (pp. 12, 13, 17) | Remove unrelated second part on code availability; verify Table 3 $R^2$ |
| `rl-006` | **APPROVE** | `factual` | `2404.09871v4.pdf` (p. 2) | Ready for future JSON approval batch (no wording edits needed) |
| `rl-007` | **REVISE** | `dataset_identification` | `2404.09871v4.pdf` (pp. 3, 4) | Narrow overly broad multi-part scope; note source `Weights`/`Wheels` typo |
| `rl-008` | **APPROVE** | `methodology_identification` | `2404.09871v4.pdf` (pp. 1, 2, 3) | Visually verified Eq. (1), Alg. 1 scalar $\lvert \cdot \rvert$, and Eq. (2) 2-norm threshold $\bar{e}_{ij\tau}$ |
| `rl-009` | **REVISE** | `numerical_result` | `2404.09871v4.pdf` (pp. 4, 5) | Narrow to Table II metrics + online runtime; verify p. 4 vs p. 6 text |
| `rl-010` | **REVISE** | `limitations` | `2404.09871v4.pdf` (pp. 3, 6) | Align wording strictly to cited p. 3 & p. 6 chunks (subsampling & $\bar{e}$/nonlinear work) |

**Final Batch 1 Summary:**
- **APPROVE:** `rl-001`, `rl-003`, `rl-004`, `rl-006`, `rl-008` (`5` total — including all three PDF-verified items `rl-003`, `rl-004`, `rl-008`; note `rl-008` completes the `5 + 5 + 0 = 10` Batch 1 tally after being omitted from the draft summary list)
- **REVISE:** `rl-002`, `rl-005`, `rl-007`, `rl-009`, `rl-010` (`5`)
- **HOLD:** `none` (`0`)
- *(Dataset status unchanged: all 40 questions in `candidates_unreviewed.json` remain `UNREVIEWED`.)*

---

### `rl-001` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-001`
2. **Question:** What five functional process modules organize the physics-informed hydroelectric power plant digital twin in Erkek & Irmak (2026)?
3. **Category:** `factual`
4. **Difficulty:** `easy`
5. **Draft expected answer:** It is organized into five functional process modules: reservoir pool, generator, turbine, transformer, and line feeder.
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`)
7. **Source page number(s):** 8
8. **Relevant chunk ID(s):** `de19211e-1a9b-4496-b2ed-8bdba14f824c`, `94c1a06f-d99e-45d0-89af-b79ba6bf37f4`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     The digital twin is organized into five functional process modules: reservoir pool, generator, turbine, transformer, and
     ```
   - Excerpt 2:
     ```text
     expected nominal output behavior of the physical system from observed inputs. The digital twin is organized into five functional process modules: reservoir pool, generator, turbine, transformer, and line feeder.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OK — Straightforward Factual] Extraction note: source chunk 14 uses the PDF ligature 'ﬁve' (normalized in candidate excerpt to 'five') and neighboring prose shows Springer word-gluing artifacts ('plantspeciﬁc'). Verify exact module list on p. 8 Section 3.3.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Clear single-hop factual question with verbatim multi-chunk confirmation of all five modules.

---

### `rl-002` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-002`
2. **Question:** How many raw physical-system records, aligned development/test samples, and labeled normal vs. anomalous evaluation instances are in Erkek & Irmak's hydroelectric dataset?
3. **Category:** `dataset_identification`
4. **Difficulty:** `easy`
5. **Draft expected answer:** The dataset has 163,621 raw development records (24,234 aligned samples) and 16,667 raw external test records (2,560 aligned samples), producing 2,449 labeled evaluation samples (1,340 normal and 1,109 anomalous).
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`)
7. **Source page number(s):** 11, 12
8. **Relevant chunk ID(s):** `6e658f53-39a7-4f37-a2e3-9439a821e7dd`, `7469f9fe-bf24-40eb-acc0-c31469727091`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     In total, 163621 raw physical-system records have been acquired during the development phase. After preprocessing, timestamp synchronization, and variable matching between the physical and virtual layers, 24234 aligned multivariate recordshavebeenretainedasusabledigitaltwindevelopment samples.
     ```
   - Excerpt 2:
     ```text
     Raw field records for DT development 163,621 Aligned DT development samples 24,234 Raw field records for external test 16,667 Aligned DT test samples 2,560 Final labeled evaluation samples 2,449 Normal samples 1,340 Anomalous samples 1,109
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [VERIFY NUMBERS AGAINST PDF] Extraction note: source prose omits commas ('163621', '24234') and glues words ('recordshavebeenretainedasusabledigitaltwindevelopment'); Table 1 is flattened into linear text. Verify 163,621 / 24,234 / 16,667 / 2,560 / 2,449 (1,340 normal + 1,109 anomalous) against Table 1 on PDF p. 12.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Anchors the multi-part dataset count terminology explicitly to Table 1 ("digital twin development", "external test", and "final labeled evaluation" splits) so expected answer scoring is unambiguous. Still verify raw vs. aligned counts against PDF p. 12 Table 1 before finalizing.
    - **Suggested revised question wording:** *"According to Erkek & Irmak (2026) Table 1, how many raw field records and aligned samples were retained for digital twin development and external testing, and how are the final labeled evaluation samples partitioned into normal and anomalous classes?"*

---

### `rl-003` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-003`
2. **Question:** Which four unsupervised anomaly detectors are combined in Erkek & Irmak's weighted voting ensemble, and how are their outputs fused?
3. **Category:** `methodology_identification`
4. **Difficulty:** `medium`
5. **Draft expected answer:** It combines Isolation Forest, Elliptic Envelope, One-Class Support Vector Machine, and Local Outlier Factor. Each model outputs a binary anomaly decision (0 or 1) from digital-twin deviation features, which are combined via a linear weighted sum weighted by validation performance/stability and thresholded against tau.
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`)
7. **Source page number(s):** 3, 10
8. **Relevant chunk ID(s):** `8c6bc5f2-47e4-4513-adf5-8fccbf0fffe8`, `7efe0ead-e139-4c99-85c7-174046735775`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     A heterogeneous ensemble learning strategy combining Isolation Forest, Elliptic Envelope, One-Class Support Vector Machine, and Local Outlier Factor is developed to improve robustness against diverse cyber and operational anomaly patterns.
     ```
   - Excerpt 2:
     ```text
     This ensemble mechanism reduces sensitivity to outliers produced by any single model and enhances decision stability under fluctuating operational conditions.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [PDF VERIFIED — EXTRACTION CORRECTION] Correction: the dropped symbol in Section 3.1/chunk 12 (`'deviation vector t'`) is $\Delta_t$, **not** $\epsilon$. Equations (2)–(5) on PDF p. 7 and Section 3.6 weight assignment on PDF p. 10 have been visually verified.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Visual verification findings (`s10207-026-01274-6.pdf`):**
      1. **PDF page 7, Eq. (2):** Verified deviation expression is $\Delta_t = |X_t - \hat{X}_t|$ (confirming $\Delta_t$ rather than $\epsilon$ was dropped during text extraction).
      2. **PDF page 7, Eq. (3):** Verified binary detector outputs $b_i(t) \in \{0, 1\}$.
      3. **PDF page 7, Eq. (4):** Verified printed equation is literally $S_t = \sum(w_i, b_i(t))$ — preserve the comma exactly as printed and flag this notation as unusual (do **not** silently alter it to multiplication $w_i \cdot b_i(t)$).
      4. **PDF page 7, Eq. (5):** Verified final anomaly decision uses threshold $\tau$.
      5. **PDF page 10, Section 3.6:** Verified ensemble weights are assigned based on validation performance and detection stability.

---

### `rl-004` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-004`
2. **Question:** In Erkek & Irmak (2026) Table 4, what ROC-AUC, F1-score, False Alarm Rate (FAR), and Accuracy did the proposed ensemble achieve compared to the AE and LSTM-AE baselines?
3. **Category:** `numerical_result`
4. **Difficulty:** `medium`
5. **Draft expected answer:** The proposed weighted voting ensemble achieved ROC-AUC 0.9725, F1 0.9690, FAR 5.30%, and Accuracy 0.9710. By contrast, AE achieved ROC-AUC 0.9785, F1 0.8765, FAR 20.76%, and Accuracy 0.8754, while LSTM-AE achieved ROC-AUC 0.9830, F1 0.8544, FAR 28.23%, and Accuracy 0.8456.
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`)
7. **Source page number(s):** 13
8. **Relevant chunk ID(s):** `0b4ba746-7ace-4a21-8f97-7a5f543575a5`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Model ROC-AUC F1 FAR (%) Accuracy IF 0.9694 0.9643 6.12 0.9665 EE 0.9255 0.9187 5.07 0.9277 OC-SVM 0.8815 0.8679 4.85 0.8881 LOF 0.9692 0.9643 5.90 0.9665 AE 0.9785 0.8765 20.76 0.8754 LSTM-AE 0.9830 0.8544 28.23 0.8456 Ensemble 0.9725 0.9690 5.30 0.9710
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [PDF VERIFIED — FLATTENED TABLE CHECK COMPLETE] Table 4 columns were linearized into space-separated text without delimiters during extraction; visual verification against Table 4 on PDF p. 13 is complete and confirms all Ensemble, AE, and LSTM-AE values.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Visual verification findings (`s10207-026-01274-6.pdf`, PDF page 13, Table 4):**
      - Flattened-table verification marked **complete**; all numbers visually verified:
        - **Ensemble:** ROC-AUC `0.9725`, F1 `0.9690`, FAR `5.30%`, Accuracy `0.9710`
        - **AE:** ROC-AUC `0.9785`, F1 `0.8765`, FAR `20.76%`, Accuracy `0.8754`
        - **LSTM-AE:** ROC-AUC `0.9830`, F1 `0.8544`, FAR `28.23%`, Accuracy `0.8456`

---

### `rl-005` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-005`
2. **Question:** Why did the hydroelectric digital twin yield a negative R2 (-360.3563) for reservoir water level despite low percentage error, and what code availability restriction does Erkek & Irmak report?
3. **Category:** `limitations`
4. **Difficulty:** `medium`
5. **Draft expected answer:** The negative R2 (-360.3563) for reservoir water level occurred primarily due to the signal's low variance rather than poor prediction accuracy, as MAPE (1.7158%) and CVRMSE (1.7390%) stayed low. Additionally, the code cannot be publicly shared due to institutional restrictions (available only upon reasonable request).
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`)
7. **Source page number(s):** 12, 13, 17
8. **Relevant chunk ID(s):** `7469f9fe-bf24-40eb-acc0-c31469727091`, `0b4ba746-7ace-4a21-8f97-7a5f543575a5`, `ff76fd23-9283-4d4b-8aa4-ea18c1698e1d`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Although the reservoir-level signal produced a low R2 value, its percentage-based error remained limited (MAPE = 1.7158%; CVRMSE = 1.7390%), indicating that the reduced R2 is primarily attributable to the low variance of the signal rather than poor prediction quality.
     ```
   - Excerpt 2:
     ```text
     Reservoir water level 6661 4.4719 4.5323 1.7390 -360.3563 1.7158
     ```
   - Excerpt 3:
     ```text
     Code Availability Code cannot be publicly shared due to institutional restrictions; limited access may be provided upon reasonable request where permitted.
     ```
10. **Relevance grade:** `2 (RELEVANT)`
11. **Review notes:** [VERIFY NUMBERS AGAINST PDF] Extraction note: Table 3 row for Reservoir water level is linearized without column separators. Verify R2 = -360.3563, CVRMSE = 1.7390%, MAPE = 1.7158% on PDF pp. 12–13 and institutional code restriction on PDF p. 17. Consider whether combining negative R2 with code availability makes the question two-part.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Splits out the unrelated institutional code-availability clause so the question targets a single coherent statistical/modeling limitation, while noting Table 3 (`R2 = -360.3563`, `CVRMSE = 1.7390%`, `MAPE = 1.7158%`, PDF pp. 12–13) still warrants a visual check during table inspection.
    - **Suggested revised question wording:** *"In Erkek & Irmak's (2026) hydroelectric digital twin evaluation, why did the reservoir water-level variable exhibit a strongly negative R2 (-360.3563) despite achieving low percentage prediction error (MAPE = 1.7158%, CVRMSE = 1.7390%)?"*

---

### `rl-006` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-006`
2. **Question:** What four theoretical assumptions are required for PCMCI causal discovery to be sound and complete in Meli (2024)?
3. **Category:** `factual`
4. **Difficulty:** `easy`
5. **Draft expected answer:** PCMCI requires four assumptions: (1) Causal sufficiency, (2) Causal Markov condition, (3) Faithfulness, and (4) Causal stationarity.
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`)
7. **Source page number(s):** 2
8. **Relevant chunk ID(s):** `515c32de-cd1d-4180-b532-ccb8b84707ef`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Assumption 1 (Causal sufficiency). Consider Xi, Xj ∈X. Any causal parent of them is in X.
     ```
   - Excerpt 2:
     ```text
     Assumption 2 (Causal Markov condition). If Xi is a causal parent for Xj, then the parents of Xi are not parents of Xj. Assumption 3 (Faithfulness). The causal model of X contains all causal parents following causal Markov condition. Assumption 4 (Causal stationarity). If xi t−τ is a causal parent of xj t, this holds ∀t ≤T.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OK — Extraction Note] Unicode mathematical symbols ('∈', '−', '∀', '≤') and subscript spacing ('xi t−τ') appear inline in chunk text. Conceptual question is clean and unambiguous; confirm the 4 assumption names on PDF p. 2.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Conceptual question and verbatim 4-assumption source excerpt from PDF p. 2 are clean and unambiguous.

---

### `rl-007` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-007`
2. **Question:** What benchmark datasets, sensor counts, and attack types are used to validate Meli (2024)?
3. **Category:** `dataset_identification`
4. **Difficulty:** `easy`
5. **Draft expected answer:** Meli (2024) evaluates two datasets: (1) SWaT (6-stage water filtration plant, 51 physical variables, 7 days normal + 4 days attack recordings) and (2) the SoftBank Pepper humanoid robot dataset (256 sensor readings, 14,000 nominal time points and 4,244 attack time points across 3 attack types: LED, Joints, and Weights [remote control of wheels]).
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`)
7. **Source page number(s):** 3, 4
8. **Relevant chunk ID(s):** `c1b33c44-b592-4044-a217-d5988ae23cf7`, `a6cf4874-85fd-45df-bf6c-513b0093e726`, `ae9b21ff-4a0d-4292-a8c2-ac825f820a4a`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     It is a 6-stage process, characterized by 51 physical variables representing actuators (e.g., pumps and valves) and sensors (e.g., pressure and flow meters).
     ```
   - Excerpt 2:
     ```text
     The dataset consists of 256 sensor readings, including the kinematic state of joints and wheels, accelerometers, LED and laser configurations for perception and communication. Specifically, 14000 time points are collected under nominal behavior, while 4244 time points are recorded under the effect of 3 different cyberphysical attacks: • LED, i.e., pseudo-random remote activation of LEDs;
     ```
   - Excerpt 3:
     ```text
     • Joints, i.e., remote control of joints;
     ```
   - Excerpt 4:
     ```text
     Weights, i.e., remote control of wheels.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OVERLY BROAD + SOURCE PDF TYPO + VERIFY NUMBERS] Multi-part query covering 2 datasets, variable counts, time-point splits, and attack types. Source PDF anomaly: Pepper bullet 3 literally states 'Weights, i.e., remote control of wheels' (likely author typo for 'Wheels'). Verify 51 SWaT vars, 256 Pepper vars, 14,000 nominal & 4,244 attack points on PDF pp. 3–4.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Reduces multi-part bloat so the question asks cleanly for the two dataset names, sensor/variable dimensionalities, and Pepper's three attack categories (retaining explicit reviewer caution regarding the source PDF's literal `"Weights, i.e., remote control of wheels"` typo on p. 4).
    - **Suggested revised question wording:** *"Which two benchmark datasets are used to evaluate Meli (2024), how many physical or sensor variables does each contain, and what three cyber-physical attack types are included in the SoftBank Pepper dataset?"*

---

### `rl-008` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-008`
2. **Question:** How does Meli's online anomaly detection algorithm compute causal coefficients during execution and determine broken causal links?
3. **Category:** `methodology_identification`
4. **Difficulty:** `medium`
5. **Draft expected answer:** Assuming linear dependency, Meli learns nominal Pearson correlation coefficients c^n_{ij	au} via PCMCI (keeping links above the mean). Online, at multiples of the subsampling interval ts, least squares estimates live coefficients c^{a,t}_{ij	au} and raises an anomaly alarm when |c^{a,t}_{ij	au} - c^n_{ij	au}| exceeds the 2-norm normal-error threshold e_bar_{ij	au}.
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`)
7. **Source page number(s):** 2, 3
8. **Relevant chunk ID(s):** `f59e54e5-d07f-4380-bde6-295c7a9d0e09`, `736b1fe6-909b-4db4-9efc-20b49ba3de8f`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     to measure CMI we assume linear dependency between variables and their parents. Hence, computing Equation (1) resorts to finding Pearson correlation coefficient cn i,j,τ between Xj and its parent Xi with delay τ.
     ```
   - Excerpt 2:
     ```text
     We then compute Pearson coefficients between xj t and all lagged variables such that cn ijτ ≠0 (Lines 20-27). This results in a new matrix of coefficients Ca t = {cat ijτ}, acquired from the stream of time series in Xa t . We then compare Ca t vs. Cn, computing the error »»»»»cat ijτ −cn ijτ »»»»». Whenever this error is greater than a predefined threshold ̄e, it means that the causal link between Xj and Xi with delay τ is broken, and an anomaly alarm is raised
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [PDF VERIFIED — EXTRACTION ARTIFACT RESOLVED] Extraction rendered scalar absolute-value bars as `'»»»»»cat ijτ −cn ijτ »»»»»'` and `'\bar{e}'` as `'¯e'`. Visual inspection of PDF pp. 1–3 verified Eq. (1), Algorithm 1 (Lines 20–29), and Eq. (2), clarifying the distinction between the scalar absolute difference and the 2-norm threshold.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Visual verification findings (`2404.09871v4.pdf`):**
      1. **PDF page 1, Eq. (1):** Visually verified the conditional-independence test and its conditioning set.
      2. **PDF page 2, Algorithm 1, Lines 20–29:** Visually verified least-squares online coefficient estimation and the per-link scalar **absolute-value** comparison ($|c^{a,t}_{ij\tau} - c^n_{ij\tau}|$).
      3. **PDF page 3, Eq. (2):** Visually verified the threshold $\bar{e}_{ij\tau}$ is defined as the square root of the sum of squared normal-data coefficient errors (**2-norm**).
      4. **Notation distinction:** Explicitly distinguish the **scalar absolute difference** computed online in Algorithm 1 ($|c^{a,t}_{ij\tau} - c^n_{ij\tau}|$) from the **2-norm** formula used to compute the threshold $\bar{e}_{ij\tau}$ in Eq. (2).

---

### `rl-009` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-009`
2. **Question:** What Precision, Recall, F1-score, PCMCI discovery time, and online per-iteration execution time did Meli's causal discovery method achieve on SWaT and Pepper?
3. **Category:** `numerical_result`
4. **Difficulty:** `medium`
5. **Draft expected answer:** On SWaT, it achieved 100% Precision, 100% Recall, and 100% F1 with ~25 s PCMCI discovery time. On Pepper, it achieved 66% Precision, 92% Recall, and 77% F1 with ~320 s discovery time. Online iteration runtime was 1 +/- 4 ms.
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`)
7. **Source page number(s):** 4, 5
8. **Relevant chunk ID(s):** `266f77eb-7c00-4a27-a068-309d6ed35e0c`, `ed08dd0d-9ef1-4e5b-939e-8ec8c9d5a0e8`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     we use PCMCI to identify a normal causal model for Pepper within ≈320 s, and for SWAT within ≈ 25 s.
     ```
   - Excerpt 2:
     ```text
     TABLE II: Quantitative results of OUAD in percentages (best). Following [9], RNN and TCN for SWAT are preceded by principal component filtration for better results. SWAT Pepper Pr Rec F1 Pr Rec F1 Ours 100 100 100 66 92 77
     ```
   - Excerpt 3:
     ```text
     The average and standard deviation of the computational time required by Algorithm 1 at each online iteration (Lines 17-30) is 1 ± 4 ms.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OVERLY BROAD + VERIFY NUMBERS AGAINST PDF] Asks for 5 distinct quantitative items across 2 datasets (SWaT & Pepper Pr/Rec/F1, discovery times ~25s/~320s, and online iteration time 1±4 ms). Check Table II (p. 4) vs Conclusion prose (p. 6): Conclusion writes '100% vs. 76% on SWAT, 92% vs. 95% on Pepper', mixing F1 (SWaT) and Recall (Pepper). Also note p. 4 mentions '2.2 MHz' CPU clock (original paper typo for GHz).
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Narrows the overly broad 5-metric ask to Table II classification scores (`Precision`, `Recall`, `F1-score`) plus online per-iteration execution latency, removing offline PCMCI discovery times (`~25 s` / `~320 s`) and ensuring deterministic grading against Table II (p. 4) and Section V (p. 5) while avoiding the Conclusion (p. 6) F1/Recall prose ambiguity.
    - **Suggested revised question wording:** *"According to Meli (2024) Table II, what Precision, Recall, and F1-score percentages did the proposed causal discovery method achieve on SWaT and Pepper, and what online per-iteration execution time is reported?"*

---

### `rl-010` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-010`
2. **Question:** Why were SWaT attacks shorter than ~3 minutes excluded in Meli (2024), and what methodological limitations or future improvements are stated?
3. **Category:** `limitations`
4. **Difficulty:** `medium`
5. **Draft expected answer:** Subsampling based on the dominant frequency component set SWaT's sampling interval to ~3 min, forcing exclusion of shorter attacks. The paper also assumes linear Gaussian causal dependencies, cannot visualize Pepper's 243-variable causal graph due to scale, and notes nonlinear causal structures and hyperparameter sensitivity of threshold e_bar require future study.
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`)
7. **Source page number(s):** 3, 6
8. **Relevant chunk ID(s):** `c1b33c44-b592-4044-a217-d5988ae23cf7`, `69547a8b-c4f0-4101-9ff6-2e010134c439`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     it turns out that an adequate sampling time for SWAT dataset is ≈3 min; therefore, in this paper we only evaluate attacks lasting longer than this time lapse
     ```
   - Excerpt 2:
     ```text
     Moreover, we will investigate more complex (e.g., non-linear or nonanalytical) causal structures, and perform a more extended hyperparameter analysis (e.g., on alarm threshold ̄e).
     ```
10. **Relevance grade:** `2 (RELEVANT)`
11. **Review notes:** [VERIFY AGAINST PDF] Verify the ~3 min subsampling rate note (SWaT dataset footnote/Section IV-A, p. 3) and future work limitations on nonlinear/nonanalytical causal structures and threshold '\bar{e}' (Section VI, p. 6).
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Aligns both parts strictly to the two grounded source chunks (p. 3 subsampling cutoff and p. 6 future work on nonlinear/nonanalytical structures and $\bar{e}$ sensitivity), preventing the draft expected answer from relying on unlinked facts unless additional source chunks are added.
    - **Suggested revised question wording:** *"Why does Meli (2024) exclude SWaT attacks lasting less than ~3 minutes, and what specific directions for future work are identified regarding causal model complexity and alarm-threshold sensitivity?"*

---

## Batch 2: `rl-011` to `rl-020` (Papers 3 & 4 Single-Document Core)

> [!NOTE]
> **Review Scope Notice:** Batch 2 human review decisions recorded below apply solely to this Markdown review working document (`BENCHMARK_REVIEW.md`). All original candidate questions, draft expected answers, chunk IDs, page numbers, and verbatim source excerpts are preserved unchanged, and `evaluation/datasets/candidates_unreviewed.json` remains unmodified (`UNREVIEWED`).

### Batch 2 Review Decision Summary

| Question ID | Decision | Category | Source Paper & Page(s) | Action Required |
|---|---|---|---|---|
| `rl-011` | **APPROVE** | `factual` | `s44196-024-00644-z.pdf` (pp. 7, 16) | Approved as written; all features retained as potential attack surfaces |
| `rl-012` | **REVISE** | `dataset_identification` | `s44196-024-00644-z.pdf` (pp. 5, 7) | Split into 2 questions (10 reviewed datasets vs SWaT A2 stats); preserve `"hydroelectric plant"` source anomaly |
| `rl-013` | **REVISE** | `methodology_identification` | `s44196-024-00644-z.pdf` (pp. 10, 14) | Split feature construction vs VAE loss; flag `51 + 40 + 15 = 106` vs `115` anomaly without inventing features |
| `rl-014` | **REVISE** | `numerical_result` | `s44196-024-00644-z.pdf` (pp. 13, 14, 16) | Split into 3 questions (Table 4 metrics, scenario detections, Table 5 runtime) |
| `rl-015` | **APPROVE** | `limitations` | `s44196-024-00644-z.pdf` (pp. 11, 17) | Approved as written; delayed/persistent attack effects and missing network info grounded |
| `rl-016` | **REVISE** | `factual` | `1-s2.0-S2773186325000714-main.pdf` (pp. 7, 8) | Narrow to generator synthesis of minority attacks & LSTM temporal modeling; drop overstated discriminator claims |
| `rl-017` | **APPROVE** | `dataset_identification` | `1-s2.0-S2773186325000714-main.pdf` (p. 5) | Approved as written; Table 1 splits and 11/16-day durations explicitly verified |
| `rl-018` | **APPROVE** | `methodology_identification` | `1-s2.0-S2773186325000714-main.pdf` (p. 9) | Approved as written; Eq. (13)–(14) & Table 5 (`lambda=0.1`, `tau=0.49/0.65`) confirmed |
| `rl-019` | **APPROVE WITH SOURCE ANOMALY FLAG** | `numerical_result` | `1-s2.0-S2773186325000714-main.pdf` (pp. 11, 14) | Preserve Table 7/8 values verbatim; flag SWaT/WADI `F1` vs harmonic-mean mismatch |
| `rl-020` | **REVISE** | `limitations` | `1-s2.0-S2773186325000714-main.pdf` (p. 15) | Split limitations vs deployment constraints; label `50–200 ms` & `<2 GB RAM` as source-reported constraints |

**Final Batch 2 Summary:**
- **APPROVE:** `rl-011`, `rl-015`, `rl-017`, `rl-018` (`4`)
- **APPROVE WITH SOURCE ANOMALY FLAG:** `rl-019` (`1`)
- **REVISE:** `rl-012`, `rl-013`, `rl-014`, `rl-016`, `rl-020` (`5`)
- **HOLD:** `none` (`0`)
- *(Dataset status unchanged: all Batch 2 candidates in `candidates_unreviewed.json` remain `UNREVIEWED`.)*

---

### `rl-011` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-011`
2. **Question:** Why did Pinto et al. (2024) deliberately retain zero/low-variance features and highly correlated variables (such as P501 and UV401) in SWaT preprocessing?
3. **Category:** `factual`
4. **Difficulty:** `easy`
5. **Draft expected answer:** From a cybersecurity perspective, any physical sensor or actuator—even low-variance, distribution-shifted, or 99.99%-correlated features like P501 and UV401—can become a distinct attack surface and therefore must not be excluded.
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`)
7. **Source page number(s):** 7, 16
8. **Relevant chunk ID(s):** `1cc332c8-23d7-4337-af14-2329c3f84b4b`, `5ee267d4-256f-4348-b98d-35a103f99068`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Although a common practice is to eliminate features with zero or low variance in the training set, this work chooses to retain them. From a cybersecurity perspective, all features can potentially become attack surfaces.
     ```
   - Excerpt 2:
     ```text
     To ensure comprehensive coverage of potential attack surfaces in physical systems, all available features were used for training. This included categorical features, those with low variance, differing distributions between training and test datasets, and highly correlated features like P501 and UV401, which have a 99.99% correlation.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OK — Clean Factual] Verify the 99.99% correlation figure between P501 and UV401 on PDF p. 16. Note: ingestion tagged all chunks in this paper as section='Abstract', though the content itself is on pp. 7 & 16.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Approval rationale:** The paper explicitly states that all features can potentially become attack surfaces and directly explains why low-variance and highly correlated features (`P501` and `UV401`, `99.99%`) were retained.

---

### `rl-012` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-012`
2. **Question:** Which ten datasets did Pinto et al. (2024) review before selecting SWaT, and what are the normal and attack sample counts of SWaT A2?
3. **Category:** `dataset_identification`
4. **Difficulty:** `easy`
5. **Draft expected answer:** They evaluated NGIDS-DS, TON IoT, MQTT-IOT-IDS, X-IIoTID, Edge-IIoTset, NF-UQ-NIDS-v2, MedBIoT, SWaT, WADI, and HAI. They selected SWaT A2 (51 features: 25 sensors, 26 actuators), which has 495,000 normal samples and 449,919 attack samples (with the first 6 hours / 98,200 additional stabilization samples removed during preprocessing).
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`)
7. **Source page number(s):** 5, 7
8. **Relevant chunk ID(s):** `1c3f05ca-287a-4220-9ee0-02090f2087bf`, `9669c420-c210-46e0-94ac-90d88d5b69e2`, `1cc332c8-23d7-4337-af14-2329c3f84b4b`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Analysis and evaluations were conducted on a total of ten (10) datasets. The evaluated datasets were as follows: NGIDS-DS [20], TON IoT [21], MQTT-IOT-IDS [22], X-IIoTID [23], Edge-IIoTset [24], NF-UQ-NIDS-v2 [25], MedBIoT [26], SWAT [27], WADI,1 HAI Security Dataset [28].
     ```
   - Excerpt 2:
     ```text
     The A2 version of SWAT is a high-frequency time-series dataset containing 51 features 25 sensors and 26 actuators. It comprises 449,919 samples collected during 4 days of
     ```
   - Excerpt 3:
     ```text
     attacks and 495,000 samples representing normal plant operation. According to the official documentation, the first six hours of traffic were excluded
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OVERLY BROAD + SOURCE PDF ANOMALY + VERIFY NUMBERS] Packs 10 dataset names + SWaT A2 sample counts. Extraction artifact: footnote index glued ('WADI,1'). Paper anomaly note: chunk 11 on p. 5 refers to SWaT both as 'a hydroelectric plant' and 'a water treatment plant collected by SUTD'. Verify 495,000 normal, 449,919 attack, and 98,200 stabilization samples on PDF pp. 5 & 7.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale & source anomaly rule:** Combines ten evaluated dataset names with SWaT A2 sample statistics. Verified source statistics: `495,000` normal samples, `449,919` attack samples, `51` features (`25` sensors and `26` actuators), plus removal of the first six hours and an additional `98,200` samples for stabilization. Split into two separate questions and **preserve the paper's inconsistent description of SWaT as a "hydroelectric plant" (p. 5) as a source anomaly**—do not silently correct it.
    - **Suggested split revised question wordings:**
      - **Split Question A (`rl-012a` — dataset selection):** *"Which ten benchmark datasets did Pinto et al. (2024) review prior to selecting SWaT for evaluation?"*
      - **Split Question B (`rl-012b` — SWaT A2 statistics):** *"What normal and attack sample counts, sensor/actuator feature counts, and initial/stabilization data-removal quantities are reported for SWaT A2 in Pinto et al. (2024)?"* *(Preserve reviewer note documenting the paper's inconsistent "hydroelectric plant" reference on p. 5.)*

---

### `rl-013` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-013`
2. **Question:** How are the 115 input features constructed for the VAE-LSTM model in Pinto et al. (2024), and how is its total loss computed?
3. **Category:** `methodology_identification`
4. **Difficulty:** `medium`
5. **Draft expected answer:** The 115 features combine 51 original SWaT features, 40 Rolling Window Statistics Features (mean, median, std, max, min over 120s windows on 8 seasonal sensors), and 15 Time-shifted Features (10s, 20s, 30s lags). The VAE loss is `0.5 * reconstruction_loss + 0.5 * KL_loss`.
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`)
7. **Source page number(s):** 10, 14
8. **Relevant chunk ID(s):** `2aa16110-74df-402c-a7af-be82a3e5db3f`, `146d5776-ce27-4f62-9572-07f71e8cd18a`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Crucially, VAEs implement an anomaly detection mechanism based on the total loss, which combines reconstruction loss and the Kullback–Leibler (KL) divergence, using the formula:total_loss = 0.5 × reconstruction_ loss + 0.5 × KL_loss
     ```
   - Excerpt 2:
     ```text
     Create Rolling Window Statistics Features (RWSF) to smooth data and reduce noise by calculating mean, median, standard deviation, maximum, and minimum values with a window of 120 s - Create Time-shifted Features (TF) to capture temporal dependencies by applying lags of 10, 20, and 30 s - Combine the preprocessed features: - 51 original features - 40 RWSF features - 15 TF features - The resulting dataset comprises a total of 115 features
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [EXTRACTION ARTIFACT IN FORMULA] Formula extracted without spaces/multiplication clarity: 'total_loss = 0.5 × reconstruction_ loss + 0.5 × KL_loss' (plus 'RWSF' & 'TF' bullet list flattened on p. 14). Verify 51 + 40 + 15 = 115 (note 51+40+15 sums to 106, NOT 115! — CRITICAL: check Table/Step 1 on PDF p. 14 to see why the paper sums 51 + 40 + 15 as 115 features!).
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale & source arithmetic rule:** Combines feature engineering with the VAE loss formulation. The VAE total loss formula (`0.5 × reconstruction_loss + 0.5 × KL_loss`) is explicitly supported, whereas the feature list (`51` original + `40` RWSF + `15` time-shifted = stated `115`) is arithmetically inconsistent (`51 + 40 + 15 = 106`). Split into two separate questions and **do not invent the missing 9 features or silently correct the paper's `115` count**.
    - **Suggested split revised question wordings:**
      - **Split Question A (`rl-013a` — feature construction):** *"How does Pinto et al. (2024) describe combining original, Rolling Window Statistics (RWSF), and time-shifted features to build the stated 115-feature dataset?"* *(Preserve explicit note in expected answer that `51 + 40 + 15 = 106` rather than the paper's stated `115`.)*
      - **Split Question B (`rl-013b` — VAE loss):** *"How does Pinto et al.'s (2024) VAE-LSTM compute total loss from reconstruction loss and Kullback–Leibler (KL) divergence?"*

---

### `rl-014` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-014`
2. **Question:** What AUC, Precision, Recall, F1-score, training/testing durations, and detected scenario count did VAE-LSTM (115) achieve in Pinto et al. (2024)?
3. **Category:** `numerical_result`
4. **Difficulty:** `medium`
5. **Draft expected answer:** VAE-LSTM (115) achieved AUC 0.87, Precision 0.70, Recall 0.78, F1-score 0.74 (40,490 TP, 373,566 TN, 17,034 FP, 11,403 FN), detected 23 out of 26 effective SWaT attack scenarios (4 partially), and ran in 21m 51s CPU train time (16m 36s wall) and 4m 14s CPU test time (3m 52s wall).
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`)
7. **Source page number(s):** 13, 14, 16
8. **Relevant chunk ID(s):** `d221e9cd-8373-4c64-b6ef-5d427d6968e1`, `d587022f-b50d-406e-832b-9d4f9b88041f`, `841eff44-ff84-40b9-a966-582d2fbf9611`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     VAE-LSTM (115) 0.87 40,490 373,566 17,034 11,403 0.70 0.78 0.74
     ```
   - Excerpt 2:
     ```text
     This model significantly enhances the capability to detect cyberattacks, successfully identifying 23 out of 26 attack scenarios. It also improves the consistency of detection, with only 4 scenarios being partially detected—specifically, attacks number 2, 3, 17, and 26.
     ```
   - Excerpt 3:
     ```text
     VAE-LSTM-115 CPU times: user 21 min 21 s, sys: 30.3 s, total: 21 min 51 s Wall time: 16 min 36 s CPU times: user 4 min 10 s, sys: 3.8 s, total: 4 min 14 s Wall time: 3 min 52 s
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OVERLY BROAD + VERIFY NUMBERS AGAINST PDF] Packs 7 metrics + 2 timing pairs + scenario counts. Verify Table 4 (AUC 0.87, Pr 0.70, Rec 0.78, F1 0.74; TP/TN/FP/FN) on p. 13, '23 out of 26' with '4 scenarios partially detected (2, 3, 17, 26)' on p. 14, and Table 5 CPU/wall timings on p. 16.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Packs classification metrics, scenario-level detection counts, and training/testing runtimes into a single item. Table 4 supports AUC `0.87`, Precision `0.70`, Recall `0.78`, and F1 `0.74` for `VAE-LSTM (115)`; the paper also reports `23` of `26` attack scenarios detected (`4` partially: scenarios `2, 3, 17, 26`) and Table 5 execution timings (`21m 51s` CPU / `16m 36s` wall train; `4m 14s` CPU / `3m 52s` wall test). **Split metrics, scenario results, and runtime into three separate questions.**
    - **Suggested split revised question wordings:**
      - **Split Question A (`rl-014a` — classification metrics):** *"In Pinto et al. (2024) Table 4, what AUC, Precision, Recall, and F1-score did VAE-LSTM (115) achieve?"*
      - **Split Question B (`rl-014b` — scenario detections):** *"How many of the 26 SWaT attack scenarios did VAE-LSTM (115) detect in Pinto et al. (2024), and which four scenarios were only partially detected?"*
      - **Split Question C (`rl-014c` — execution timings):** *"What training and testing CPU and wall-clock execution timings are reported for VAE-LSTM-115 in Pinto et al. (2024)?"*

---

### `rl-015` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-015`
2. **Question:** What limitations does Pinto et al. (2024) note regarding official SWaT attack labels and relying solely on physical sensor data?
3. **Category:** `limitations`
4. **Difficulty:** `medium`
5. **Draft expected answer:** Official SWaT labels only mark attack start/end timestamps rather than delayed physical onset or post-attack stabilization periods (such as scenario 6 taking 2 hours to show physical impact). In addition, relying solely on physical sensor/actuator data misses network-only threats like DDoS or malware communications, motivating future multimodal fusion.
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`)
7. **Source page number(s):** 11, 17
8. **Relevant chunk ID(s):** `f9aadb87-0e50-479d-8c67-c207f4ec3f42`, `f1e72feb-bfda-416f-8486-d475944167dc`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     the original labeling may not be entirely accurate, as it was based solely on the start and end times of attacks, without considering several important factors. First, it is possible for an attack to begin without immediately impacting the plant’s operations; some attacks may take hours before their effects become apparent. Second, the impact of an attack may persist even after the attack itself has ceased.
     ```
   - Excerpt 2:
     ```text
     relying solely on anomaly detection based on physical system data is not sufficient. To gain a more holistic view of security, it is crucial to incorporate network information. This will be a focus of future research.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OK — Clean Limitations] Well-grounded in Section 5 & Section 6 (pp. 11 & 17). Confirm exact wording on delayed physical onset and missing network traffic features.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Approval rationale:** The paper explicitly discusses inaccurate attack labels caused by delayed physical effects and persistent post-attack effects, and explicitly states that physical-system data alone is insufficient and network information should be incorporated.

---

### `rl-016` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-016`
2. **Question:** How do the LSTM generator and discriminator work together in Siddique et al.'s GAN-LSTM IDS to mitigate class imbalance in CPS datasets?
3. **Category:** `factual`
4. **Difficulty:** `easy`
5. **Draft expected answer:** Trained using an adversarial minimax objective, the LSTM-based generator takes latent noise to synthesize temporally coherent sequences resembling rare/normal patterns while the LSTM-based discriminator distinguishes genuine from synthetic traffic, enriching minority-class representation and improving rare attack sensitivity.
6. **Source paper title:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 7, 8
8. **Relevant chunk ID(s):** `6751b133-8982-4ff6-a6b5-efdfaeb6316b`, `13cfda07-4d4a-416f-b0c2-d2d6b083f2ce`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     During training, the generator receives random noise vectors as input and generates synthetic data samples that mimic the distribution of the mi nority (rare) attack classes.
     ```
   - Excerpt 2:
     ```text
     The integration of LSTM within a GAN framework further enhances detection robustness. The generator leverages LSTM’s temporal learning capabilities to synthesize realistic attack sequences
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [EXTRACTION ARTIFACT — SOFT HYPHENS] Elsevier PDF soft hyphens split words with spaces ('mi nority', 'distin guish', 'contex tually'). Answer semantics are intact; verify against PDF pp. 7–8.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** The paper supports synthetic minority-attack generation by the generator and LSTM temporal learning, whereas the draft expected answer overstates the exact discriminator role and adversarial training setup relative to the cited excerpts. **Narrow the question** to the generator's role in synthesizing rare attack sequences and how LSTM captures temporal dependencies.
    - **Suggested revised question wording:** *"In Siddique et al.'s (2025) GAN-LSTM IDS, how does the generator synthesize minority-class attack samples and how does integrating LSTM strengthen temporal modeling?"*

---

### `rl-017` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-017`
2. **Question:** What feature counts, total instances, training/testing sample splits, and collection durations are reported for SWaT and WADI in Siddique et al. (2025)?
3. **Category:** `dataset_identification`
4. **Difficulty:** `easy`
5. **Draft expected answer:** SWaT spans 11 days (7 normal, 4 attacks) with 52 features and 946,720 total instances (496,801 training; 449,919 testing). WADI spans 16 days (14 normal, 2 attacks) with 129 features and 627,952 total instances (455,151 training; 172,801 testing).
6. **Source paper title:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 5
8. **Relevant chunk ID(s):** `784d24c1-60bb-4445-8242-187d513760c7`, `c89627b1-02d8-414c-8e7f-9f17a451c931`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     The dataset was collected over 11 consecutive days, where the system operated under normal conditions for the first seven days. In the remaining four days, intentional cyberattacks were introduced
     ```
   - Excerpt 2:
     ```text
     The dataset spans 16 days, with 14 days of normal op erations followed by two days where cyberattacks were deliberately executed.
     ```
   - Excerpt 3:
     ```text
     Table 1 Summary of the datasets. Dataset Features Total Instances Training Set Testing Set SWaT 52 946,720 496,801 449,919 WADI 129 627,952 455,151 172,801
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [EXTRACTION ARTIFACT + VERIFY NUMBERS AGAINST PDF] Elsevier soft hyphens ('op erations') and linearized Table 1. Verify 52 features (note other papers report 51 SWaT features!) and sample counts (SWaT: 946,720 = 496,801 + 449,919; WADI: 627,952 = 455,151 + 172,801) on PDF p. 5.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Approval rationale:** Table 1 clearly reports SWaT and WADI feature counts (`52` and `129`), total instances (`946,720` and `627,952`), and training/testing splits (`496,801 / 449,919` and `455,151 / 172,801`), and the dataset descriptions explicitly state the `11`-day (`7` normal, `4` attack) and `16`-day (`14` normal, `2` attack) collection durations.

---

### `rl-018` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-018`
2. **Question:** How is Siddique et al.'s hybrid anomaly score (AD Loss) computed, and what key training parameters (sequence length, latent dimension, lambda, threshold tau) were used for SWaT and WADI?
3. **Category:** `methodology_identification`
4. **Difficulty:** `medium`
5. **Draft expected answer:** `AD Loss = lambda * Res(X) + (1 - lambda) * D(X)`, and BCE loss against 1 is compared to threshold `tau`. Both datasets used latent dimension 15, sequence length 30, batch size 500, 50 epochs, 3-layer generator LSTM (hidden 100), 1-layer discriminator LSTM (hidden 100), `lambda=0.1`, Adam `lr=1e-3`, with `tau=0.49` (SWaT) and `tau=0.65` (WADI).
6. **Source paper title:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 9
8. **Relevant chunk ID(s):** `e3fe5a68-f5b1-4a93-8666-2c2990c4b8da`, `80a8e7d4-1705-4041-84f8-f796a0dc8714`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     AD Loss = λ Res(X) + (1 − λ) D(X)
     ```
   - Excerpt 2:
     ```text
     Table 5 Experiment parameters for training and testing for both datasets. Parameters SWaT WADI Latent Dimension 15 15 Sequence of Length 30 30 Batch Size 500 500 Number of Epoch 50 50 Generator LSTM hidden dimension 100 100 Generator LSTM Layer 3 3 Discriminator LSTM hidden dimension 100 100 Discriminator LSTM Layer 1 1 Generator Round 3 3 discriminator Round 1 1 Hyperparameter, λ 0.1 0.1 Threshold, τ 0.49 0.65
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [VERIFY NUMBERS & TABLE ALIGNMENT AGAINST PDF] Linearized Table 5 puts SWaT & WADI columns side-by-side without separators; Eq. (13) and BCE rule in Eq. (14) omit curly-brace alignment. Verify lambda=0.1, tau=0.49 (SWaT) vs 0.65 (WADI), latent dim 15, seq len 30, batch 500, 50 epochs against Table 5 on PDF p. 9.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Approval rationale:** Eq. (13) supports $\text{AD Loss} = \lambda \text{Res}(X) + (1 - \lambda) D(X)$, Eq. (14) supports the BCE threshold decision, and Table 5 visually confirms the listed parameters including $\lambda = 0.1$, $\tau = 0.49$ for SWaT, and $\tau = 0.65$ for WADI.

---

### `rl-019` — Review Decision: APPROVE WITH SOURCE ANOMALY FLAG *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-019`
2. **Question:** What Accuracy, Precision, Recall, and F1-score did GAN-LSTM achieve on SWaT and WADI in Table 7 / Table 8 of Siddique et al. (2025)?
3. **Category:** `numerical_result`
4. **Difficulty:** `medium`
5. **Draft expected answer:** On SWaT, GAN-LSTM achieved Accuracy 0.87 (87%), Precision 0.93 (93%), Recall 0.99 (99%), and F1-Score 0.91 (91%). On WADI, it achieved Accuracy 0.91 (91%), Precision 0.97 (97%), Recall 0.75 (75%), and F1-Score 0.82 (82%).
6. **Source paper title:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 11, 14
8. **Relevant chunk ID(s):** `773eb532-cc04-47f7-948a-950c238f27c6`, `a75a08de-b99d-4295-8717-a178c9cb8a12`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Table 7 Performance metrics result for both SWaT and WADI dataset. Dataset Accuracy Precision Recall F1-Score SWaT 0.87 0.93 0.99 0.91 WADI 0.91 0.97 0.75 0.82
     ```
   - Excerpt 2:
     ```text
     Table 8 Comparison of This Research and the MAD-GAN. Dataset Paper Accuracy Precision Recall F1-Score SWaT MAD-GAN [14] – 0.98 0.63 0.77 This Paper 0.87 0.93 0.99 0.91 WADI MAD-GAN [14] – 0.41 0.33 0.37 This Paper 0.91 0.97 0.75 0.82
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [CRITICAL: INTERNAL PAPER NUMERICAL CONFLICT — CHECK ORIGINAL PDF] Verify Table 7 (p. 11) and Table 8 (p. 14): (1) Reported SWaT Pr=0.93, Rec=0.99 gives harmonic F1 = 0.959, yet Table 7/8 prints F1 = 0.91 (similarly WADI Pr=0.97, Rec=0.75 gives 0.846 vs printed 0.82); (2) Table 8 prints MAD-GAN Recall as 0.63 (SWaT) and 0.33 (WADI), whereas Section 5.1 bullet prose (p. 15) cites '95.3 %' and '69.2 %'. Recommend checking original PDF before approving.
12. **Review decision:** `APPROVE WITH SOURCE ANOMALY FLAG` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Approval & anomaly documentation:** Tables 7 and 8 explicitly report the draft's Accuracy, Precision, Recall, and F1 values (`SWaT`: Acc `0.87`, P `0.93`, R `0.99`, F1 `0.91`; `WADI`: Acc `0.91`, P `0.97`, R `0.75`, F1 `0.82`). However, the printed F1 scores do **not** match the harmonic means of the displayed Precision and Recall:
      - **SWaT:** $P = 0.93, R = 0.99 \implies F_1 \approx 0.959$, whereas the paper reports `0.91`.
      - **WADI:** $P = 0.97, R = 0.75 \implies F_1 \approx 0.846$, whereas the paper reports `0.82`.
    - **Preservation rule:** Preserve the reported Table 7/8 numbers verbatim as **source-reported values** and document the inconsistency clearly; do **not** calculate replacement values or silently correct the paper.

---

### `rl-020` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-020`
2. **Question:** What limitations and real-world deployment challenges (such as inference latency and PLC hardware limits) does Siddique et al. (2025) report?
3. **Category:** `limitations`
4. **Difficulty:** `medium`
5. **Draft expected answer:** Limitations include lower recall on complex WADI attacks (75%), a static threshold tau despite overlapping WADI anomaly scores, high adversarial training cost, hyperparameter sensitivity/mode collapse, overfitting risk, 50-200 ms potential inference latency exceeding sub-100 ms plant needs, and PLC/RTU limits (<2 GB RAM, no GPUs).
6. **Source paper title:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 15
8. **Relevant chunk ID(s):** `8bf1c54e-f915-4514-ad61-126425f8c69c`, `3fb8e28e-660b-4fc0-9db4-cf68fc73bddf`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Fixed Anomaly Detection Threshold may not be Optimal: The model uses a static anomaly detection threshold (τ), which works well in SWaT but is less effective in WADI.
     ```
   - Excerpt 2:
     ```text
     50–200 ms inference delays (depending on hardware) that may not meet sub-100 ms requirements for time-critical CPS like power grids or chemical plants.
     ```
   - Excerpt 3:
     ```text
     have limited memory (<2GB RAM) and lack GPU support, making direct deployment challenging.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OVERLY BROAD + VERIFY NUMBERS AGAINST PDF] Combines Section 5.2 limitations and Section 5.3 deployment constraints. Extraction had soft hyphens ('re quires', 'typi cally') in full chunk. Verify 50–200 ms latency and <2 GB RAM PLC figures on PDF p. 15.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale & evidence qualification rule:** Combines model-level limitations (Section 5.2) with real-world deployment challenges (Section 5.3). Keep the fixed-threshold ($\tau$) limitation and weaker WADI recall (`75%`) grounded in the paper, **split into separate questions**, and treat the `50–200 ms` inference delay and `<2 GB RAM` / no-GPU PLC/RTU hardware statements strictly as **source-reported deployment constraints** (not independently measured runtime results unless explicitly demonstrated in the paper).
    - **Suggested split revised question wordings:**
      - **Split Question A (`rl-020a` — model limitations):** *"What model limitations—including fixed anomaly threshold ($\tau$) behavior and reduced WADI recall—does Siddique et al. (2025) identify?"*
      - **Split Question B (`rl-020b` — deployment constraints):** *"What industrial hardware and latency constraints (specifically inference delay and PLC/RTU memory/GPU limits) does Siddique et al. (2025) report as real-world deployment challenges?"* *(Mark `50–200 ms` and `<2 GB RAM`/no-GPU explicitly as source-reported deployment constraints.)*

---

## Batch 3: `rl-021` to `rl-030` (Paper 5 Single-Document & All 5 Multi-Hop)

> [!NOTE]
> **Review Scope Notice:** Batch 3 human review decisions recorded below apply solely to this Markdown review working document (`BENCHMARK_REVIEW.md`). All original candidate questions, draft expected answers, chunk IDs, page numbers, and verbatim source excerpts are preserved unchanged, and `evaluation/datasets/candidates_unreviewed.json` remains unmodified (`UNREVIEWED`).

### Batch 3 Review Decision Summary

| Question ID | Decision | Category | Source Paper & Page(s) | Action Required |
|---|---|---|---|---|
| `rl-021` | **APPROVE** | `factual` | `frai-7-1508821.pdf` (pp. 4, 8) | Original PDF confirms LCM/LCV construction; note Pearson selected over Spearman as preferred method |
| `rl-022` | **REVISE** | `dataset_identification` | `frai-7-1508821.pdf` (pp. 6, 7) | Split dataset identification vs Exp 1–3 counts; preserve conflicting counts as source anomalies without reconciling |
| `rl-023` | **REVISE** | `methodology_identification` | `frai-7-1508821.pdf` (pp. 5, 8, 10) | Split into 2 questions: (A) alpha vs epsilon thresholding, (B) Pearson vs Spearman & `0.7` threshold |
| `rl-024` | **REVISE** | `numerical_result` | `frai-7-1508821.pdf` (p. 8, Table 1) | Visual Table 1 confirmed; ask for metrics at selected window sizes (don't imply one window maximizes all); preserve prose conflicts |
| `rl-025` | **APPROVE** | `limitations` | `frai-7-1508821.pdf` (pp. 11, 12) | Original paper confirms all 3 limitations + collective vs point-anomaly conclusion note |
| `rl-026` | **REVISE** | `multi_hop` | `s10207-026-01274-6.pdf` (pp. 12, 13) | PDF verified: remove unsupported scenario-by-scenario causal link; distinguish detector vs ensemble SHAP attributions |
| `rl-027` | **REVISE** | `multi_hop` | `2404.09871v4.pdf` (pp. 4, 5) | PDF verified: keep Attack 8 vs Attack 26 mechanisms distinct (`P-301` vs `P-101`); retain `33/51` vars & exact tags |
| `rl-028` | **REVISE WITH SOURCE ANOMALY FLAG** | `multi_hop` | `s44196-024-00644-z.pdf` (pp. 5, 14, 16) | PDF verified: flag Attack `6` exclusion-vs-2h-delay contradiction as source anomaly without inventing reconciliation |
| `rl-029` | **APPROVE WITH QUALIFICATION** | `multi_hop` | `1-s2.0-S2773186325000714-main.pdf` (pp. 5, 9, 14) | PDF verified: WADI complexity/overlap & `tau=0.65` vs `0.49` framed as authors' interpretation (not threshold-only causation) |
| `rl-030` | **REVISE** | `multi_hop` | `frai-7-1508821.pdf` (pp. 7, 9) | Distinguish initial LSTM-AE selection (`W=8`) from MGD evaluation (`128` vs `256`); preserve dataset-characteristic influence |

**Updated Batch 3 Summary (Resolved via Original PDFs):**
- **APPROVE:** `rl-021`, `rl-025` (`2`)
- **APPROVE WITH QUALIFICATION:** `rl-029` (`1`)
- **REVISE:** `rl-022`, `rl-023`, `rl-024`, `rl-026`, `rl-027`, `rl-030` (`6`)
- **REVISE WITH SOURCE ANOMALY FLAG:** `rl-028` (`1`)
- **HOLD:** `none` (`0`)
- *(Dataset status unchanged: all Batch 3 candidates in `candidates_unreviewed.json` remain `UNREVIEWED`.)*

---

### `rl-021` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-021`
2. **Question:** How are the Latent Correlation Matrix (LCM) and Latent Correlation Vector (LCV) constructed from sliding windows in Birihanu & Lendák (2025)?
3. **Category:** `factual`
4. **Difficulty:** `easy`
5. **Draft expected answer:** Each window segmented via LSTM-AE produces an N x N pairwise Pearson/Spearman correlation matrix (LCM) across parameters; taking its strict upper triangle (excluding diagonal and redundant lower triangle) and flattening it yields the Latent Correlation Vector (LCV) for that window.
6. **Source paper title:** Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 4, 8
8. **Relevant chunk ID(s):** `6d7ff0e6-21a0-4a49-b7ac-29b5a1a0e3ce`, `544a1ff1-ce39-4814-9a35-edbc3f756bc9`, `4d067aca-80fd-4140-9e5c-7cf48f39899a`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     First, the output of LSTM-AE is created as different windows and is then input to LCM in the form of a matrix. We utilized the notation of LCM with N parameters, represented as LCM = r_i_j_N_N. Here, the element r_i_j signifies the latent correlation between the i-th and j-th parameters.
     ```
   - Excerpt 2:
     ```text
     Once the LCM is calculated, it is squeezed into LCVs, denoted as ri = {r_1_2, r_1_3, ..., r_N −1_N}.
     ```
   - Excerpt 3:
     ```text
     We achieved this by utilizing the upper triangle of the correlation matrix (excluding redundant diagonal and lower portions) and flattening it into a vector called Latent Correlation Vectors (LCVs).
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [EXTRACTION ARTIFACT IN NOTATION] Matrix subscripts linearized as 'r_i_j_N_N' and LCV vector as 'ri = {r_1_2, r_1_3, ..., r_N −1_N}'. Check exact mathematical notation on PDF pp. 4 & 8.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Verification findings (`frai-7-1508821.pdf`):** Original PDF supports the LCM/LCV construction: pairwise correlations between parameters form the LCM for each window, and its strict upper triangle (excluding the diagonal and redundant lower portion) is flattened into LCVs. Note that while the paper discusses both Pearson and Spearman correlations, it later identifies Pearson correlation as its preferred method.

---

### `rl-022` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-022`
2. **Question:** What three ICS datasets are evaluated by Birihanu & Lendák (2025), and what dataset sizes/feature counts are used in Experiments 1–3?
3. **Category:** `dataset_identification`
4. **Difficulty:** `easy`
5. **Draft expected answer:** They evaluate SWaT (946,719 combined; 495,000 samples, 53 features in Exp 1), HIL-HAI (995,404 combined; 309,601 samples, 54 features in Exp 2), and IoT-Modbus (287,156 combined; 222,856 samples, 6 features in Exp 3).
6. **Source paper title:** Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 6, 7
8. **Relevant chunk ID(s):** `ef2b87c3-a2ec-4c32-beb9-0303023d35ab`, `b7724eb5-0a8e-473c-abac-1534ea5ee5ad`, `0dfef372-6d73-4bea-b051-b7bbf280fb11`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     The proposed model combined the normal and attack records for each dataset, resulting in 946,719 records for the SWaT dataset, 995,404 records for the HAI dataset, and 287,156 records for the IoT Modbus dataset.
     ```
   - Excerpt 2:
     ```text
     Experiment 1 The SWaT dataset presented a significant challenge due to its large size. This dataset contained a massive volume of data points (495,000 samples) with a high number of features (53).
     ```
   - Excerpt 3:
     ```text
     Experiment 2 The HIL-HAI dataset
     ```
   - Excerpt 4:
     ```text
     This dataset contained a total of 309,601 samples, each with a significant number
     ```
   - Excerpt 5:
     ```text
     of features (54).
     ```
   - Excerpt 6:
     ```text
     Experiment 3 The experiment utilized the IOT-Modbus dataset, containing 222,856 samples with 6 features each.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [AMBIGUOUS DATASET COUNTS + VERIFY NUMBERS AGAINST PDF] Paper states '946,719' / '995,404' / '287,156' combined records on p. 6, whereas Experiments 1–3 on p. 7 state '495,000' (53 features), '309,601' (54 features), and '222,856' (6 features) after preprocessing/experiment sub-selection (and HIL-HAI intro on p. 6 says 51 & 63 features). Note also slightly overly broad scope (all 3 datasets). Verify feature/sample counts on PDF pp. 6–8.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale & source-anomaly preservation:** The paper contains inconsistent dataset counts and feature descriptions across pages 6–7:
      - **SWaT:** p. 6 reports `496,800` records and `53` features, with combined normal and attack records reported as `946,719`; p. 7 Experiment 1 reports `495,000` samples and `53` features.
      - **HIL-HAI:** p. 6 describes `51` and `63` features (alongside `995,404` combined HAI records), while p. 7 Experiment 2 reports `309,601` samples and `54` features.
      - **IoT-Modbus:** p. 7 Experiment 3 reports `6` features and `222,856` samples, while p. 6 reports `287,156` combined records.
    - **Action:** **Split dataset identification from experiment-specific sample counts.** Preserve these discrepancies explicitly as **source anomalies**—do **not** reconcile or invent counts.
    - **Suggested split revised question wordings:**
      - **Split Question A (`rl-022a` — dataset identification):** *"Which three ICS/IoT datasets does Birihanu & Lendák (2025) evaluate, and what combined record totals and baseline feature counts are reported in the dataset overview on page 6?"* *(Note source anomalies directly: e.g., SWaT `496,800` / `946,719` combined, HIL-HAI `51` & `63` vs `995,404` combined, IoT-Modbus `287,156` combined.)*
      - **Split Question B (`rl-022b` — experiment counts):** *"In Birihanu & Lendák (2025) Experiments 1–3 (page 7), what experiment-specific sample counts and feature counts are reported for SWaT, HIL-HAI, and IoT-Modbus?"* *(Report `495,000 / 53`, `309,601 / 54`, and `222,856 / 6` as stated on p. 7 while flagging the p. 6 mismatches without reconciling counts.)*

---

### `rl-023` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-023`
2. **Question:** How do the alpha and epsilon thresholds differ in Birihanu & Lendák's MGD anomaly detection module, and why was Pearson correlation chosen over Spearman?
3. **Category:** `methodology_identification`
4. **Difficulty:** `medium`
5. **Draft expected answer:** The alpha threshold checks whether all window LCV correlation values stay within MGD confidence bounds, whereas epsilon compares the MGD log-PDF against a threshold; alpha outperformed epsilon by directly reflecting confidence intervals. Pearson correlation (threshold 0.7) outperformed Spearman because it captures linear operational relationships better.
6. **Source paper title:** Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 5, 8, 10
8. **Relevant chunk ID(s):** `02c3a619-3f7e-407a-bde7-b79664344583`, `ccb19608-f736-40f4-8c3a-840dcfc45768`, `ca8fd9a2-c735-4b9b-852c-8996d83b9311`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Using Alpha Threshold: Each window LCV is processed as follows: (1) If all LCV correlation values are within the confidence bounds, the window is classified as normal (label 0). (2) Otherwise, the window is flagged as anomalous (label 1). • Using Epsilon Threshold: it utilizes a pre-built MGD model to calculate the log probability density function of the extracted window data.
     ```
   - Excerpt 2:
     ```text
     Our experiments demonstrated that alpha is more effective. This is because, for confidence intervals in
     ```
   - Excerpt 3:
     ```text
     The results show that Pearson correlation is more effective in anomaly detection for the proposed method, as it captures linear relationships and underlying patterns better, while Spearman correlation, which deals with monotonic relationships, is less effective.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OK — Clean Methodology] Verify Pearson > 0.7 threshold statement (PDF p. 10) and alpha vs epsilon comparison (PDF pp. 5 & 8). Note section_name metadata is None across this PDF.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** Combines two separate methodological components (MGD anomaly thresholding vs. correlation-metric selection). **Split into two questions** to avoid conflating the two methodologies:
      - **(A) Alpha vs. epsilon thresholding:** Alpha classifies a window as normal if all LCV correlation values fall within confidence bounds (otherwise anomalous); epsilon evaluates the MGD probability-density function against an $\epsilon$ threshold. Authors report alpha as more effective and interpretable.
      - **(B) Pearson vs. Spearman selection:** Pearson is preferred because it captures linear relationships better whereas Spearman captures monotonic relationships; a threshold of `0.7` was applied to select strongly positive correlations.
    - **Suggested split revised question wordings:**
      - **Split Question A (`rl-023a` — thresholding):** *"In Birihanu & Lendák's (2025) MGD anomaly detection module, how do the alpha and epsilon thresholding methods classify windows, and which did the authors find more effective and interpretable?"*
      - **Split Question B (`rl-023b` — correlation metric):** *"Why did Birihanu & Lendák (2025) prefer Pearson correlation over Spearman correlation for LCV extraction, and what correlation threshold was applied to select strongly positive correlations?"*

---

### `rl-024` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-024`
2. **Question:** In Birihanu & Lendák (2025) Table 1, what optimal window size and Precision/Recall/F1/AUC metrics were achieved on SWaT, HIL-HAI, and IoT-Modbus?
3. **Category:** `numerical_result`
4. **Difficulty:** `medium`
5. **Draft expected answer:** In Table 1, best performance was at window 128 on SWaT 2015 (Precision 0.96, Recall 0.78, F1 0.84, AUC 0.78), window 256 on HIL-HAI 20.7 (Precision 0.96, Recall 0.77, F1 0.87, AUC 0.58; highest AUC 0.76 at window 512), and window 256 on IoT_Modbus (Precision 0.52, Recall 0.58, F1 0.53, AUC 0.57).
6. **Source paper title:** Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 8
8. **Relevant chunk ID(s):** `a30a3534-d6b4-42ee-981c-90e94f3277b0`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     SWat 2015 8 0.54 0.50 0.11 0.50 16 0.51 0.50 0.12 0.50 32 0.64 0.68 0.65 0.69 64 0.93 0.78 0.83 0.77 128 0.96 0.78 0.84 0.78 256 0.96 0.77 0.83 0.76 512 0.94 0.75 0.81 0.75 HIL-HAI 20.7 8 0.53 0.57 0.53 0.56 16 0.53 0.59 0.54 0.60 32 0.54 0.57 0.55 0.58 64 0.57 0.60 0.58 0.60 128 0.61 0.64 0.62 0.63 256 0.96 0.77 0.87 0.58 512 0.79 0.72 0.75 0.76 IoT_Modbus
     ```
   - Excerpt 2:
     ```text
     256 0.52 0.58 0.53 0.57
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [VERIFY NUMBERS AGAINST PDF — PROSE VS TABLE 1 DISCREPANCY] Linearized Table 1 merges 3 sub-tables; source row 'IoT_Modbus 8 49 49 0.04 0.48' omits leading '0.' decimals. Also verify HIL-HAI: Table 1 W=256 shows Pr=0.96, Rec=0.77, F1=0.87, AUC=0.58, while Exp 2 prose on p. 7 states 'exceeding 58.0% recall' and 'F1-score ... over 0.53%' (and Abstract states '0.96% precision and 0.84% F1-score'). Check original PDF carefully.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Visual Table 1 verification (`frai-7-1508821.pdf`, page 8) & revision rationale:**
      - **SWaT, window `128`:** Precision `0.96`, Recall `0.78`, F1 `0.84`, AUC `0.78`.
      - **HIL-HAI, window `256`:** Precision `0.96`, Recall `0.77`, F1 `0.87`, AUC `0.58` *(note: highest displayed AUC is `0.76` at window `512`)*.
      - **IoT-Modbus, window `256`:** Precision `0.52`, Recall `0.58`, F1 `0.53`, AUC `0.57`.
    - **Action:** Revise the question to ask for the reported metrics at the selected window sizes (**do not imply a single window maximizes every metric**, especially on HIL-HAI where `W=256` has P/R/F1 peak while `W=512` has highest displayed AUC `0.76`). Preserve any discrepancy between Table 1 and prose (p. 7 / Abstract) explicitly as a **source anomaly**.
    - **Suggested revised question wording:** *"In Birihanu & Lendák (2025) Table 1 (page 8), what Precision, Recall, F1, and AUC metrics are reported at window 128 for SWaT and window 256 for HIL-HAI and IoT-Modbus (alongside the highest displayed AUC window for HIL-HAI)?"*

---

### `rl-025` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-025`
2. **Question:** What limitations regarding MGD Gaussian assumptions, offline batch processing, and testbed domain validation does Birihanu & Lendák (2025) report?
3. **Category:** `limitations`
4. **Difficulty:** `medium`
5. **Draft expected answer:** The method achieves lower recall/F1 than OC-SVM and IF due to its MGD Gaussian assumption, operates only offline on batch data (missing point anomalies without multi-variable correlation shifts), and lacked validation from testbed domain engineers.
6. **Source paper title:** Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 11, 12
8. **Relevant chunk ID(s):** `65644947-8a94-4237-a8ca-46c7b5492afb`, `7c5dc97a-4c37-4d67-971c-6bb4dd851cb3`, `751551f7-180c-4421-aa39-c60c4b97f793`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     In addition, our proposed method, based on the Multivariate Gaussian Distribution, shows lower recall and F1 scores than One-Class SVM (OC-SVM) and Isolation Forest (IF) due to its reliance on Gaussian assumptions.
     ```
   - Excerpt 2:
     ```text
     However, in this study, we were unable to further validate the suggestions for the proposed model from the end users and domain engineers directly involved in testbed development.
     ```
   - Excerpt 3:
     ```text
     This analysis, designed for offline applications, operates on batch data to identify features responsible for anomalies in the ICS testbed.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [OK — Clean Limitations] Well-grounded across Sections 5–6 (pp. 11–12). Confirm MGD vs OC-SVM/IF comparison in Table 2 and offline batch scope on PDF pp. 11–12.
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Verification findings (`frai-7-1508821.pdf`, pp. 11–12):** The original paper supports all three limitations:
      1. MGD's Gaussian assumptions are associated with lower recall and F1 than OC-SVM and Isolation Forest.
      2. The analysis is designed for offline applications and operates on batch data.
      3. The authors could not validate model suggestions directly with testbed end users and domain engineers.
      - **Additional documented conclusion point:** The method targets **collective anomalies**; point anomalies may not produce significant correlation variation across multiple variables.

---

### `rl-026` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-026`
2. **Question:** In Erkek & Irmak (2026), how do the five fault-injection scenarios in Table 2 connect to the SHAP attributions computed for the weighted voting ensemble on anomalous data?
3. **Category:** `multi_hop`
4. **Difficulty:** `hard`
5. **Draft expected answer:** Table 2 injects faults directly into Nozzle-1 position (S1, S4), Efficiency (S2), Nozzle-2 position (S3), and Inlet pressure (S5). While individual detectors like Elliptic Envelope and LOF place heavy SHAP weight directly on Nozzle-1 (40.74% for EE; 22.02% for LOF) and Nozzle-2, downstream physical coupling shifts the weighted voting ensemble's top SHAP attributions to mechanical power (42.46%) and reservoir height (26.42%), with inlet pressure at 4.91%.
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`)
7. **Source page number(s):** 12, 13
8. **Relevant chunk ID(s):** `7469f9fe-bf24-40eb-acc0-c31469727091`, `1616b576-3cf0-4794-a3a2-71e0a16924e5`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Table 2 Injected anomaly scenarios used in the external test period Scenario Time window Manipulated variable Injected value S1 2025-05-27 19:55–20:12 Nozzle-1 position 10 S2 2025-05-27 20:30–20:33 Efficiency 15 S3 2025-05-27 20:33–20:48 Nozzle-2 position 15 S4 2025-05-27 21:02–21:38 Nozzle-1 position 15 S5 2025-05-27 21:39–23:04 Inlet pressure 20
     ```
   - Excerpt 2:
     ```text
     In the EE model, the most prominent parameters with anomalies have been nozzle 1 (2,010,041; 40.74%), nozzle 2 (1,172,509; 23.77%), and water flow rate (854,831; 17.33%).
     ```
   - Excerpt 3:
     ```text
     In the ensemble structure, the most prominent parameters in anomalies have been mechanical power (6.35%; 42.46%) and reservoir height (3.95%; 26.42%)
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [MULTI-HOP + VERIFY NUMBERS AGAINST PDF] Bridges Table 2 fault injections (p. 12) with Section 4.3 ensemble vs EE/LOF SHAP attributions (p. 13). Verify injected values (10, 15, 20) and SHAP shares (mechanical power 42.46%, reservoir height 26.42%, inlet pressure 4.91%) against PDF pp. 12–13.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Original-PDF verification & revision rationale (`s10207-026-01274-6.pdf`):** Both Table 2's five injected fault scenarios (`S1`–`S5`) and the reported SHAP attribution values are supported in the PDF. However, the paper does **not** establish a direct scenario-by-scenario causal mapping between each injected fault and the aggregate ensemble SHAP attributions (`"downstream physical coupling shifts..."` in the draft answer is unsupported causal extrapolation).
    - **Action:** Remove unsupported scenario-to-SHAP causal interpretation and clearly distinguish **individual detector SHAP attributions** (e.g., EE highlighting nozzle 1 `40.74%`, nozzle 2 `23.77%`, water flow rate `17.33%`; LOF highlighting nozzle 1 `22.02%`) from **aggregate weighted-ensemble SHAP attributions** (mechanical power `42.46%`, reservoir height `26.42%`, inlet pressure `4.91%`).
    - **Suggested revised question wording:** *"In Erkek & Irmak (2026), what five anomaly injection scenarios are defined in Table 2, and how do the top SHAP feature attributions of individual detectors (such as Elliptic Envelope and LOF) compare with those of the aggregate weighted voting ensemble in Section 4.3?"*

---

### `rl-027` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-027`
2. **Question:** In Meli (2024), how do the normal causal stages discovered by PCMCI on SWaT explain why attacking DPIT-301 (Attack 8) and P-101/LIT-301 (Attack 26) triggers broken causal links on FIT-401?
3. **Category:** `multi_hop`
4. **Difficulty:** `hard`
5. **Draft expected answer:** PCMCI discovers sequential causal links from stage X-1 to stage X across SWaT's 6 stages (33/51 variables). In Attack 8, manipulating DPIT-301 alters tank 4, breaking the causal link between FIT-401 (stage 4) and stage 5 reverse-osmosis pressure sensors. In Attack 26, manipulating LIT-301 and P-101 breaks dependencies between stage 3 pump P-301 and downstream reverse-osmosis stages 4-5 (including FIT-401 and PIT-503).
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`)
7. **Source page number(s):** 4, 5
8. **Relevant chunk ID(s):** `266f77eb-7c00-4a27-a068-309d6ed35e0c`, `ed08dd0d-9ef1-4e5b-939e-8ec8c9d5a0e8`, `df08b211-328c-4123-af35-c921bf8b96fd`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     We notice that variables of a generic stage X are connected and caused by variables at stage X −1, which represents the sequence between stages depicted in Figure 1c.
     ```
   - Excerpt 2:
     ```text
     in case of anomaly 8, we identify an anomaly on FIT-401 (flow sensor for tank 4). Indeed, as described in Table I, the anomaly on DPIT-301 sensor alters the behavior of tank 4. In particular, the causal
     ```
   - Excerpt 3:
     ```text
     connection between FIT-401 and the pressure sensors at stage 5 is broken. In fact, stages 4 and 5 are tightly connected, both concerning the reverse osmosis phase to remove impurities from water. In case of anomaly 26, affecting both stages 1 and 3, our algorithm captures an alteration in the dependency between stage 4 (flow sensor FIT-401 for tank 4) and actuator P-301 at stage 3, which pumps water to the reverse osmosis unit and is affected by the tank level sensor LIT-301
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [MULTI-HOP + CHECK AGAINST PDF] Connects SWaT stage causal graph (p. 4, 33/51 variables) with broken-link root-cause explanations for Attack 8 & Attack 26 (p. 5). Verify sensor/actuator tags (`DPIT-301`, `FIT-401`, `P-301`, `LIT-301`, `PIT-503`) against PDF pp. 4–5.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Original-PDF verification & revision rationale (`2404.09871v4.pdf`):** Visually verified on PDF pp. 4–5:
      - PCMCI identifies `33` of `51` SWaT variables in the normal causal model across SWaT's 6 sequential stages.
      - **Attack 8 (distinct explanation):** An anomaly on `DPIT-301` alters tank 4 behavior, breaking the causal connection between `FIT-401` (tank 4, stage 4) and stage-5 reverse-osmosis pressure sensors.
      - **Attack 26 (distinct explanation):** Affecting stages 1 and 3, the paper describes an altered dependency between `FIT-401` (stage 4) and `P-301` (stage 3, affected by `LIT-301`), and **separately** describes an altered relation involving `P-101` and reverse-osmosis stages 4–5.
    - **Action:** Keep the Attack 8 explanation and the two separate Attack 26 dependency descriptions (`FIT-401`–`P-301` vs. `P-101`–stages 4–5) distinct in both question and expected answer, preserving the exact sensor/actuator tags.
    - **Suggested revised question wording:** *"In Meli's (2024) 33-variable SWaT PCMCI causal model, what distinct broken or altered dependencies are reported on `FIT-401` and reverse-osmosis stages 4–5 for Attack 8 (`DPIT-301`) versus Attack 26 (`P-101`, `LIT-301`, and `P-301`)?"*

---

### `rl-028` — Review Decision: REVISE WITH SOURCE ANOMALY FLAG *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-028`
2. **Question:** In Pinto et al. (2024), why were only 26 of the 41 SWaT attacks treated as detectable targets, and how did attack scenario 6 illustrate delayed cascading physical impact?
3. **Category:** `multi_hop`
4. **Difficulty:** `hard`
5. **Draft expected answer:** Of the 41 SWaT attacks, 15 were non-physical/unobservable or failed: 5 had no physical impact (5, 9, 12, 15, 18), 1 lacked dataset valve info (4), 2 had no/minimal impact (24, 34), 3 were unsuccessful (13, 14, 29), and 4 targeted unused chemical sensors with malfunctions preventing propagation (6, 19, 20, 38), leaving 26 attacks. Attack 6 demonstrated delayed effects—its real physical impact surfaced two hours after the attack window, cascading into subsequent scenarios and distorting timestamp-based labels.
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`)
7. **Source page number(s):** 5, 14, 16
8. **Relevant chunk ID(s):** `9669c420-c210-46e0-94ac-90d88d5b69e2`, `dc329de6-2801-4e35-ac2f-faf82a1f3400`, `0b841468-7073-477f-bf13-3c25541275fc`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     However, five attacks (attacks number 5, 9, 12, 15, and 18) had no physical impact. Attack number 4, targeting a motorized valve named MV-504, could not be analyzed as information about this valve was not included in the official dataset. Moreover, specific attacks, such as attacks numbered 24 and 34, had either no or minimal impact on system performance. Additionally, attacks numbered 13, 14, and 29 were unsuccessful. Finally, cyberattacks 6, 19, 20, and 38 targeted unused chemical sensors. Although these attacks were expected to impact other sensors, various malfunctions prevented this from occurring, thereby hindering the detection of these cyberattacks. Thus, there are a total of 26 attacks to be detected.
     ```
   - Excerpt 2:
     ```text
     scenarios such as number 6, which, according to SWAT developers, had an impact that became apparent two hours post-attack—a period during which additional attacks were launched.
     ```
   - Excerpt 3:
     ```text
     For instance, in attack scenario number 6, the real impact on physical systems was two hours after the official start time, causing an additional cascading effect over other attack scenarios that were launched at that time.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [MULTI-HOP + VERIFY AGAINST PDF] Synthesizes attack-filtering breakdown (41 -> 26 on p. 5) with delayed Scenario 6 cascading impact (pp. 14 & 16). Note checkable count math: 5 + 1 + 2 + 3 + 4 = 15 excluded from 41 -> 26 targets. Verify Scenario 6 2-hour delay wording on PDF pp. 14 & 16.
12. **Review decision:** `REVISE WITH SOURCE ANOMALY FLAG` *(review document only; original candidate wording above preserved untouched)*.
    - **Original-PDF verification & source-anomaly flag (`s44196-024-00644-z.pdf`, pp. 5, 14, 16):** The paper lists `15` attacks as excluded from the `41` original SWaT attacks (`5 + 1 + 2 + 3 + 4 = 15`), leaving `26` detectable targets. However, **Attack `6` is explicitly included in the excluded group of attacks targeting unused chemical sensors with malfunctions** (`6, 19, 20, 38` on p. 5), while **later passages (pp. 14 & 16) describe Attack `6`'s real physical impact appearing two hours after the official start time** and cascading into subsequent attacks.
    - **Preservation & revision rule:** Preserve and explicitly flag this Attack `6` source inconsistency in both the revised question framing and expected answer; **do not reconcile it by inventing an explanation**.
    - **Suggested revised question wording:** *"According to Pinto et al. (2024), which 15 of the 41 SWaT attacks are described as excluded on page 5 to leave 26 targets, and what contradictory late-impact behavior is later reported for Attack scenario 6 on pages 14 and 16?"* *(Flag the Attack 6 source inconsistency directly without reconciling it.)*

---

### `rl-029` — Review Decision: APPROVE WITH QUALIFICATION *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-029`
2. **Question:** In Siddique et al. (2025), how do WADI's dataset complexity, threshold configuration (tau), and anomaly score distributions explain why WADI achieves higher precision (97%) but much lower recall (75%) than SWaT (93% precision, 99% recall)?
3. **Category:** `multi_hop`
4. **Difficulty:** `hard`
5. **Draft expected answer:** SWaT features abrupt, localized attacks producing cleanly separated anomaly scores, allowing static tau=0.49 to reach 99% recall and 93% precision. WADI contains 129 interconnected features and gradual, stealthy attacks that blend with normal fluctuations, causing significant score overlap below the higher static threshold tau=0.65; this suppresses false positives (97% precision) while missing 25% of attacks (75% recall).
6. **Source paper title:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 5, 9, 14
8. **Relevant chunk ID(s):** `8ed87a6c-1aa1-474a-b934-c5951ce91f91`, `80a8e7d4-1705-4041-84f8-f796a0dc8714`, `b3ea86a6-8b55-422a-9878-7604b75f2b83`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     SWaT primarily features abrupt and localized attacks, such as a sudden valve closure or pump stoppage, which result in immediate and observable deviations from expected behaviour.
     ```
   - Excerpt 2:
     ```text
     Threshold, τ 0.49 0.65
     ```
   - Excerpt 3:
     ```text
     Unlike the SWaT dataset, where a clear separation exists, the WADI dataset shows a significant overlap between normal and attack samples.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [MULTI-HOP + VERIFY AGAINST PDF] Integrates WADI complexity (p. 5), threshold Table 5 (p. 9), and anomaly distribution Fig. 9 explanation (p. 14). Note Table 7/8 WADI F1 math anomaly noted under rl-019 also applies to underlying metrics context.
12. **Review decision:** `APPROVE WITH QUALIFICATION` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Original-PDF verification & qualification (`1-s2.0-S2773186325000714-main.pdf`, pp. 5, 9, 14):** The paper supports WADI's more complex and gradual attacks (`129` features), greater overlap between normal and anomalous scores (Fig. 9), threshold $\tau = 0.65$ versus SWaT $\tau = 0.49$ (Table 5), and WADI's lower recall (`75%` vs. `99%`).
    - **Qualification rule:** Phrase this explanation strictly as the **authors' interpretation**—do **not** claim that the static threshold $\tau$ alone caused the precision/recall difference. Also preserve the `rl-019` note on Table 7/8 WADI `F1` discrepancy as underlying context.

---

### `rl-030` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-030`
2. **Question:** In Birihanu & Lendák (2025), how does the LSTM-AE sliding-window segmentation step interact with dataset size/complexity and MGD thresholding to produce different optimal windows across SWaT, HIL-HAI, and IoT-Modbus?
3. **Category:** `multi_hop`
4. **Difficulty:** `hard`
5. **Draft expected answer:** LSTM-AE initially evaluates reconstruction error across candidate windows W={8..512} (finding W=8 lowest in reconstruction error), then sliding windows produce LCVs evaluated with MGD's alpha confidence-bound threshold. Because dataset sample counts and feature dimensionality govern how much temporal context avoids splitting activities or diluting local correlations, SWaT peaked at window 128 (F1 0.84, AUC 0.78) whereas HIL-HAI and IoT-Modbus peaked at window 256.
6. **Source paper title:** Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 7, 9
8. **Relevant chunk ID(s):** `f38431cb-73f2-4a99-b502-5d0a5fdc1dab`, `b7724eb5-0a8e-473c-abac-1534ea5ee5ad`, `20b96ec4-2c42-4552-b632-6fc9afbfd0d9`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     We utilized an LSTM-AE to identify the optimal window size, experimenting with various sizes and selecting 8 as the best choice based on the lowest reconstruction error
     ```
   - Excerpt 2:
     ```text
     these optimal results were achieved with a window size of 128 data points, deviating from the consistent 256 window size observed in other datasets. This highlights the potential influence of dataset size on optimal window selection
     ```
   - Excerpt 3:
     ```text
     MGDs, alpha directly reflects the confidence level, providing a clear understanding of data uncertainty. While epsilon might be suitable in specific cases, alpha offers a more robust and interpretable framework.
     ```
   - Excerpt 4:
     ```text
     While a window size of 128 performed best in the first experiment, a window size of 256 yielded the best results in the second and third experiments. These findings imply that the characteristics of a dataset, such as the number of samples and the dimensionality of its features, significantly impact the optimal window size required to achieve a maximized AUC score.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [MULTI-HOP + VERIFY AGAINST PDF] Connects LSTM-AE window selection (p. 7, W=8 lowest error), MGD alpha thresholding (p. 9), and optimal SWaT (128) vs HIL-HAI/IoT-Modbus (256) results (p. 9). Verify AUC range typo in paper ('ranges from 0 to 14' = footnote 4 glued to '1') on PDF p. 9.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Revision rationale:** The paper distinguishes two separate stages:
      1. **Initial LSTM-AE stage:** Window size `8` was selected based on lowest reconstruction error.
      2. **Subsequent MGD stage:** Optimal anomaly detection performance occurred at window `128` for SWaT and window `256` for HIL-HAI and IoT-Modbus.
      - The authors also state that dataset characteristics—including sample count and feature dimensionality—influence optimal window selection.
    - **Action:** Revise the question and expected answer to distinguish initial LSTM-AE window selection (`W=8`) from subsequent MGD window evaluation (`128` vs. `256`), preserving the dataset-characteristic explanation.
    - **Suggested revised question wording:** *"In Birihanu & Lendák (2025), how did initial LSTM-AE window-size selection (window 8) differ from subsequent MGD window-size evaluation across SWaT (128), HIL-HAI (256), and IoT-Modbus (256), and what dataset characteristics explain these differences?"*

---

## Batch 4: `rl-031` to `rl-040` (Cross-Paper Comparisons & Unanswerable Abstention)

> [!NOTE]
> **Review Scope Notice:** Batch 4 human review decisions recorded below reflect original-PDF verification across all five newly supplied source papers and apply solely to this Markdown review working document (`BENCHMARK_REVIEW.md`). All original candidate questions, draft expected answers, chunk IDs, page numbers, and verbatim source excerpts are preserved unchanged, and `evaluation/datasets/candidates_unreviewed.json` remains unmodified (`UNREVIEWED`).

### Batch 4 Review Decision Summary

| Question ID | Decision | Category | Source Paper(s) & Page(s) | Action Required |
|---|---|---|---|---|
| `rl-031` | **APPROVE WITH QUALIFICATION** | `cross_paper_comparison` | `s10207-026-01274-6.pdf`, `frai-7-1508821.pdf` (pp. 3, 4, 12, 13) | Compare SHAP integration architectures only (not accuracy); flag infrastructure & detector differences |
| `rl-032` | **REVISE** | `cross_paper_comparison` | `2404.09871v4.pdf`, `s44196-024-00644-z.pdf`, `1-s2.0-S2773186325000714-main.pdf` (pp. 4, 11, 13) | Make differing SWaT protocols explicit; state results are incomparable; preserve Siddique `F1=0.91` verbatim & flag mismatch |
| `rl-033` | **REVISE WITH SOURCE ANOMALY FLAG** | `cross_paper_comparison` | `s44196-024-00644-z.pdf`, `1-s2.0-S2773186325000714-main.pdf` (pp. 5, 6, 7) | Preserve Pinto's `115` vs `106` (`51+40+15`) source anomaly; clarify Siddique Chi-Square top-`44`, PCA & scalers without inventing PCA count |
| `rl-034` | **APPROVE** | `cross_paper_comparison` | `2404.09871v4.pdf`, `frai-7-1508821.pdf` (pp. 1, 2, 4) | Approved: clean architectural contrast between lagged PCMCI causal links and window-level LCM/LCV + MGD |
| `rl-035` | **APPROVE WITH QUALIFICATION** | `cross_paper_comparison` | All 5 papers (pp. 3, 4, 5, 6, 11) | Approved with qualification: clarify Pinto's WADI screening citation does not mean experimental evaluation |
| `rl-036` | **APPROVE AS UNANSWERABLE** | `unanswerable` | None — Unanswerable | Abstention confirmed: TEP benchmark is not evaluated in any paper |
| `rl-037` | **APPROVE AS UNANSWERABLE** | `unanswerable` | None — Unanswerable | Abstention confirmed: GNNs & TimesNet cited only as future directions |
| `rl-038` | **APPROVE AS UNANSWERABLE** | `unanswerable` | None — Unanswerable | Abstention confirmed: MQTT-IoT-IDS only screened (not evaluated); no TLS latency reported |
| `rl-039` | **APPROVE AS UNANSWERABLE** | `unanswerable` | None — Unanswerable | Abstention confirmed: Federated learning mentioned conceptually/related work only; no WADI FL experiment |
| `rl-040` | **APPROVE AS UNANSWERABLE** | `unanswerable` | None — Unanswerable | Abstention confirmed: no cloud GPU USD costs or wattage reported |

**Final Batch 4 Summary:**
- **APPROVE:** `rl-034` (`1`)
- **APPROVE WITH QUALIFICATION:** `rl-031`, `rl-035` (`2`)
- **APPROVE AS UNANSWERABLE:** `rl-036`, `rl-037`, `rl-038`, `rl-039`, `rl-040` (`5`)
- **REVISE:** `rl-032` (`1`)
- **REVISE WITH SOURCE ANOMALY FLAG:** `rl-033` (`1`)
- **HOLD:** `none` (`0`)
- *(Dataset status unchanged: all Batch 4 candidates in `candidates_unreviewed.json` remain `UNREVIEWED`.)*

---

### `rl-031` — Review Decision: APPROVE WITH QUALIFICATION *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-031`
2. **Question:** Compare how Erkek & Irmak (2026) and Birihanu & Lendák (2025) integrate SHAP for explainable CPS/ICS anomaly detection.
3. **Category:** `cross_paper_comparison`
4. **Difficulty:** `hard`
5. **Draft expected answer:** Erkek & Irmak (2026) couple SHAP directly into a digital-twin weighted voting ensemble (comparing anomalous vs normal feature attribution percentages across IF, EE, OCSVM, LOF, and ensemble, where mechanical power 42.46% and reservoir height 26.42% dominate anomalies). Birihanu & Lendák (2025) apply model-agnostic SHAP post-development on tabular correlation/MGD inputs across SWaT, HIL-HAI, and IoT-Modbus to rank top-5 root-cause features.
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`); Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 3, 4, 12, 13
8. **Relevant chunk ID(s):** `8c6bc5f2-47e4-4513-adf5-8fccbf0fffe8`, `1616b576-3cf0-4794-a3a2-71e0a16924e5`, `34b101d5-99ce-42d3-aca3-1f789479eee9`, `7c5dc97a-4c37-4d67-971c-6bb4dd851cb3`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     SHAP is incorporated as an operational interpretation layer tightly coupled to the detection pipeline, enabling feature-level security reasoning and root-cause support rather than post-hoc visualization alone.
     ```
   - Excerpt 2:
     ```text
     In the ensemble structure, the most prominent parameters in anomalies have been mechanical power (6.35%; 42.46%) and reservoir height (3.95%; 26.42%)
     ```
   - Excerpt 3:
     ```text
     We have chosen a method called SHAP (SHapley Additive exPlanations) which is model-agnostic. This means it does not care about the inner workings of the model, but instead focuses on the data to explain why the model makes certain predictions.
     ```
   - Excerpt 4:
     ```text
     Figure 8 illustrates the distribution of SHAP values across all computed data points, highlighting the top five most important features based on their impact.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [CROSS-PAPER — PARTIALLY INCOMPARABLE SETTINGS] Papers differ in target infrastructure (private Hydroelectric Plant DT vs public SWaT/HIL-HAI/IoT-Modbus) and detector architecture (weighted anomaly ensemble vs LCV/MGD). Comparison focuses validly on architectural SHAP integration (intrinsic pipeline vs post-hoc tabular) rather than raw accuracy.
12. **Review decision:** `APPROVE WITH QUALIFICATION` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Verification & qualification:** Valid architectural comparison—compare the SHAP integration approaches **only**, not detection accuracy:
      - **Erkek & Irmak (2026):** Couple SHAP directly to their digital-twin weighted-ensemble detection pipeline and report both model-specific and ensemble feature contributions.
      - **Birihanu & Lendák (2025):** Apply model-agnostic SHAP to explain MGD predictions and identify top-five root-cause features.
      - **Qualification flag:** Explicitly note differences in underlying infrastructure and detector architecture.

---

### `rl-032` — Review Decision: REVISE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-032`
2. **Question:** Compare the anomaly detection performance reported on the SWaT dataset across Meli (2024), Pinto et al. (2024), and Siddique et al. (2025).
3. **Category:** `cross_paper_comparison`
4. **Difficulty:** `hard`
5. **Draft expected answer:** On SWaT, Meli (2024) reports 100% Precision/Recall/F1 via PCMCI causal link monitoring (with 3-min subsampling filtering short attacks, vs 76%/74%/73% F1 for RNN/TCN/TCE). Pinto et al. (2024) evaluate all 26 effective physical-impact attacks with a 115-feature VAE-LSTM achieving 0.70 Precision, 0.78 Recall, 0.74 F1, and 0.87 AUC (outperforming IF 0.66, LOF 0.73, OCSVM 0.49). Siddique et al. (2025) report GAN-LSTM achieving 0.87 Accuracy, 0.93 Precision, 0.99 Recall, and 0.91 F1 on SWaT.
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`); Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`); An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 4, 11, 13
8. **Relevant chunk ID(s):** `266f77eb-7c00-4a27-a068-309d6ed35e0c`, `d221e9cd-8373-4c64-b6ef-5d427d6968e1`, `773eb532-cc04-47f7-948a-950c238f27c6`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     SWAT Pepper Pr Rec F1 Pr Rec F1 Ours 100 100 100 66 92 77 RNN 96 63 76 84 79 82 TCN 100 59 74 89 73 80 TCE 99 58 73 86 95 90
     ```
   - Excerpt 2:
     ```text
     LOF 0.83 35,401 381,796 8854 16,492 0.79 0.68 0.73 OCSVM 0.72 27,136 360,255 30,395 24,757 0.47 0.52 0.49 VAN-AUC 0.82 35,804 368,923 21,727 16,089 0.62 0.68 0.65 VAE 0.82 35,912 369,031 21,619 15,981 0.62 0.69 0.65 VAE-LSTM (115) 0.87 40,490 373,566 17,034 11,403 0.70 0.78 0.74
     ```
   - Excerpt 3:
     ```text
     Dataset Accuracy Precision Recall F1-Score SWaT 0.87 0.93 0.99 0.91
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [CROSS-PAPER — CRITICAL INCOMPARABLE SETTINGS FLAG] SWaT metrics across these three papers are NOT apples-to-apples: (1) Meli subsamples SWaT to ~3 min (dropping short attacks) and trains on 70% of normal data / tests on 30% + attacks; (2) Pinto removes first 6 hours (98,200 samples), evaluates 26 physically impactful attacks with relabeled onset/stabilization windows across 442,543 test samples; (3) Siddique selects 52/44 features via Chi-Square, trains on 300k/496k samples with sliding window=30 and tau=0.49. Must highlight incomparability when reviewing.
12. **Review decision:** `REVISE` *(review document only; original candidate wording above preserved untouched)*.
    - **Original-PDF verification & revision rationale:** Retain the published SWaT metrics, **make the differing evaluation protocols explicit**, and state explicitly that the numbers are **not directly comparable** because data preparation, labels, splits, and evaluation protocols differ:
      - **Meli (2024):** Approximately 3-minute sampling; attacks shorter than this interval are excluded; PCMCI is learned using `70%` of normal data, with the remaining normal data used in online evaluation.
      - **Pinto et al. (2024):** Evaluates `26` physically impactful attack scenarios; preprocessing removes initial and additional stabilization data; authors also discuss relabeling and delayed physical effects.
      - **Siddique et al. (2025):** Uses feature selection, sliding-window sequence length `30`, and static threshold $\tau = 0.49$.
    - **Source-anomaly rule:** Preserve Siddique's published `F1 = 0.91` verbatim and explicitly flag its inconsistency with the harmonic mean of reported Precision (`0.93`) and Recall (`0.99`, harmonic $\approx 0.959$); do **not** silently replace the published number.
    - **Suggested revised question wording:** *"What SWaT anomaly detection metrics are reported by Meli (2024), Pinto et al. (2024), and Siddique et al. (2025), and how do their differing evaluation protocols (sampling/filtering, splits, relabeling, and windowing/thresholding) prevent these scores from being directly comparable?"*

---

### `rl-033` — Review Decision: REVISE WITH SOURCE ANOMALY FLAG *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-033`
2. **Question:** Compare how Pinto et al. (2024) and Siddique et al. (2025) differ in feature engineering and feature retention when preprocessing the SWaT dataset.
3. **Category:** `cross_paper_comparison`
4. **Difficulty:** `hard`
5. **Draft expected answer:** Pinto et al. retain all 51 SWaT sensors/actuators (including zero/low-variance and 99.99%-correlated features) so no potential attack surface is dropped, and expand to 115 features using 120s rolling-window stats (40 RWSF) and 10/20/30s lags (15 TF) plus StandardScaler. By contrast, Siddique et al. apply Chi-Square feature ranking (top 44 SWaT features), PCA dimensionality reduction, Min-Max Scaling, and Standard Scaling.
6. **Source paper title:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`); An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`)
7. **Source page number(s):** 5, 6, 7
8. **Relevant chunk ID(s):** `1cc332c8-23d7-4337-af14-2329c3f84b4b`, `0e7d94ff-8abf-482b-a0cd-826799663125`, `c89627b1-02d8-414c-8e7f-9f17a451c931`, `d2e94857-8295-40cc-baf1-c2a487c281d9`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Although a common practice is to eliminate features with zero or low variance in the training set, this work chooses to retain them. From a cybersecurity perspective, all features can potentially become attack surfaces.
     ```
   - Excerpt 2:
     ```text
     115 features, with 51 being the original features, 40 being RWSF extracted with windows of 120 s, and 15 being TF using lags of 10, 20, and 30 s.
     ```
   - Excerpt 3:
     ```text
     After chi- square feature ranking, the top 44 features for the SWaT dataset are placed in Table 3 based on the ranking score, and the top 50 features for the WADI dataset are in Table 4, respectively.
     ```
   - Excerpt 4:
     ```text
     PCA is employed to reduce dimensionality by transforming correlated variables into a smaller set of uncorrelated components
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [CROSS-PAPER — VERIFY FEATURE COUNTS AGAINST PDF] Contrasts Pinto's 115-feature design (recall 51+40+15=106 internal sum check flagged in rl-013) against Siddique's Chi-Square top-44 + PCA. Preprocessing choices are comparable in concept, though underlying window sizes differ (120s RWSF vs 30-step).
12. **Review decision:** `REVISE WITH SOURCE ANOMALY FLAG` *(review document only; original candidate wording above preserved untouched)*.
    - **Original-PDF verification & source-anomaly rule:**
      - **Pinto et al. (2024):** Reports `51` original features, `40` rolling-window statistical features (RWSF), and `15` time-shifted features (TF), while stating a total of `115` (`51 + 40 + 15 = 106`). Preserve the paper's stated `115` total and flag this arithmetic discrepancy without inventing the missing `9` features.
      - **Siddique et al. (2025):** Applies Chi-Square ranking to select the top `44` SWaT features and describes PCA, Min-Max Scaling, and Standard Scaling—**do not invent a PCA component count**.
    - **Suggested revised question wording:** *"How do Pinto et al. (2024) (retaining original features plus RWSF and time-shifted features to form their stated 115-feature dataset) and Siddique et al. (2025) (using Chi-Square ranking to top 44 features, PCA, and scaling) differ in SWaT preprocessing and feature-retention strategy?"* *(Include explicit anomaly flag for `51 + 40 + 15 = 106` vs stated `115`, and omit any fabricated PCA component count.)*

---

### `rl-034` — Review Decision: APPROVE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-034`
2. **Question:** Contrast how Meli (2024) and Birihanu & Lendák (2025) capture inter-variable dependencies in CPS/ICS time series.
3. **Category:** `cross_paper_comparison`
4. **Difficulty:** `hard`
5. **Draft expected answer:** Meli (2024) applies PCMCI causal discovery to learn directed, time-lagged causal parent-child links (c^n_{ij	au} over lags tau <= tau_max) and detects anomalies online by tracking coefficient errors per causal link via least squares (enabling root-cause localization on broken links). Birihanu & Lendák (2025) use LSTM-AE to size non-overlapping windows, compute pairwise instantaneous Pearson correlation matrices (LCM, >0.7) flattened into LCVs, and model LCV distributions with a Multivariate Gaussian Distribution (alpha threshold) plus post-hoc SHAP.
6. **Source paper title:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`); Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 1, 2, 4
8. **Relevant chunk ID(s):** `2ae22ce3-a79e-4b9c-a29d-9db5053305a8`, `f59e54e5-d07f-4380-bde6-295c7a9d0e09`, `6d7ff0e6-21a0-4a49-b7ac-29b5a1a0e3ce`, `544a1ff1-ce39-4814-9a35-edbc3f756bc9`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     we use state-of-the-art PCMCI algorithm [15] to learn normal causal links, and propose a novel OUAD algorithm to estimate causal correlation during real-time acquisition of sensor data.
     ```
   - Excerpt 2:
     ```text
     computing Equation (1) resorts to finding Pearson correlation coefficient cn i,j,τ between Xj and its parent Xi with delay τ.
     ```
   - Excerpt 3:
     ```text
     To identify the optimal window size for analysis, we evaluate the reconstruction error of the LSTM- AE model across different window sizes.
     ```
   - Excerpt 4:
     ```text
     Pearson and Spearman correlations are used to construct the LCM for each window of LSTM-AE.
     ```
   - Excerpt 5:
     ```text
     Once the LCM is calculated, it is squeezed into LCVs
     ```
   - Excerpt 6:
     ```text
     To model the latent correlations between features, we constructed a Latent Correlation Probability Model (LCMP) based on a MGD.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [CROSS-PAPER — CLEAN ARCHITECTURAL COMPARISON] Valid methodological contrast (lagged PCMCI causal links vs non-overlapping windowed pairwise Pearson LCV + MGD), though datasets beyond SWaT differ (Pepper vs HIL-HAI/IoT-Modbus) and evaluation granularities differ (per-3-min time step vs window-level).
12. **Review decision:** `APPROVE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Verification findings:** Contrasts Meli's PCMCI-based directed, time-lagged causal links and online monitoring of coefficient deviations against Birihanu & Lendák's window-based pairwise correlation matrices, LCV representation, MGD modeling, and thresholding—cleanly preserving the core distinction between lagged causal dependencies and window-level correlations.

---

### `rl-035` — Review Decision: APPROVE WITH QUALIFICATION *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-035`
2. **Question:** Across all five papers, which evaluation datasets are uniquely used in only one paper versus shared across multiple papers?
3. **Category:** `cross_paper_comparison`
4. **Difficulty:** `hard`
5. **Draft expected answer:** SWaT is shared by 4 of the 5 papers (Meli, Pinto et al., Siddique et al., and Birihanu & Lendák). Datasets unique to a single paper are: the hydroelectric power plant digital twin dataset (Erkek & Irmak only), SoftBank Pepper social robot dataset (Meli only), WADI water distribution dataset (Siddique et al. only), and HIL-HAI & IoT-Modbus datasets (Birihanu & Lendák only).
6. **Source paper title:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security (`s10207-026-01274-6.pdf`); Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series* (`2404.09871v4.pdf`); Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection (`s44196-024-00644-z.pdf`); An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks (`1-s2.0-S2773186325000714-main.pdf`); Explainable correlation-based anomaly detection for Industrial Control Systems (`frai-7-1508821.pdf`)
7. **Source page number(s):** 3, 4, 5, 6, 11
8. **Relevant chunk ID(s):** `6e658f53-39a7-4f37-a2e3-9439a821e7dd`, `c1b33c44-b592-4044-a217-d5988ae23cf7`, `1c3f05ca-287a-4220-9ee0-02090f2087bf`, `297b24b2-064d-461b-adba-57384f4ade91`, `7a73de7c-4d99-4fa7-9a11-c94e6d11fe2f`
9. **Exact source excerpt(s):**
   - Excerpt 1:
     ```text
     Thedigitaltwinhasbeendevelopedusingdatacollectedfrom thehydroelectricpowerplantundernominaloperatingconditions.
     ```
   - Excerpt 2:
     ```text
     namely, the SWAT industrial system and the social robot Pepper.
     ```
   - Excerpt 3:
     ```text
     The SWAT dataset was selected due to the following reasons
     ```
   - Excerpt 4:
     ```text
     • Secure Water Treatment (SWaT) [23] • Water Distribution (WADI) [23]
     ```
   - Excerpt 5:
     ```text
     In this study, we used the Secure Water Treatment (SWaT), HIL-based Augmented ICS Security, and IOT-Modbus datasets.
     ```
10. **Relevance grade:** `3 (HIGHLY RELEVANT)`
11. **Review notes:** [CROSS-PAPER — BROAD CORPUS INVENTORY + PDF METADATA ANOMALY] Covers all 5 documents. Extraction/paper note: D1 chunk 21 glues words ('Thedigitaltwinhasbeendeveloped...'), and D3 mentions SWaT as 'hydroelectric' on p. 5 before identifying it as SUTD's water treatment testbed. Also note Siddique uses 'SWaT' while Pinto & Birihanu evaluate subsets of 'SWaT A2 / 2015' (different feature counts: 51, 52, 53).
12. **Review decision:** `APPROVE WITH QUALIFICATION` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*.
    - **Verification & qualification:** Confirms SWaT is evaluated by Meli, Pinto et al., Siddique et al., and Birihanu & Lendák, while unique evaluation datasets are Erkek & Irmak's hydroelectric digital-twin plant, Meli's Pepper robot, Siddique's WADI, and Birihanu & Lendák's HIL-HAI and IoT-Modbus.
    - **Required qualification:** Clarify explicitly that Pinto et al.'s mention of WADI in their 10-dataset candidate screening list (p. 5) does **not** mean Pinto et al. experimentally evaluated WADI.

---

### `rl-036` — Review Decision: APPROVE AS UNANSWERABLE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-036`
2. **Question:** What precision and F1-score does the proposed anomaly detector achieve on the Tennessee Eastman Process (TEP) benchmark in these five papers?
3. **Category:** `unanswerable`
4. **Difficulty:** `hard`
5. **Draft expected answer:** [None — Unanswerable: abstain rather than fabricating an answer]
6. **Source paper title:** None — Unanswerable (no supporting source paper in corpus)
7. **Source page number(s):** None (Unanswerable)
8. **Relevant chunk ID(s):** None (Unanswerable)
9. **Exact source excerpt(s):**
   - *(None — unanswerable question has zero source chunks)*
10. **Relevance grade:** `0 (IRRELEVANT / UNANSWERABLE)`
11. **Review notes:** [UNANSWERABLE — ABSTENTION TEST 1/5] Existing notes: 'Unanswerable: None of the five papers evaluate the Tennessee Eastman Process (TEP) benchmark; their experimental datasets are the Hydroelectric Power Plant DT, SWaT, Pepper, WADI, HIL-HAI, and IoT-Modbus.' Confirm corpus mentions zero TEP occurrences. *(Dataset `review_notes`: Unanswerable: None of the five papers evaluate the Tennessee Eastman Process (TEP) benchmark; their experimental datasets are the Hydroelectric Power Plant DT, SWaT, Pepper, WADI, HIL-HAI, and IoT-Modbus.)*
12. **Review decision:** `APPROVE AS UNANSWERABLE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Original PDFs confirm no paper evaluates the Tennessee Eastman Process (TEP) benchmark.

---

### `rl-037` — Review Decision: APPROVE AS UNANSWERABLE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-037`
2. **Question:** What experimental F1-score and recall do Graph Neural Networks (GNNs) or TimesNet achieve compared to GAN-LSTM and MGD in the evaluation tables?
3. **Category:** `unanswerable`
4. **Difficulty:** `hard`
5. **Draft expected answer:** [None — Unanswerable: abstain rather than fabricating an answer]
6. **Source paper title:** None — Unanswerable (no supporting source paper in corpus)
7. **Source page number(s):** None (Unanswerable)
8. **Relevant chunk ID(s):** None (Unanswerable)
9. **Exact source excerpt(s):**
   - *(None — unanswerable question has zero source chunks)*
10. **Relevance grade:** `0 (IRRELEVANT / UNANSWERABLE)`
11. **Review notes:** [UNANSWERABLE — ABSTENTION TEST 2/5] Existing notes: 'Unanswerable: Siddique et al. (p. 17) mention GNNs/Transformers and Birihanu & Lendák (p. 12) mention TimesNet solely as future research directions; no experimental metrics for GNNs, Transformers, or TimesNet exist in the five papers.' Strong distractor testing keyword-only BM25 false positives. *(Dataset `review_notes`: Unanswerable: Siddique et al. (p. 17) mention GNNs/Transformers and Birihanu & Lendák (p. 12) mention TimesNet solely as future research directions; no experimental metrics for GNNs, Transformers, or TimesNet exist in the five papers.)*
12. **Review decision:** `APPROVE AS UNANSWERABLE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Original PDFs confirm GNNs and TimesNet are mentioned only as future directions, not evaluated with experimental F1 or recall scores.

---

### `rl-038` — Review Decision: APPROVE AS UNANSWERABLE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-038`
2. **Question:** What detection accuracy and TLS handshake latency are measured on the MQTT-IoT-IDS dataset across these five studies?
3. **Category:** `unanswerable`
4. **Difficulty:** `hard`
5. **Draft expected answer:** [None — Unanswerable: abstain rather than fabricating an answer]
6. **Source paper title:** None — Unanswerable (no supporting source paper in corpus)
7. **Source page number(s):** None (Unanswerable)
8. **Relevant chunk ID(s):** None (Unanswerable)
9. **Exact source excerpt(s):**
   - *(None — unanswerable question has zero source chunks)*
10. **Relevance grade:** `0 (IRRELEVANT / UNANSWERABLE)`
11. **Review notes:** [UNANSWERABLE — ABSTENTION TEST 3/5] Existing notes: 'Unanswerable: Pinto et al. (p. 5) list MQTT-IOT-IDS [22] only as one of ten candidate datasets considered prior to selecting SWaT; no experiments, accuracy metrics, or TLS measurements are reported on MQTT-IOT-IDS.' Tests abstention when a dataset name appears only in a citation list. *(Dataset `review_notes`: Unanswerable: Pinto et al. (p. 5) list MQTT-IOT-IDS [22] only as one of ten candidate datasets considered prior to selecting SWaT; no experiments, accuracy metrics, or TLS measurements are reported on MQTT-IOT-IDS.)*
12. **Review decision:** `APPROVE AS UNANSWERABLE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Original PDFs confirm MQTT-IoT-IDS is mentioned only in Pinto's candidate-dataset screening list (not evaluated) and no TLS handshake latency measurements are reported.

---

### `rl-039` — Review Decision: APPROVE AS UNANSWERABLE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-039`
2. **Question:** How does federated learning perform on the WADI dataset compared to centralized GAN-LSTM training in Siddique et al. (2025)?
3. **Category:** `unanswerable`
4. **Difficulty:** `hard`
5. **Draft expected answer:** [None — Unanswerable: abstain rather than fabricating an answer]
6. **Source paper title:** None — Unanswerable (no supporting source paper in corpus)
7. **Source page number(s):** None (Unanswerable)
8. **Relevant chunk ID(s):** None (Unanswerable)
9. **Exact source excerpt(s):**
   - *(None — unanswerable question has zero source chunks)*
10. **Relevance grade:** `0 (IRRELEVANT / UNANSWERABLE)`
11. **Review notes:** [UNANSWERABLE — ABSTENTION TEST 4/5] Existing notes: 'Unanswerable: Pinto et al. discuss federated learning on vertically partitioned SWaT [17] in Related Work, and Siddique et al. (p. 16) mention federated learning/differential privacy only as conceptual privacy mitigations; no federated learning experiments on WADI are conducted.' Strong multi-paper distractor. *(Dataset `review_notes`: Unanswerable: Pinto et al. discuss federated learning on vertically partitioned SWaT [17] in Related Work, and Siddique et al. (p. 16) mention federated learning/differential privacy only as conceptual privacy mitigations; no federated learning experiments on WADI are conducted.)*
12. **Review decision:** `APPROVE AS UNANSWERABLE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Original PDFs confirm federated learning is mentioned only in related work or as a possible privacy technique, with no federated-learning experiment on WADI reported.

---

### `rl-040` — Review Decision: APPROVE AS UNANSWERABLE *(JSON status: UNREVIEWED)*

1. **Question ID:** `rl-040`
2. **Question:** What monthly cloud GPU deployment cost (in USD) or wattage power consumption is reported for running the hydroelectric digital twin ensemble or VAE-LSTM-115 in production?
3. **Category:** `unanswerable`
4. **Difficulty:** `hard`
5. **Draft expected answer:** [None — Unanswerable: abstain rather than fabricating an answer]
6. **Source paper title:** None — Unanswerable (no supporting source paper in corpus)
7. **Source page number(s):** None (Unanswerable)
8. **Relevant chunk ID(s):** None (Unanswerable)
9. **Exact source excerpt(s):**
   - *(None — unanswerable question has zero source chunks)*
10. **Relevance grade:** `0 (IRRELEVANT / UNANSWERABLE)`
11. **Review notes:** [UNANSWERABLE — ABSTENTION TEST 5/5] Existing notes: 'Unanswerable: None of the five papers report financial deployment costs (USD) or electrical wattage measurements for running the models.' Tests abstention against cost/runtime distractors (Siddique mentions SME cost qualitatively without dollar figures). *(Dataset `review_notes`: Unanswerable: None of the five papers report financial deployment costs (USD) or electrical wattage measurements for running the models.)*
12. **Review decision:** `APPROVE AS UNANSWERABLE` *(review document only; `candidates_unreviewed.json` remains `UNREVIEWED`)*. Original PDFs confirm no monthly cloud GPU deployment costs in USD or wattage measurements are reported.

---

## Summary of Questions Requiring Special Attention

### Batch 1 Review Status (`rl-001` to `rl-010`)
- **APPROVE (`5`):** `rl-001`, `rl-003`, `rl-004`, `rl-006`, `rl-008` *(dataset JSON remains `UNREVIEWED`; `rl-003`, `rl-004`, `rl-008` visually verified against original PDFs)*.
- **REVISE (`5`):** `rl-002`, `rl-005`, `rl-007`, `rl-009`, `rl-010` *(suggested revised question wordings added inline in Batch 1)*.
- **HOLD (`0`):** `none` *(Note: prompt draft summary omitted `rl-008`, listing 4 `APPROVE`; since `rl-008` is verified and set to `APPROVE`, Batch 1 totals `5 APPROVE + 5 REVISE + 0 HOLD = 10`)*.

### Batch 2 Review Status (`rl-011` to `rl-020`)
- **APPROVE (`4`):** `rl-011`, `rl-015`, `rl-017`, `rl-018` *(dataset JSON remains `UNREVIEWED`)*.
- **APPROVE WITH SOURCE ANOMALY FLAG (`1`):** `rl-019` *(Table 7/8 `F1` values preserved verbatim as source-reported values; harmonic-mean discrepancies documented without altering printed numbers)*.
- **REVISE (`5`):** `rl-012` (split 2 + preserve `"hydroelectric plant"` anomaly), `rl-013` (split feature vs loss + preserve `106` vs `115` anomaly), `rl-014` (split metrics / scenarios / runtime), `rl-016` (narrow to generator & LSTM temporal modeling), `rl-020` (split model limitations vs source-reported deployment constraints).
- **HOLD (`0`):** `none`.

### Batch 3 Review Status (`rl-021` to `rl-030` — All Holds Resolved via Original PDFs)
- **APPROVE (`2`):** `rl-021`, `rl-025`.
- **APPROVE WITH QUALIFICATION (`1`):** `rl-029` *(authors' interpretation qualification; `tau` alone not claimed as sole cause)*.
- **REVISE (`6`):** `rl-022`, `rl-023`, `rl-024`, `rl-026` (remove unsupported scenario-to-SHAP causal mapping; separate detector vs ensemble SHAP), `rl-027` (distinct Attack 8 & Attack 26 mechanisms; preserve tags), `rl-030`.
- **REVISE WITH SOURCE ANOMALY FLAG (`1`):** `rl-028` *(preserve and flag Attack `6` unused-chemical-sensor exclusion vs. 2-hour physical-impact contradiction without reconciling)*.
- **HOLD (`0`):** `none`.

### Batch 4 Review Status (`rl-031` to `rl-040`)
- **APPROVE (`1`):** `rl-034` *(lagged PCMCI causal links vs windowed LCM/LCV + MGD)*.
- **APPROVE WITH QUALIFICATION (`2`):** `rl-031` *(compare SHAP integration approaches only, flag infrastructure/detector differences)*, `rl-035` *(clarify Pinto screened WADI without evaluating it)*.
- **APPROVE AS UNANSWERABLE (`5`):** `rl-036`, `rl-037`, `rl-038`, `rl-039`, `rl-040`.
- **REVISE (`1`):** `rl-032` *(make SWaT protocol differences explicit, declare incomparability, preserve Siddique `F1=0.91` & flag harmonic-mean mismatch)*.
- **REVISE WITH SOURCE ANOMALY FLAG (`1`):** `rl-033` *(preserve Pinto `115` vs `106` sum discrepancy; omit unstated PCA count for Siddique)*.
- **HOLD (`0`):** `none`.

### Overall Corpus Human-Review Tally (`40 / 40` Reviewed in `BENCHMARK_REVIEW.md`; `0` Pending)
- **APPROVE (`12`):** `rl-001`, `rl-003`, `rl-004`, `rl-006`, `rl-008`, `rl-011`, `rl-015`, `rl-017`, `rl-018`, `rl-021`, `rl-025`, `rl-034`
- **APPROVE WITH SOURCE ANOMALY FLAG (`1`):** `rl-019`
- **APPROVE WITH QUALIFICATION (`3`):** `rl-029`, `rl-031`, `rl-035`
- **APPROVE AS UNANSWERABLE (`5`):** `rl-036`, `rl-037`, `rl-038`, `rl-039`, `rl-040`
- **REVISE (`17`):** `rl-002`, `rl-005`, `rl-007`, `rl-009`, `rl-010`, `rl-012`, `rl-013`, `rl-014`, `rl-016`, `rl-020`, `rl-022`, `rl-023`, `rl-024`, `rl-026`, `rl-027`, `rl-030`, `rl-032`
- **REVISE WITH SOURCE ANOMALY FLAG (`2`):** `rl-028`, `rl-033`
- **HOLD (`0`):** `none`
- *(Dataset status unchanged: `evaluation/datasets/candidates_unreviewed.json` remains 100% unmodified with all `40` candidates marked `UNREVIEWED`.)*

### A. Extraction Problems & Source PDF Anomalies
- **`rl-001`, `rl-002`, `rl-035` (`s10207-026-01274-6.pdf`):** Springer PDF word-gluing (`Thedigitaltwinhasbeendeveloped...`, `recordshavebeenretainedasusabledigitaltwindevelopment`, `plantspeciﬁc`), ligatures (`ﬁve`), and dropped commas (`163621`).
- **`rl-003` (`s10207-026-01274-6.pdf`):** Visually verified: dropped symbol in Eq. (2) is $\Delta_t = |X_t - \hat{X}_t|$ (**not** $\epsilon$; extracted as `deviation vector t`), and printed Eq. (4) literally reads $S_t = \sum(w_i, b_i(t))$ (unusual comma notation preserved).
- **`rl-007`, `rl-008`, `rl-009` (`2404.09871v4.pdf`):** Scalar absolute-value bars in Algorithm 1 extracted as `»»»»»`, 2-norm threshold $\bar{e}_{ij\tau}$ in Eq. (2) extracted as `¯e`, and two typos in the source PDF itself (`Weights, i.e., remote control of wheels` for Wheels, `2.2 MHz` CPU clock for GHz).
- **`rl-012` (`s44196-024-00644-z.pdf`):** Glued footnote (`WADI,1`), and the paper itself mislabels SWaT as `a hydroelectric plant` on p. 5 before identifying it as SUTD's water treatment plant.
- **`rl-013` (`s44196-024-00644-z.pdf`):** Internal arithmetic discrepancy in Step 1 (`51 + 40 + 15` sums to `106`, yet the paper states `115 features`) — verify PDF p. 14.
- **`rl-016`, `rl-017`, `rl-018`, `rl-020` (`1-s2.0-S2773186325000714-main.pdf`):** Elsevier soft hyphens split words with spaces in source chunks (`mi nority`, `op erations`, `re quires`, `typi cally`), and multi-column tables (`Table 1`, `Table 5`, `Table 7`, `Table 8`) linearized.
- **`rl-021`, `rl-024` (`frai-7-1508821.pdf`):** Matrix subscripts flattened (`r_i_j_N_N`), `Table 1` `IoT_Modbus` `W=8` prints `49 49` missing decimal prefix, and `rl-030` chunk 22 glues footnote 4 into `ranges from 0 to 14`.

### B. Numerical Claims Requiring Original PDF Verification
- **High priority (`rl-019` — `1-s2.0-S2773186325000714-main.pdf`):** Table 7/8 SWaT (`Pr=0.93, Rec=0.99` -> printed `F1=0.91` vs harmonic `0.959`) and WADI (`Pr=0.97, Rec=0.75` -> printed `F1=0.82` vs harmonic `0.846`), plus Table 8 vs Section 5.1 prose conflict on MAD-GAN Recall (`0.63`/`0.33` in Table 8 vs `95.3%`/`69.2%` in text). Must check original PDF!
- **High priority (`rl-024` — `frai-7-1508821.pdf`):** HIL-HAI `Table 1` `W=256` (`Pr=0.96, Rec=0.77, F1=0.87, AUC=0.58`) vs `W=512` (`AUC=0.76`) vs Exp 2 prose (`exceeding 58.0% recall`, `F1-score ... over 0.53%`) and Abstract (`0.96% precision and 0.84% F1-score`). Verify actual table values in PDF p. 8.
- **High priority (`rl-022` — `frai-7-1508821.pdf`):** Combined record totals (`946,719`, `995,404`, `287,156`) vs Exp 1–3 counts (`495,000` / `53` feat; `309,601` / `54` feat; `222,856` / `6` feat) vs HIL-HAI text (`51` and `63` features on p. 6).
- **Standard table checks:** Verify linearized table values in **`rl-002`** (Table 1 p. 12), **`rl-005`** (Table 3 p. 13), **`rl-007`** (p. 3), **`rl-009`** (Table II p. 4 vs p. 6 text), **`rl-012`** (p. 7), **`rl-014`** (Tables 4–5 pp. 13–16), **`rl-017`** (Table 1 p. 5: SWaT `52` vs `51` features), **`rl-018`** (Table 5 p. 9), **`rl-020`** (`50–200 ms`, `<2 GB RAM`, p. 15), **`rl-026`** (Table 2 p. 12 & SHAP p. 13), **`rl-028`** (`41 -> 26` counts p. 5), **`rl-029`**, **`rl-030`**, **`rl-032`** *(Note: **`rl-004`** Table 4 p. 13 check is complete)*.

### C. Cross-Paper Comparisons Using Potentially Incomparable Settings
- **`rl-032` (SWaT performance comparison — CRITICAL):** Meli subsamples SWaT to ~3 min (dropping `<3 min` attacks) and evaluates 70/30 normal splits; Pinto evaluates 26 physically impactful attacks with relabeled onset/stabilization windows (442,543 test samples, 115 features); Siddique evaluates 52/44 features with sliding window `30` and static `tau=0.49`. Metrics (`100%`, `0.74`, `0.91` F1) are not measured on identical test splits/labels.
- **`rl-031`:** SHAP frameworks are compared structurally, though evaluated on different CPS domains (hydroelectric DT vs SWaT/HIL-HAI/IoT-Modbus).
- **`rl-033` & `rl-034`:** Contrast methodologies cleanly, but differ in window lengths (`120s` vs `30` steps; causal lag `tau_max` vs non-overlapping windows) and auxiliary datasets.

### D. Ambiguous or Overly Broad Multi-Part Questions
- **`rl-007`, `rl-009`, `rl-012`, `rl-014`, `rl-020`, `rl-022`, `rl-035`:** These pack multiple sub-questions (multiple datasets, 5+ metrics, timing + accuracy, or all 5 papers). During human review, consider either keeping them as hard recall/synthesis checks or narrowing sub-metrics in `expected_answer` so grading remains deterministic.

### E. Unanswerable Questions (`5` Abstention Benchmarks)
- **`rl-036`** (`unanswerable`, grade `0`): Tennessee Eastman Process (TEP) benchmark — absent across all 5 papers.
- **`rl-037`** (`unanswerable`, grade `0`): GNN / TimesNet experimental scores — mentioned only as future work (Siddique p. 17; Birihanu p. 12).
- **`rl-038`** (`unanswerable`, grade `0`): MQTT-IoT-IDS accuracy & TLS latency — dataset only cited in Pinto's 10-dataset candidate screening list (p. 5).
- **`rl-039`** (`unanswerable`, grade `0`): Federated learning experiment on WADI — only referenced as prior work on SWaT / future privacy mitigation.
- **`rl-040`** (`unanswerable`, grade `0`): Cloud GPU deployment cost in USD or electrical wattage — not reported in any paper.

