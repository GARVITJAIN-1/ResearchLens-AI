# Phase 10 Human Review Sheet

- **Benchmark SHA-256:** `E444EEFBE12B86D18EEAF3F486991CA50BA148B7DF3A3170B32F5B555A2A59F7`
- **Verification Rule:** Machine scores below (`proposed_evaluation_scores`) are unconfirmed automated proxies (`is_human_verified: false`). Set `reviewer_decision` (`APPROVE`, `REVISE`, `FAIL_HALLUCINATION`, `FAIL_ABSTENTION`, etc.) after manual inspection.

## rl-001 (factual • easy • answerable)

**Question:** What five functional process modules organize the physics-informed hydroelectric power plant digital twin in Erkek & Irmak (2026)?

**Expected Answer:** It is organized into five functional process modules: reservoir pool, generator, turbine, transformer, and line feeder.

**Generated Answer (abstained=False):**

Direct Evidence:
- The digital twin is organized into five functional process modules: reservoir pool, generator, turbine, transformer, and line feeder. [C1]

Explanation:
According to Erkek & Irmak (2026), the physics-informed digital twin is organized into five functional process modules: the reservoir pool, generator, turbine, transformer, and line feeder [C1, C2, C5].

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security
**Retrieved Chunk IDs:** `94c1a06f-d99e-45d0-89af-b79ba6bf37f4, de19211e-1a9b-4496-b2ed-8bdba14f824c, 9e2d0417-7f44-45f7-b388-b8cb344c562f, 09becad9-b9e5-4d07-bd9b-c63702d030b9, c25d70e6-9907-450a-afc5-7ba25e508a0a, 3520c320-9a3b-4deb-a8e0-071dbee0abe9, 64f100f3-1539-4606-bf3e-bebdc364ebea, 202cdf9d-184a-47ae-81d2-813778693053, 7469f9fe-bf24-40eb-acc0-c31469727091, c908fc2d-76f6-478f-b708-334347f7aee9`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.8, verified=True): "The digital twin is organized into five functional process modules: reservoir pool, generator, turbine, transformer, and line feeder. Within each module, raw input measurements are converted into derived hydraulic, mechanical, or electrical state indicators that collectively describe the nominal operating condition of the plant."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 1.0, "completeness": 1.0, "question_relevance": 0.75, "expected_token_f1": 0.48, "numeric_match_rate": null, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 2, "supported_claims": 2, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 0.5, "citation_doc_coverage": 1.0, "supported_citation_claims": 1, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.5}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-002 (dataset_identification • easy • answerable)

**Question:** According to Erkek & Irmak (2026) Table 1, how many raw field records and aligned samples were retained for digital twin development and external testing, and how are the final labeled evaluation samples partitioned into normal and anomalous classes?

**Expected Answer:** Table 1 reports 163,621 raw field records and 24,234 aligned samples for digital twin development, 16,667 raw field records and 2,560 aligned samples for external testing, and 2,449 final labeled evaluation samples partitioned into 1,340 normal and 1,109 anomalous samples.

**Generated Answer (abstained=False):**

Direct Evidence:
- There were 163,621 raw field records for digital twin development and 24,234 aligned digital twin development samples. [C1]
- There were 16,667 raw field records for the external test and 2,560 aligned digital twin test samples. [C1]
- The final labeled evaluation samples consist of 2,449 samples, partitioned into 1,340 normal samples and 1,109 anomalous samples. [C1]

Explanation:
According to Table 1 in Erkek & Irmak (2026), the digital twin development phase utilized 163,621 raw field records, which resulted in 24,234 aligned development samples [C1]. For the external test phase, 16,667 raw field records were processed, yielding 2,560 aligned digital twin test samples [C1]. From these, a final labeled evaluation subset of 2,449 samples was constructed, comprising 1,340 normal instances and 1,109 anomalous instances [C1].

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `7469f9fe-bf24-40eb-acc0-c31469727091, 6e658f53-39a7-4f37-a2e3-9439a821e7dd, db1ca6f6-e4f6-4782-bfcb-52df15219493, c25d70e6-9907-450a-afc5-7ba25e508a0a, 648674b3-07af-47bd-be2f-68fccb6cfe69, 94c1a06f-d99e-45d0-89af-b79ba6bf37f4, 8b13f179-c9fc-4ba9-9e97-542d61b95606, 09becad9-b9e5-4d07-bd9b-c63702d030b9, ef2b87c3-a2ec-4c32-beb9-0303023d35ab, 0b4ba746-7ace-4a21-8f97-7a5f543575a5`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.12, verified=True): "Irmak Table 1 Summary of the experimental dataset characteristics used for digital twin development and anomaly detection Property Value DT development period 2025-03-02 01:00:00 – 2025-03-06 01:10:00 DT development duration 4 days 10 minutes Development data sampling structure Irregular time series Representative development sampling interval Median..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.928571, "completeness": 0.95, "question_relevance": 0.8, "expected_token_f1": 0.507692, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 6, "supported_claims": 6, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 0.5, "citation_doc_coverage": 1.0, "supported_citation_claims": 5, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.833333}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-003 (methodology_identification • medium • answerable)

**Question:** Which four unsupervised anomaly detectors are combined in Erkek & Irmak's weighted voting ensemble, and how are their outputs fused?

**Expected Answer:** It combines Isolation Forest, Elliptic Envelope, One-Class Support Vector Machine, and Local Outlier Factor. Each model outputs a binary anomaly decision (0 or 1) from digital-twin deviation features, which are combined via a linear weighted sum weighted by validation performance/stability and thresholded against tau.

**Generated Answer (abstained=False):**

Direct Evidence:
- The proposed framework employs a heterogeneous ensemble of unsupervised anomaly detectors including Isolation Forest, Elliptic Envelope, One-Class Support Vector Machine, and Local Outlier Factor [C1, C3]. [C1, C3]
- The outputs of the individual anomaly detection models are integrated using a weighted voting ensemble strategy where weights are assigned based on performance [C1]. [C1]

Explanation:
In Erkek and Irmak's framework, the heterogeneous ensemble combines four unsupervised anomaly detection models: Isolation Forest (IF), Elliptic Envelope (EE), One-Class Support Vector Machine (OC-SVM), and Local Outlier Factor (LOF) [C1, C3]. These models analyze the deviation feature set using distinct mathematical principles to capture different anomaly characteristics [C1]. Their individual outputs are fused using a weighted voting ensemble strategy rather than treating all models equally [C1].

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable correlation-based anomaly detection for Industrial Control Systems, Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `45915509-fc8c-433d-a5bc-0dd3e02b822b, 8b13f179-c9fc-4ba9-9e97-542d61b95606, c25d70e6-9907-450a-afc5-7ba25e508a0a, 0b4ba746-7ace-4a21-8f97-7a5f543575a5, 64f100f3-1539-4606-bf3e-bebdc364ebea, 0e7d94ff-8abf-482b-a0cd-826799663125, 6e658f53-39a7-4f37-a2e3-9439a821e7dd, f73bd025-b745-449b-b4f3-dd8aeed6c200, 10ae3a11-48b7-45ed-a2b0-a0f0b1bb7a0b, aac33f1a-9f89-4f9f-a45f-732f1b7a625c`
**Citation IDs:** `C1, C3`

**Citation Excerpts:**
- `[C1]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.10, verified=True): "3.6 Weighted voting ensemble strategy The outputs of the individual anomaly detection models are integrated using a weighted voting ensemble strategy. Rather than treating all models equally, weights are assigned based"
- `[C3]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.1, verified=True): "Deviations between physical measurements and digital twin outputs are transformed into anomaly-sensitive features and analyzed by a heterogeneous ensemble of unsupervised detectors, including Isolation Forest, Elliptic Envelope, One-Class Support Vector Machine, and Local Outlier Factor."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.527778, "completeness": 0.369444, "question_relevance": 0.846154, "expected_token_f1": 0.30303, "numeric_match_rate": 0.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 5, "supported_claims": 5, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.0, "citation_chunk_coverage": 0.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.8}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-004 (numerical_result • medium • answerable)

**Question:** In Erkek & Irmak (2026) Table 4, what ROC-AUC, F1-score, False Alarm Rate (FAR), and Accuracy did the proposed ensemble achieve compared to the AE and LSTM-AE baselines?

**Expected Answer:** The proposed weighted voting ensemble achieved ROC-AUC 0.9725, F1 0.9690, FAR 5.30%, and Accuracy 0.9710. By contrast, AE achieved ROC-AUC 0.9785, F1 0.8765, FAR 20.76%, and Accuracy 0.8754, while LSTM-AE achieved ROC-AUC 0.9830, F1 0.8544, FAR 28.23%, and Accuracy 0.8456.

**Generated Answer (abstained=False):**

Direct Evidence:
- In Table 4, the proposed ensemble achieved an ROC-AUC of 0.9725, an F1-score of 0.9690, a False Alarm Rate (FAR) of 5.30%, and an Accuracy of 0.9710. [C1]
- In Table 4, the Autoencoder (AE) baseline achieved an ROC-AUC of 0.9785, an F1-score of 0.8765, a False Alarm Rate (FAR) of 20.76%, and an Accuracy of 0.8754. [C1]
- In Table 4, the LSTM autoencoder (LSTM-AE) baseline achieved an ROC-AUC of 0.9830, an F1-score of 0.8544, a False Alarm Rate (FAR) of 28.23%, and an Accuracy of 0.8456. [C1]

Explanation:
According to Table 4 of Erkek & Irmak (2026), the proposed weighted voting ensemble achieved an ROC-AUC of 0.9725, an F1-score of 0.9690, a False Alarm Rate (FAR) of 5.30%, and an Accuracy of 0.9710 [C1]. In comparison, the AE baseline obtained an ROC-AUC of 0.9785, an F1-score of 0.8765, a False Alarm Rate (FAR) of 20.76%, and an Accuracy of 0.8754 [C1]. The LSTM-AE baseline recorded an ROC-AUC of 0.9830, an F1-score of 0.8544, a False Alarm Rate (FAR) of 28.23%, and an Accuracy of 0.8456 [C1].

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, Explainable correlation-based anomaly detection for Industrial Control Systems, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `0b4ba746-7ace-4a21-8f97-7a5f543575a5, c25d70e6-9907-450a-afc5-7ba25e508a0a, f5c9fb21-7728-481f-9eb0-047bc1fca50b, 8e73f385-4168-42d3-8708-8dda58e18404, d221e9cd-8373-4c64-b6ef-5d427d6968e1, 773eb532-cc04-47f7-948a-950c238f27c6, 6d7ff0e6-21a0-4a49-b7ac-29b5a1a0e3ce, d5e225ae-6247-4bf3-949a-9dac4c0a069b, 21ae1c0c-d3db-4497-ae4b-e21a8f5ab8fe, 5aa45f0e-8163-41bd-89db-00537b8a6042`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.13, verified=True): "Page 13 of 18 Table 3 Quantitative prediction accuracy of the digital twin before deviation calculation Variable N MAE RMSE CVRMSE (%) R2 MAPE (%) Mechanical power 6670 3.7920 4.0705 1.8716 0.9660 1.7353 Water flow rate 6670 0.000076 0.000635 0.6866 0.9954 0.0837 Nozzle-1 position 6670 0.0131 0.0846 0.5746 0.9963 0.0887 Nozzle-2 position 6670 0.0123..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.952381, "completeness": 0.966667, "question_relevance": 0.833333, "expected_token_f1": 0.521327, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 6, "supported_claims": 6, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 5, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.833333}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-005 (limitations • medium • answerable)

**Question:** In Erkek & Irmak's (2026) hydroelectric digital twin evaluation, why did the reservoir water-level variable exhibit a strongly negative R2 (-360.3563) despite achieving low percentage prediction error (MAPE = 1.7158%, CVRMSE = 1.7390%)?

**Expected Answer:** The negative R2 (-360.3563) for reservoir water level was primarily attributable to the signal's low variance rather than poor prediction quality, as percentage-based error remained limited (MAPE = 1.7158%, CVRMSE = 1.7390%).

**Generated Answer (abstained=False):**

Direct Evidence:
- The reservoir-level signal produced a low R2 value, but its percentage-based error remained limited (MAPE = 1.7158%; CVRMSE = 1.7390%), indicating that the reduced R2 is primarily attributable to the low variance of the signal rather than poor prediction quality. [C1]
- The quantitative prediction accuracy table reports the reservoir water level metrics as MAE = 4.4719, RMSE = 4.5323, CVRMSE = 1.7390%, R2 = -360.3563, and MAPE = 1.7158%. [C3]

Explanation:
In the evaluation by Erkek & Irmak (2026), the reservoir water-level variable exhibited a strongly negative R2 value of -360.3563 even though it achieved a low percentage prediction error (MAPE = 1.7158% and CVRMSE = 1.7390%) [C1, C3]. According to the study, this reduced and negative R2 is attributable to the low variance of the signal rather than poor prediction quality [C1].

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security
**Retrieved Chunk IDs:** `7469f9fe-bf24-40eb-acc0-c31469727091, 8e73f385-4168-42d3-8708-8dda58e18404, 0b4ba746-7ace-4a21-8f97-7a5f543575a5, db1ca6f6-e4f6-4782-bfcb-52df15219493, 202cdf9d-184a-47ae-81d2-813778693053, 9e2d0417-7f44-45f7-b388-b8cb344c562f, c25d70e6-9907-450a-afc5-7ba25e508a0a, 0f8d5825-f7cb-4c03-bb91-42ceabddbf13, 09becad9-b9e5-4d07-bd9b-c63702d030b9, 94c1a06f-d99e-45d0-89af-b79ba6bf37f4`
**Citation IDs:** `C1, C3`

**Citation Excerpts:**
- `[C1]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.12, verified=True): "Although the reservoir-level signal produced a low R2 value, its percentage-based error remained limited (MAPE = 1.7158%; CVRMSE = 1.7390%), indicating that the reduced R2 is primarily attributable to the low variance of the signal rather than poor prediction quality."
- `[C3]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.13, verified=True): "Page 13 of 18 Table 3 Quantitative prediction accuracy of the digital twin before deviation calculation Variable N MAE RMSE CVRMSE (%) R2 MAPE (%) Mechanical power 6670 3.7920 4.0705 1.8716 0.9660 1.7353 Water flow rate 6670 0.000076 0.000635 0.6866 0.9954 0.0837 Nozzle-1 position 6670 0.0131 0.0846 0.5746 0.9963 0.0887 Nozzle-2 position 6670 0.0123..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 1.0, "completeness": 1.0, "question_relevance": 0.78125, "expected_token_f1": 0.444444, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 4, "supported_claims": 4, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 3, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.75}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-006 (factual • easy • answerable)

**Question:** What four theoretical assumptions are required for PCMCI causal discovery to be sound and complete in Meli (2024)?

**Expected Answer:** PCMCI requires four assumptions: (1) Causal sufficiency, (2) Causal Markov condition, (3) Faithfulness, and (4) Causal stationarity.

**Generated Answer (abstained=False):**

Direct Evidence:
- Assumption 1 (Causal sufficiency): Consider Xi, Xj in X. Any causal parent of them is in X. In case a variable Y not in X causes Xi, Xj, then the causal analysis of only variables in X would highlight a spurious apparent causal correlation between Xi, Xj. [C1]
- Assumption 2 (Causal Markov condition): If Xi is a causal parent for Xj, then the parents of Xi are not parents of Xj. [C1]
- Assumption 3 (Faithfulness): The causal model of X contains all causal parents following causal Markov condition. [C1]
- Assumption 4 (Causal stationarity): If xi t-tau is a causal parent of xj t, this holds for all t <= T. [C1]

Explanation:
According to Meli (2024), efficient algorithms such as PCMCI are sound and complete under four specific assumptions: Causal sufficiency (Assumption 1), Causal Markov condition (Assumption 2), Faithfulness (Assumption 3), and Causal stationarity (Assumption 4) [C1].

**Source Document Titles:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `515c32de-cd1d-4180-b532-ccb8b84707ef, 2ae22ce3-a79e-4b9c-a29d-9db5053305a8, 01103619-d7a4-4681-ba5a-b5064b819e14, c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9, f59e54e5-d07f-4380-bde6-295c7a9d0e09, 13a2b8d5-cd7a-4a76-831f-58dfa130b890, 69547a8b-c4f0-4101-9ff6-2e010134c439, 0c2c5281-6b26-42e8-9cb6-34eea32bc76b, 266f77eb-7c00-4a27-a068-309d6ed35e0c, 35e09e04-9abf-4bc8-9430-c1dc339b65a3`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.2, verified=True): "In case a variable Y /∈X causes Xi, Xj, then the causal analysis of only variables in X would highlight a spurious apparent causal correlation between Xi, Xj. Assumption 2 (Causal Markov condition). If Xi is a causal parent for Xj, then the parents of Xi are not parents of Xj. Assumption 3 (Faithfulness)."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.9, "completeness": 0.93, "question_relevance": 0.727273, "expected_token_f1": 0.207547, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 5, "supported_claims": 5, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.8}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-007 (dataset_identification • easy • answerable)

**Question:** Which two benchmark datasets are used to evaluate Meli (2024), how many physical or sensor variables does each contain, and what three cyber-physical attack types are included in the SoftBank Pepper dataset?

**Expected Answer:** Meli (2024) evaluates two datasets: (1) SWaT (6-stage process, 51 physical variables) and (2) the SoftBank Pepper humanoid robot dataset (256 sensor readings across 3 attack types: LED, Joints, and "Weights, i.e., remote control of wheels").

**Generated Answer (abstained=False):**

Direct Evidence:
- The two benchmark datasets used for validating the methodology in Meli (2024) are the SWAT industrial system and the social robot Pepper. [C3]
- The SWAT dataset is characterized by 51 physical variables representing actuators and sensors. [C3]
- The Pepper dataset consists of 256 sensor readings, including kinematic states of joints and wheels, accelerometers, LED, and laser configurations. [C3, C5]
- The SoftBank Pepper dataset includes three different cyberphysical attacks: LED (pseudo-random remote activation of LEDs), Joints (remote control of joints), and Weights (remote control of wheels). [C3, C5, C10]

Explanation:
Meli (2024) evaluates its methodology using two benchmark datasets: the SWAT industrial system and the SoftBank Pepper social robot [C3]. SWAT contains 51 physical variables corresponding to actuators and sensors [C3]. The Pepper dataset contains 256 sensor readings (with 255 variables noted in causal modeling context) [C3, C7, C8] and includes three cyber-physical attack types: LED (pseudo-random remote activation of LEDs), Joints (remote control of joints), and Weights (remote control of wheels) [C3, C5, C10].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `784d24c1-60bb-4445-8242-187d513760c7, 8ed87a6c-1aa1-474a-b934-c5951ce91f91, c1b33c44-b592-4044-a217-d5988ae23cf7, c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9, ae9b21ff-4a0d-4292-a8c2-ac825f820a4a, 69547a8b-c4f0-4101-9ff6-2e010134c439, 266f77eb-7c00-4a27-a068-309d6ed35e0c, 35e09e04-9abf-4bc8-9430-c1dc339b65a3, 5ae6d0cf-3af2-4813-b8ad-1076d60528b5, a6cf4874-85fd-45df-bf6c-513b0093e726`
**Citation IDs:** `C3, C5, C10`

**Citation Excerpts:**
- `[C3]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.3, verified=True): "The dataset consists of 256 sensor readings, including the kinematic state of joints and wheels, accelerometers, LED and laser configurations for perception and communication."
- `[C5]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.4, verified=True): "ID Description Value of DPIT-301 (pressure sensor) increased, tank 401 level increases, tank 301 decreases MV-303 (valve actuator) closed, stage 3 stops MV-101 open, modified LIT-101 (level actuator) Value of DPIT-301 increased, MV-302 open, P-602 (pump actuator) open LIT-401 modified, P-402 open P-101 activated, LIT-301 is modified LIT-401 is modified..."
- `[C10]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.3, verified=True): "Specifically, 14000 time points are collected under nominal behavior, while 4244 time points are recorded under the effect of 3 different cyberphysical attacks: • LED, i.e., pseudo-random remote activation of LEDs; • Joints, i.e., remote control of joints;"

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.8, "completeness": 0.688571, "question_relevance": 0.708333, "expected_token_f1": 0.313725, "numeric_match_rate": 0.428571, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 5, "unsupported_claims": 2, "faithfulness_ratio": 0.714286}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 3, "citation_claim_support_rate": 0.571429}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-008 (methodology_identification • medium • answerable)

**Question:** How does Meli's online anomaly detection algorithm compute causal coefficients during execution and determine broken causal links?

**Expected Answer:** Assuming linear dependency, Meli learns nominal Pearson correlation coefficients c^n_{ij\tau} via PCMCI (keeping links above the mean). Online, at multiples of the subsampling interval ts, least squares estimates live coefficients c^{a,t}_{ij\tau} and raises an anomaly alarm when |c^{a,t}_{ij\tau} - c^n_{ij\tau}| exceeds the 2-norm normal-error threshold e_bar_{ij\tau}.

**Generated Answer (abstained=False):**

Direct Evidence:
- During the online phase, the algorithm collects Xa t over time and analyzes time series at multiples of the subsampling rate [C2, C3]. [C2, C3]
- For each variable Xj in Xa t, the algorithm computes Pearson coefficients between xj t and all lagged variables such that cn ijτ != 0, resulting in a matrix of coefficients Ca t = {cat ijτ} acquired via least squares approximation [C2, C3]. [C2, C3]
- The algorithm then compares Ca t against Cn by computing the error ||cat ijτ - cn ijτ|| [C3]. [C3]
- Whenever this error is greater than a predefined threshold e_bar, an anomaly alarm is raised, and the set of broken causal links is returned [C3]. [C3]
- The threshold e_bar is empirically chosen as e_bar = e_bar_ijτ for all j, i, τ, defined as the 2-norm of the errors observed in the normal dataset between normal causal coefficients and coefficients estimated via least squares approximation on the normal dataset [C3]. [C3]

Explanation:
During execution, Meli's online anomaly detection algorithm collects streaming anomalous time series data (Xa t) at multiples of the subsampling rate [C2, C3]. For each variable, it computes Pearson correlation coefficients via least squares approximation with respect to its lagged causal parents identified in the normal model (where cn ijτ != 0), generating a new coefficient matrix Ca t = {cat ijτ} [C2, C3]. To determine if a causal link is broken, the algorithm measures the absolute discrepancy between the online coefficients (cat ijτ) and the nominal normal coefficients (cn ijτ) [C3]. If this error exceeds a predefined threshold (e_bar) estimated from normal dataset baseline errors, an alarm is raised and the corresponding causal link is marked as broken [C3].

**Source Document Titles:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `ed08dd0d-9ef1-4e5b-939e-8ec8c9d5a0e8, 13a2b8d5-cd7a-4a76-831f-58dfa130b890, 736b1fe6-909b-4db4-9efc-20b49ba3de8f, c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9, 2ae22ce3-a79e-4b9c-a29d-9db5053305a8, df08b211-328c-4123-af35-c921bf8b96fd, f59e54e5-d07f-4380-bde6-295c7a9d0e09, 515c32de-cd1d-4180-b532-ccb8b84707ef, c1b33c44-b592-4044-a217-d5988ae23cf7, ae9b21ff-4a0d-4292-a8c2-ac825f820a4a`
**Citation IDs:** `C2, C3`

**Citation Excerpts:**
- `[C2]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.2, verified=True): "More specifically, 1We use the implementation of PCMCI available at Algorithm 1 Causal discovery for OUAD 1: Input: Xn, ̄e 2: Output: Broken links L 3: ts = 10 max Γ % Sampling at 5× Nyquist frequency 4: Xn = SUBSAMPLE(Xn, ts) 5: % Remove nearly constant time series from the dataset 6: for Xj ∈Xn do 7: if MEAN(Xj) < 0.01 ⋅STD(Xj) then 8: Xn.REMOVE(Xj)..."
- `[C3]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.3, verified=True): "Analyzing each time series Xj ∈Xa t , from M its causal connections to other variables should be represented as: xj t = N ∑ i=1 τmax ∑ τ=1 cn ijτxi t−τ We then compute Pearson coefficients between xj t and all lagged variables such that cn ijτ ≠0 (Lines 20-27)."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.605263, "completeness": 0.723684, "question_relevance": 0.8, "expected_token_f1": 0.238298, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 9, "supported_claims": 9, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 0.666667, "citation_doc_coverage": 1.0, "supported_citation_claims": 7, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.777778}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-009 (numerical_result • medium • answerable)

**Question:** According to Meli (2024) Table II, what Precision, Recall, and F1-score percentages did the proposed causal discovery method achieve on SWaT and Pepper, and what online per-iteration execution time is reported?

**Expected Answer:** In Table II, the proposed method achieved 100% Precision, 100% Recall, and 100% F1 on SWaT, and 66% Precision, 92% Recall, and 77% F1 on Pepper. The reported average and standard deviation of the computational time per online Algorithm 1 iteration (Lines 17-30) is 1 ± 4 ms.

**Generated Answer (abstained=False):**

Direct Evidence:
- On the SWAT dataset, the proposed methodology (Ours) achieved 100% Precision, 100% Recall, and a 100% F1-score. [C2]
- On the Pepper dataset, the proposed methodology (Ours) achieved 66% Precision, 92% Recall, and a 77% F1-score. [C2]
- The average and standard deviation of the computational time required by Algorithm 1 at each online iteration (Lines 17-30) is 1 ± 4 ms. [C4]

Explanation:
According to Table II in Meli (2024), the proposed causal discovery approach achieves 100% across Precision, Recall, and F1-score on the SWAT dataset, and 66% Precision, 92% Recall, and 77% F1-score on the Pepper dataset [C2]. Additionally, the average and standard deviation of the computational time required by Algorithm 1 at each online iteration is reported as 1 ± 4 ms [C4].

**Source Document Titles:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `35e09e04-9abf-4bc8-9430-c1dc339b65a3, 266f77eb-7c00-4a27-a068-309d6ed35e0c, 2ae22ce3-a79e-4b9c-a29d-9db5053305a8, ed08dd0d-9ef1-4e5b-939e-8ec8c9d5a0e8, ae9b21ff-4a0d-4292-a8c2-ac825f820a4a, c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9, 69547a8b-c4f0-4101-9ff6-2e010134c439, 08832f52-8061-45b7-a357-1a610acd4450, 773eb532-cc04-47f7-948a-950c238f27c6, f5c9fb21-7728-481f-9eb0-047bc1fca50b`
**Citation IDs:** `C2, C4`

**Citation Excerpts:**
- `[C2]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.4, verified=True): "SWAT Pepper Pr Rec F1 Pr Rec F1 Ours RNN TCN TCE represent process variables and arrow links denote directed connections from causal parents to effects (temporal delays τ’s are omitted for the ease of visualization)."
- `[C4]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.5, verified=True): "The average and standard deviation of the computational time required by Algorithm 1 at each online iteration (Lines 17-30) is 1 ± 4 ms."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.931034, "completeness": 0.951724, "question_relevance": 0.730769, "expected_token_f1": 0.537815, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 5, "supported_claims": 4, "unsupported_claims": 1, "faithfulness_ratio": 0.8}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.8}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-010 (limitations • medium • answerable)

**Question:** Why does Meli (2024) exclude SWaT attacks lasting less than ~3 minutes, and what specific directions for future work are identified regarding causal model complexity and alarm-threshold sensitivity?

**Expected Answer:** As outlined in Algorithm 1 (Lines 3-4), the method preliminarily filters time series via subsampling according to their main frequency components, yielding an adequate SWaT sampling interval of ~3 minutes; therefore, only attacks lasting longer than this interval are evaluated. For future work, the authors plan to investigate more complex (e.g., non-linear or nonanalytical) causal structures and perform extended hyperparameter analysis on the alarm threshold e_bar.

**Generated Answer (abstained=True):**

[ABSTAINED] The retrieved evidence for Meli (2024) does not mention any exclusion of SWaT attacks lasting less than ~3 minutes, nor does it discuss alarm-threshold sensitivity or causal model complexity directions matching that description.

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection
**Retrieved Chunk IDs:** `8880c18d-60e3-48b8-8c26-bb4dc0c11ee3, 8ed87a6c-1aa1-474a-b934-c5951ce91f91, 2ae22ce3-a79e-4b9c-a29d-9db5053305a8, 266f77eb-7c00-4a27-a068-309d6ed35e0c, b0a8b3c4-7cd3-4a25-8d02-d248e2fb5e57, f1e72feb-bfda-416f-8486-d475944167dc, 1c3f05ca-287a-4220-9ee0-02090f2087bf, c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9, 8bf1c54e-f915-4514-ad61-126425f8c69c, ae9b21ff-4a0d-4292-a8c2-ac825f820a4a`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.0, "completeness": 0.0, "question_relevance": 0.0, "expected_token_f1": 0.0, "numeric_match_rate": 0.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": false, "abstained": true, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": true}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-011 (factual • easy • answerable)

**Question:** Why did Pinto et al. (2024) deliberately retain zero/low-variance features and highly correlated variables (such as P501 and UV401) in SWaT preprocessing?

**Expected Answer:** From a cybersecurity perspective, any physical sensor or actuator—even low-variance, distribution-shifted, or 99.99%-correlated features like P501 and UV401—can become a distinct attack surface and therefore must not be excluded.

**Generated Answer (abstained=False):**

Direct Evidence:
- Although a common practice is to eliminate features with zero or low variance in the training set, this work chooses to retain them because from a cybersecurity perspective, all features can potentially become attack surfaces. [C2]
- The system should learn the normal behavior of all features, even if they remain constant. [C2]
- Highly correlated features like P501 and UV401 (which have a 99.99% correlation) were retained because eliminating one of these features is not feasible since both can become attack surfaces. [C8]

Explanation:
From a cybersecurity perspective, zero/low-variance features and highly correlated variables (such as P501 and UV401, which share a 99.99% correlation) were retained because any feature can potentially serve as an attack surface [C2, C8]. Therefore, rather than discarding them, the system needs to learn their normal behavior, and eliminating them is considered infeasible since both can be exploited [C2, C8].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `c89627b1-02d8-414c-8e7f-9f17a451c931, 1cc332c8-23d7-4337-af14-2329c3f84b4b, 784d24c1-60bb-4445-8242-187d513760c7, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, e097474f-ce5a-4e67-a7c3-ede8e0361a74, d2e94857-8295-40cc-baf1-c2a487c281d9, 8a2f3742-b093-49e4-85bc-8bc981f616a4, 5ee267d4-256f-4348-b98d-35a103f99068, 88aaeb68-555c-450f-9c08-5c21d99e99da, 16cde9fb-ded3-4197-bd5b-27edb9eafd4d`
**Citation IDs:** `C2, C8`

**Citation Excerpts:**
- `[C2]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.7, verified=True): "Although a common practice is to eliminate features with zero or low variance in the training set, this work chooses to retain them. From a cybersecurity perspective, all features can potentially become attack surfaces. Therefore, the system should learn their normal behavior, even if it remains constant."
- `[C8]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.16, verified=True): "This included categorical features, those with low variance, differing distributions between training and test datasets, and highly correlated features like P501 and UV401, which have a 99.99% correlation. Such correlations are logical in Industrial Control Systems (ICS), where sensor and actuator functionalities are often interdependent."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.689655, "completeness": 0.782759, "question_relevance": 0.6, "expected_token_f1": 0.308824, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 5, "supported_claims": 5, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 3, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.6}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-012 (dataset_identification • easy • answerable)

**Question:** Which ten benchmark datasets did Pinto et al. (2024) list and consider during dataset screening prior to selecting SWaT for experimental evaluation?

**Expected Answer:** Pinto et al. (2024) listed and considered ten candidate datasets before selecting SWaT for experimental evaluation: NGIDS-DS, TON IoT, MQTT-IOT-IDS, X-IIoTID, Edge-IIoTset, NF-UQ-NIDS-v2, MedBIoT, SWaT, WADI, and HAI Security Dataset.

**Generated Answer (abstained=False):**

Direct Evidence:
- Analysis and evaluations were conducted on a total of ten datasets, which were NGIDS-DS, TON IoT, MQTT-IoT-IDS, X-IIoTID, Edge-IIoTset, NF-UQ-NIDS-v2, MedBIoT, SWAT, WADI, and the HAI Security Dataset. [C1]

Explanation:
Pinto et al. (2024) evaluated and analyzed a total of ten datasets prior to selecting the SWaT dataset [C1]. These ten datasets are NGIDS-DS, TON IoT, MQTT-IoT-IDS, X-IIoTID, Edge-IIoTset, NF-UQ-NIDS-v2, MedBIoT, SWAT, WADI, and the HAI Security Dataset [C1].

**Source Document Titles:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable correlation-based anomaly detection for Industrial Control Systems, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `1c3f05ca-287a-4220-9ee0-02090f2087bf, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, c89627b1-02d8-414c-8e7f-9f17a451c931, 9669c420-c210-46e0-94ac-90d88d5b69e2, 8ed87a6c-1aa1-474a-b934-c5951ce91f91, 8a2f3742-b093-49e4-85bc-8bc981f616a4, ef2b87c3-a2ec-4c32-beb9-0303023d35ab, 12b6259c-e2f0-4a8d-aaef-d045c021ce53, 784d24c1-60bb-4445-8242-187d513760c7, dc822033-247c-4ebd-a616-e6b801f1bf24`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.5, verified=True): "The evaluated datasets were as follows: NGIDS-DS [20], TON IoT [21], MQTT-IOT-IDS [22], X-IIoTID [23], Edge-IIoTset [24], NF-UQ-NIDS-v2 [25], MedBIoT [26], SWAT [27], WADI,1 HAI Security Dataset [28]."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.837838, "completeness": 0.886486, "question_relevance": 0.555556, "expected_token_f1": 0.6, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 4, "supported_claims": 4, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 3, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.75}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-013 (methodology_identification • medium • answerable)

**Question:** How does Pinto et al. (2024) describe combining original, Rolling Window Statistics (RWSF), and time-shifted features to build the stated 115-feature dataset?

**Expected Answer:** The authors describe combining 51 original features, 40 Rolling Window Statistics Features (mean, median, std, max, min over a 120s window), and 15 time-shifted features (lags of 10, 20, and 30s) into a stated total dataset of 115 features. Source arithmetic inconsistency preserved: 51 + 40 + 15 equals 106 rather than 115, and the paper does not identify the remaining nine features.

**Generated Answer (abstained=False):**

Direct Evidence:
- Two different sets were created: first, original features underwent preprocessing, and second, numerical features (25 sensors) were analyzed to identify seasonal features using autocorrelation, which served as the basis for creating Rolling Window Statistics Features (RWSF) and Time-shifted Features (TF). [C1]
- The second dataset comprises a total of 115 features, with 51 being original features, 40 being RWSF extracted with windows of 120 s, and 15 being TF using lags of 10, 20, and 30 s. [C1]
- Rolling Window Statistics Features (RWSF) provide a smoothed representation of the data and noise reduction by calculating the mean, median, standard deviation, maximum, and minimum values. [C1, C4]
- Time-shifted Features (TF) are created by applying lags of 10, 20, and 30 s to capture temporal dependencies and trends in time-series data. [C1, C4]

Explanation:
According to Pinto et al. (2024), the 115-feature dataset is constructed by combining preprocessed original features with features derived from the analysis of 25 numerical sensor features [C1, C4]. Specifically, seasonal features are identified using autocorrelation to build Rolling Window Statistics Features (RWSF) and Time-shifted Features (TF) [C1, C4]. The final set consists of 51 original features, 40 RWSF features extracted with 120-second windows (calculating mean, median, standard deviation, maximum, and minimum to smooth data and reduce noise), and 15 TF features using time lags of 10, 20, and 30 seconds to capture temporal dependencies [C1, C4].

**Source Document Titles:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable correlation-based anomaly detection for Industrial Control Systems, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `1cc332c8-23d7-4337-af14-2329c3f84b4b, 0e7d94ff-8abf-482b-a0cd-826799663125, d221e9cd-8373-4c64-b6ef-5d427d6968e1, 146d5776-ce27-4f62-9572-07f71e8cd18a, b7724eb5-0a8e-473c-abac-1534ea5ee5ad, ebca26dc-58ff-42f5-994a-4f127e3239d9, c89627b1-02d8-414c-8e7f-9f17a451c931, 0dfef372-6d73-4bea-b051-b7bbf280fb11, f1e72feb-bfda-416f-8486-d475944167dc, ef2b87c3-a2ec-4c32-beb9-0303023d35ab`
**Citation IDs:** `C1, C4`

**Citation Excerpts:**
- `[C1]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.7, verified=True): "These seasonal features served as the basis for creating: (1) Rolling Window Statistics Features (RWSF)—mean, median, standard deviation, maximum and minimum values—for smoothed representation of the data and noise reduction, and (2) Time-shifted Features (TF) to capture temporal dependencies and trends in time-series data."
- `[C4]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.14, verified=True): "Numerical Features Analysis: - Identify seasonal features using autocorrelation for the 25 sensor numerical features - Create Rolling Window Statistics Features (RWSF) to smooth data and reduce noise by calculating mean, median, standard deviation, maximum, and minimum values with a window of 120 s - Create Time-shifted Features (TF) to capture temporal..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.488372, "completeness": 0.599003, "question_relevance": 0.826087, "expected_token_f1": 0.266667, "numeric_match_rate": 0.857143, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 8, "supported_claims": 8, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 4, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.5, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 3, "unsupported_citation_claims": 5, "citation_claim_support_rate": 0.375}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-014 (numerical_result • medium • answerable)

**Question:** In Pinto et al. (2024) Table 4, what AUC, Precision, Recall, and F1-score did VAE-LSTM (115) achieve?

**Expected Answer:** In Table 4 (p. 13), VAE-LSTM (115) achieved AUC 0.87, Precision 0.70, Recall 0.78, and F1-score 0.74 (True Positives: 40,490; True Negatives: 373,566; False Positives: 17,034; False Negatives: 11,403).

**Generated Answer (abstained=False):**

Direct Evidence:
- In Table 4 of the evaluated unsupervised models, the VAE-LSTM (115) model achieved an AUC of 0.87, Precision of 0.70, Recall of 0.78, and F1 score of 0.74. [C1]

Explanation:
According to Table 4 in Pinto et al. (2024), the VAE-LSTM model trained on 115 features achieved an AUC of 0.87, a precision of 0.70, a recall of 0.78, and an F1 score of 0.74 [C1].

**Source Document Titles:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `d221e9cd-8373-4c64-b6ef-5d427d6968e1, d5e225ae-6247-4bf3-949a-9dac4c0a069b, 0b841468-7073-477f-bf13-3c25541275fc, 146d5776-ce27-4f62-9572-07f71e8cd18a, 1579a584-7b6f-4e33-aaaa-e5f2b46ac8d0, 9d9ee725-f7e4-49f3-810b-400aed7fcb52, 9143621f-7c17-403b-8d47-a9b39964e5da, 5aa45f0e-8163-41bd-89db-00537b8a6042, f5c9fb21-7728-481f-9eb0-047bc1fca50b, a0121af9-bebb-457f-a9e4-6de9c479ca88`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.13, verified=True): "The high-level procedure is explained in the following pseudo-code: Table 4 Evaluation of unsupervised models Test shape: 442,543 Model AUC True positives True negatives False positives False negatives Precision Recall F1 score IF 0.82 36,287 369,406 21,244 15,606 0.63 0.69 0.66 LOF 0.83 35,401 381,796 8854 16,492 0.79 0.68 0.73 OCSVM 0.72 27,136..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.575758, "completeness": 0.566667, "question_relevance": 0.823529, "expected_token_f1": 0.436782, "numeric_match_rate": 0.545455, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 3, "supported_claims": 3, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 1, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.333333}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-015 (limitations • medium • answerable)

**Question:** What limitations does Pinto et al. (2024) note regarding official SWaT attack labels and relying solely on physical sensor data?

**Expected Answer:** Official SWaT labels only mark attack start/end timestamps rather than delayed physical onset or post-attack stabilization periods (such as scenario 6 taking 2 hours to show physical impact). In addition, relying solely on physical sensor/actuator data misses network-only threats like DDoS or malware communications, motivating future multimodal fusion.

**Generated Answer (abstained=False):**

Direct Evidence:
- Pinto et al. (2024) note that relying solely on anomaly detection based on physical system data is not sufficient and that it is crucial to incorporate network information for a holistic view of security. [C1]
- The authors state that the label information obtained from SWaT developers is inaccurate because the labeling was based strictly on the time developers started the attack until the time they stopped it, while the actual physical sensor or post-attack effects can vary. [C3, C4]
- Pinto et al. note that evaluating results based on measures like F1-score, recall, or precision may not be entirely accurate because these metrics depend on the accuracy of the labels used. [C3]

Explanation:
Pinto et al. (2024) point out two major limitations regarding the SWaT dataset and methodology: First, they highlight that relying exclusively on physical system data (sensors and actuators) is insufficient for comprehensive security, as incorporating network traffic information is critical to detecting both physical and digital threats [C1]. Second, they state that the official SWaT attack labels are inaccurate because they merely reflect the start and stop times determined by the developers, rather than accounting for varying physical impacts, post-attack cascading effects, or stabilization times [C3, C4]. Consequently, evaluating models using standard metrics like F1-score, recall, or precision can be inaccurate since those metrics rely heavily on flawed ground-truth labels [C3].

**Source Document Titles:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `f1e72feb-bfda-416f-8486-d475944167dc, ec0d7b69-b956-40dc-96fe-51eb4b1ffc57, 0b841468-7073-477f-bf13-3c25541275fc, 60f95f92-e12f-4ee2-b16a-0ff34c34bcda, 8ed87a6c-1aa1-474a-b934-c5951ce91f91, 784d24c1-60bb-4445-8242-187d513760c7, 9669c420-c210-46e0-94ac-90d88d5b69e2, 92c3767d-ca98-47a2-836a-e8622759b276, 1c3f05ca-287a-4220-9ee0-02090f2087bf, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a`
**Citation IDs:** `C1, C3, C4`

**Citation Excerpts:**
- `[C1]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.17, verified=True): "International Journal of Computational Intelligence Systems (2024) 17:236 Page 17 of 18 While the results demonstrate the promise of this approach, relying solely on anomaly detection based on physical system data is not sufficient. To gain a more holistic view of security, it is crucial to incorporate network information."
- `[C3]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.16, verified=True): "Thus, evaluating the results based on measures like F1-score, recall, or precision may not be entirely accurate because these metrics depend on the accuracy of the labels used."
- `[C4]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.15, verified=True): "Additionally, our unsupervised anomaly detection approach does not allow the use of labels for training, and the label information obtained from SWAT developers is inaccurate; the labeling was based on the time in which developers started the attack until the time they stopped the attack. Nevertheless, the time when the physical sensor was Fig."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.428571, "completeness": 0.3, "question_relevance": 0.941176, "expected_token_f1": 0.198113, "numeric_match_rate": 0.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 7, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.333333, "citation_chunk_coverage": 0.5, "citation_doc_coverage": 1.0, "supported_citation_claims": 5, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.714286}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-016 (factual • easy • answerable)

**Question:** In Siddique et al.'s (2025) GAN-LSTM IDS, how does the generator synthesize minority-class attack samples and how does integrating LSTM strengthen temporal modeling?

**Expected Answer:** According to Section 3.3, the generator receives random noise vectors during training and generates synthetic data samples mimicking the distribution of minority (rare) attack classes. Integrating LSTM within the GAN framework allows the generator to leverage LSTM's temporal learning capabilities to synthesize realistic attack sequences.

**Generated Answer (abstained=False):**

Direct Evidence:
- The generator receives random noise vectors as input and generates synthetic data samples mimicking the distribution of minority attack classes. [C1]
- The discriminator provides feedback to the generator on how closely its outputs resemble actual rare instances, allowing the generator to progressively refine its ability to produce realistic samples capturing temporal dynamics and statistical properties. [C1]
- The LSTM component within the generator models sequential dependencies to generate attack sequences that are temporally coherent and contextually relevant. [C1]
- LSTM networks were chosen for their ability to capture long-range temporal dependencies inherent in multivariate time-series data generated by CPS environments, providing a nuanced and dynamic understanding of data flows compared to CNNs or basic RNNs. [C2]
- Within the GAN-LSTM framework, the generator leverages LSTM's temporal learning capabilities to synthesize realistic attack sequences, while an LSTM-based discriminator becomes more proficient at distinguishing true attacks from generated ones. [C2]

Explanation:
In Siddique et al.'s (2025) GAN-LSTM intrusion detection system, the generator synthesizes minority-class attack samples by taking random noise vectors from a latent space as input and producing synthetic data that mimics the distribution of underrepresented attack classes [C1]. During training, the discriminator evaluates these generated samples against real instances and provides feedback, guiding the generator to refine its output and capture the statistical and temporal properties of rare attacks [C1]. 

Integrating LSTM strengthens temporal modeling because LSTM networks use memory cells and gates to overcome traditional RNN limitations (such as vanishing and exploding gradients), enabling them to capture long-range temporal dependencies in multivariate time-series CPS data [C2, C9]. This allows the generator to create temporally coherent and contextually relevant attack sequences, while also improving the discriminator's sensitivity to temporal anomalies that static or non-sequential models often miss [C1, C2].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `6751b133-8982-4ff6-a6b5-efdfaeb6316b, 13cfda07-4d4a-416f-b0c2-d2d6b083f2ce, ca2c4011-c629-4dcf-bdaa-0d46a18ba840, d0779a5f-1beb-4615-ad0b-0a2edf8b5758, b57d37ec-68d4-45bc-a693-9bafacf4f846, ebca26dc-58ff-42f5-994a-4f127e3239d9, daaf0a8e-c308-4b01-bba5-c1fce908bf1e, d048d37e-53b0-45d6-b3fd-09eb09f78561, 1a92d0d2-786d-41f1-a0c7-79e66206cbdb, 93e0555f-5df4-40dd-9d36-3cdd32c1a758`
**Citation IDs:** `C1, C2`

**Citation Excerpts:**
- `[C1]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.7, verified=True): "During training, the generator receives random noise vectors as input and generates synthetic data samples that mimic the distribution of the mi nority (rare) attack classes."
- `[C2]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.8, verified=True): "Rationale / novelty behind selecting the GAN-LSTM architecture Specifically, LSTM networks were chosen due to their proven ability to capture long-range temporal dependencies, which are inherent in multivariate time-series data generated by CPS environments."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.878788, "completeness": 0.615152, "question_relevance": 0.857143, "expected_token_f1": 0.246154, "numeric_match_rate": 0.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 9, "supported_claims": 9, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 7, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.777778}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-017 (dataset_identification • easy • answerable)

**Question:** What feature counts, total instances, training/testing sample splits, and collection durations are reported for SWaT and WADI in Siddique et al. (2025)?

**Expected Answer:** SWaT spans 11 days (7 normal, 4 attacks) with 52 features and 946,720 total instances (496,801 training; 449,919 testing). WADI spans 16 days (14 normal, 2 attacks) with 129 features and 627,952 total instances (455,151 training; 172,801 testing).

**Generated Answer (abstained=False):**

Direct Evidence:
- For the SWaT dataset, Siddique et al. (2025) report 52 features, 946,720 total instances, a training set of 496,801 instances, and a testing set of 449,919 instances. [C1]
- For the WADI dataset, Siddique et al. (2025) report 129 features, 627,952 total instances, a training set of 455,151 instances, and a testing set of 172,801 instances. [C1]

Explanation:
According to the summary table provided in Siddique et al. (2025), the SWaT dataset contains 52 features, 946,720 total instances, 496,801 training instances, and 449,919 testing instances [C1]. The WADI dataset contains 129 features, 627,952 total instances, 455,151 training instances, and 172,801 testing instances [C1]. The retrieved text from Siddique et al. (2025) does not report collection durations for either dataset.

Conflicts/Gaps:
The retrieved text from Siddique et al. (2025) does not contain information regarding the collection durations for SWaT and WADI.

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `c89627b1-02d8-414c-8e7f-9f17a451c931, 773eb532-cc04-47f7-948a-950c238f27c6, 8a2f3742-b093-49e4-85bc-8bc981f616a4, a75a08de-b99d-4295-8717-a178c9cb8a12, 6c3b4bef-9e75-43a4-80a9-9f172c7457ea, 1c3f05ca-287a-4220-9ee0-02090f2087bf, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, e7e11998-d67f-4c8b-97c1-3585959421d9, b7724eb5-0a8e-473c-abac-1534ea5ee5ad, ca2c4011-c629-4dcf-bdaa-0d46a18ba840`
**Citation IDs:** `C1`

**Citation Excerpts:**
- `[C1]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.5, verified=True): "Dataset Features Total Instances Training Set Testing Set SWaT 946,720 496,801 449,919 WADI 627,952 455,151 172,801 M.S. Siddique et al. Franklin Open 11 (2025) 100281"

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.740741, "completeness": 0.689947, "question_relevance": 0.705882, "expected_token_f1": 0.376812, "numeric_match_rate": 0.571429, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 7, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 3, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 0.5, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 3, "citation_claim_support_rate": 0.571429}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-018 (methodology_identification • medium • answerable)

**Question:** How is Siddique et al.'s hybrid anomaly score (AD Loss) computed, and what key training parameters (sequence length, latent dimension, lambda, threshold tau) were used for SWaT and WADI?

**Expected Answer:** `AD Loss = lambda * Res(X) + (1 - lambda) * D(X)`, and BCE loss against 1 is compared to threshold `tau`. Both datasets used latent dimension 15, sequence length 30, batch size 500, 50 epochs, 3-layer generator LSTM (hidden 100), 1-layer discriminator LSTM (hidden 100), `lambda=0.1`, Adam `lr=1e-3`, with `tau=0.49` (SWaT) and `tau=0.65` (WADI).

**Generated Answer (abstained=False):**

Direct Evidence:
- The anomaly score is determined using a weighted combination of the reconstruction and discrimination losses. [C3]
- Reconstruction loss is calculated as the difference between real data X and the generated sample (Z): Res(X) = sum_{i=1}^n |X - G(Z)|. [C3]
- For the SWaT dataset, the parameters are: Latent Dimension = 15, Sequence of Length = 30, Hyperparameter lambda = 0.1, and Threshold tau = 0.49. [C1]
- For the WADI dataset, the parameters are: Latent Dimension = 15, Sequence of Length = 30, Hyperparameter lambda = 0.1, and Threshold tau = 0.65. [C1]

Explanation:
According to Siddique et al., the hybrid anomaly score is computed using a weighted combination of reconstruction loss and discrimination loss [C3]. The reconstruction loss measures how accurately the generator reproduces the input data and is calculated as the difference between the real data X and the generated sample Z: Res(X) = sum_{i=1}^n |X - G(Z)| [C3]. The discrimination loss evaluates how well the discriminator differentiates between normal and abnormal samples [C3]. The training and evaluation parameters for the SWaT and WADI datasets are identical for sequence length, latent dimension, and lambda: both use a latent dimension of 15, a sequence length of 30, and a hyperparameter lambda (\u03bb) of 0.1 [C1]. However, they differ in their anomaly detection thresholds (\u03c4), with SWaT using 0.49 and WADI using 0.65 [C1].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection
**Retrieved Chunk IDs:** `80a8e7d4-1705-4041-84f8-f796a0dc8714, 8a2f3742-b093-49e4-85bc-8bc981f616a4, 9aa8d47d-01ff-47dc-baf5-667bbf44916a, 6c3b4bef-9e75-43a4-80a9-9f172c7457ea, 21ae1c0c-d3db-4497-ae4b-e21a8f5ab8fe, c89627b1-02d8-414c-8e7f-9f17a451c931, fcb34f60-db97-4c6b-966c-56902dcc4a93, 773eb532-cc04-47f7-948a-950c238f27c6, a75a08de-b99d-4295-8717-a178c9cb8a12, b3ea86a6-8b55-422a-9878-7604b75f2b83`
**Citation IDs:** `C3, C1`

**Citation Excerpts:**
- `[C3]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.9, verified=True): "The reconstruction loss is calculated as the difference between real data X and the generated sample (Z): Res(X) = ∑ n i=1 | X −G(Z)| (12) Higher reconstruction loss suggests that a sample deviates signifi cantly from learned normal patterns, potentially indicating an anomaly."
- `[C1]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.9, verified=True): "Parameters SWaT WADI Latent Dimension Sequence of Length Batch Size Number of Epoch Generator LSTM hidden dimension Generator LSTM Layer Discriminator LSTM hidden dimension Discriminator LSTM Layer Generator Round discriminator Round Hyperparameter, λ 0.1 0.1 Threshold, τ 0.49 0.65 Learning Rate 10–3 10–3 Loss Function BCE BCE Optimizer Adam Adam M.S."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.512195, "completeness": 0.538537, "question_relevance": 0.869565, "expected_token_f1": 0.277778, "numeric_match_rate": 0.6, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 9, "supported_claims": 9, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.5, "citation_chunk_coverage": 0.5, "citation_doc_coverage": 1.0, "supported_citation_claims": 9, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-019 (numerical_result • medium • answerable)

**Question:** What Accuracy, Precision, Recall, and F1-score did GAN-LSTM achieve on SWaT and WADI in Table 7 / Table 8 of Siddique et al. (2025)?

**Expected Answer:** On SWaT, GAN-LSTM achieved Accuracy 0.87 (87%), Precision 0.93 (93%), Recall 0.99 (99%), and F1-Score 0.91 (91%). On WADI, it achieved Accuracy 0.91 (91%), Precision 0.97 (97%), Recall 0.75 (75%), and F1-Score 0.82 (82%).

**Generated Answer (abstained=False):**

Direct Evidence:
- On the SWaT dataset, the GAN-LSTM model achieved an accuracy of 0.87, precision of 0.93, recall of 0.99, and F1-score of 0.91. [C1, C6]
- On the WADI dataset, the GAN-LSTM model achieved an accuracy of 0.91, precision of 0.97, recall of 0.75, and F1-score of 0.82. [C1, C6]

Explanation:
According to Table 7 and Table 8 in the study by Siddique et al. (2025), the proposed GAN-LSTM intrusion detection model achieved the following performance metrics on the two datasets [C1, C6]: For the SWaT dataset, the accuracy is 0.87 (87.0%), precision is 0.93 (93.0%), recall is 0.99 (99.0%), and the F1-score is 0.91 (91.0%) [C1, C2, C6]. For the WADI dataset, the model achieved an accuracy of 0.91 (91.0%), precision of 0.97 (97.0%), recall of 0.75 (75.0%), and an F1-score of 0.82 (82.0%) [C1, C2, C6].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `a75a08de-b99d-4295-8717-a178c9cb8a12, 5aa45f0e-8163-41bd-89db-00537b8a6042, a0121af9-bebb-457f-a9e4-6de9c479ca88, 9d9ee725-f7e4-49f3-810b-400aed7fcb52, d0779a5f-1beb-4615-ad0b-0a2edf8b5758, 773eb532-cc04-47f7-948a-950c238f27c6, a8f2bacf-77c5-4e7f-be3e-826bfa084ee2, 63c248f1-1d68-430e-814b-e3d81e1cce85, ca2c4011-c629-4dcf-bdaa-0d46a18ba840, d048d37e-53b0-45d6-b3fd-09eb09f78561`
**Citation IDs:** `C1, C6`

**Citation Excerpts:**
- `[C1]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.14, verified=True): "Dataset Paper Accuracy Precision Recall F1-Score SWaT MAD-GAN [14] – 0.98 0.63 0.77 This Paper 0.87 0.93 0.99 0.91 WADI MAD-GAN [14] – 0.41 0.33 0.37 This Paper 0.91 0.97 0.75 0.82 M.S. Siddique et al. Franklin Open 11 (2025) 100281"
- `[C6]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.11, verified=True): "Dataset Accuracy Precision Recall F1-Score SWaT 0.87 0.93 0.99 0.91 WADI 0.91 0.97 0.75 0.82 Percentage Improvements +4.60 % +4.30 % −24.24 % −9.89 % Fig. 5. Histogram showing performance metrices for SWaT and WADI dataset. M.S. Siddique et al. Franklin Open 11 (2025) 100281"

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 1.0, "completeness": 0.85, "question_relevance": 0.888889, "expected_token_f1": 0.52439, "numeric_match_rate": 0.5, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 5, "supported_claims": 5, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 3, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 2, "unsupported_citation_claims": 3, "citation_claim_support_rate": 0.4}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-020 (limitations • medium • answerable)

**Question:** What five model limitations—covering lower WADI recall, static anomaly thresholding, computational complexity and training time, hyperparameter sensitivity including mode collapse, and potential overfitting to training data—does Siddique et al. (2025) identify in Section 5.2?

**Expected Answer:** In Section 5.2, Siddique et al. (2025) identify five model limitations: (1) lower recall in complex attack scenarios (75.0% in WADI vs. 99.0% in SWaT); (2) a fixed static anomaly detection threshold (tau) that works well on SWaT but is less effective on WADI due to overlapping anomaly scores; (3) high computational complexity and longer adversarial training times requiring significant processing power and memory; (4) heavy sensitivity to hyperparameter tuning (learning rates, batch size, epochs, and lambda), risking GAN mode collapse or poor LSTM convergence; and (5) potential overfitting to training data with uncertain generalization to unseen attack scenarios.

**Generated Answer (abstained=False):**

Direct Evidence:
- The model achieves high recall (99.0 %) in SWaT, but recall is lower (75.0 %) in WADI, indicating that some attacks remain undetected due to complex or subtle attack patterns [C3]. [C3]
- The model uses a static anomaly detection threshold (tau), which works well in SWaT but is less effective in WADI due to overlapping anomaly scores [C3]. [C3]
- The GAN-LSTM model is computationally intensive, requiring significant processing power and memory for training and leading to longer training times compared to traditional machine learning models [C3]. [C3]
- The performance of the model depends heavily on hyperparameter tuning (such as learning rate, batch size, epochs, and weight balancing factor), where suboptimal settings can cause issues like mode collapse in GANs or poor convergence in LSTMs [C3]. [C3]
- There is a risk of overfitting to specific dataset characteristics, meaning the model's generalization to unseen attack scenarios is uncertain and cross-validation with multiple CPS datasets is required [C3]. [C3]

Explanation:
Siddique et al. (2025) outline five primary limitations in Section 5.2 of their study regarding the GAN-LSTM intrusion detection model: (1) lower recall in WADI (75.0%) compared to SWaT (99.0%) because complex or subtle attack patterns are harder to distinguish from normal behavior [C3]; (2) the use of a fixed anomaly threshold (tau) that performs poorly on WADI due to overlapping anomaly score distributions [C3]; (3) high computational complexity and extended training time arising from the adversarial training steps of GANs [C3]; (4) high sensitivity to hyperparameter selection, which can trigger mode collapse or poor convergence [C3]; and (5) the risk of overfitting to the training data characteristics, limiting the model's generalization without cross-validation across multiple CPS datasets [C3].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `3fb8e28e-660b-4fc0-9db4-cf68fc73bddf, a75a08de-b99d-4295-8717-a178c9cb8a12, 8bf1c54e-f915-4514-ad61-126425f8c69c, 80a8e7d4-1705-4041-84f8-f796a0dc8714, b4ce1bc5-60d5-4ec4-a8a0-9aa164c7532c, 8a2f3742-b093-49e4-85bc-8bc981f616a4, a0121af9-bebb-457f-a9e4-6de9c479ca88, d5e225ae-6247-4bf3-949a-9dac4c0a069b, 773eb532-cc04-47f7-948a-950c238f27c6, 5ae6d0cf-3af2-4813-b8ad-1076d60528b5`
**Citation IDs:** `C3`

**Citation Excerpts:**
- `[C3]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.15, verified=True): "These limitations are outlined below: • Lower Recall in Complex Attack Scenarios: The model achieves high recall (99.0 %) in SWaT, but recall is lower (75.0 %) in WADI, indicating that some attacks remain undetected. Complex or subtle attack patterns in WADI make it harder for the model to distinguish anomalies from normal behavior."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.901408, "completeness": 0.930986, "question_relevance": 0.8, "expected_token_f1": 0.507353, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 7, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 1, "valid_citations_count": 1, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 5, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.714286}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-021 (factual • easy • answerable)

**Question:** How are the Latent Correlation Matrix (LCM) and Latent Correlation Vector (LCV) constructed from sliding windows in Birihanu & Lendák (2025)?

**Expected Answer:** Each window segmented via LSTM-AE produces an N x N pairwise Pearson/Spearman correlation matrix (LCM) across parameters; taking its strict upper triangle (excluding diagonal and redundant lower triangle) and flattening it yields the Latent Correlation Vector (LCV) for that window.

**Generated Answer (abstained=False):**

Direct Evidence:
- Pearson and Spearman correlations are used to construct the Latent Correlation Matrix (LCM) for each window of LSTM-AE, with each element r_i_j signifying the latent correlation between the i-th and j-th parameters. [C1]
- The LCM captures correlations between data points at different step sizes within a window, and once calculated, it is squeezed or flattened into Latent Correlation Vectors (LCVs), denoted as ri = {r_1_2, r_1_3, ..., r_N-1_N}. [C1]
- The LCVs are derived by utilizing the upper triangle of the correlation matrix (excluding redundant diagonal and lower portions) and flattening it into a vector. [C7]

Explanation:
In Birihanu & Lendák (2025), data is first segmented using sliding windows [C1, C4]. For each window of the LSTM-AE, Pearson and Spearman correlations are calculated to construct a Latent Correlation Matrix (LCM), where an element r_i_j represents the latent correlation between the i-th and j-th parameters [C1]. To form the Latent Correlation Vector (LCV), the LCM is squeezed or flattened—specifically by taking the upper triangle of the correlation matrix while excluding the redundant diagonal and lower portions—resulting in a vector of correlation values (ri) representing the local correlations for that specific time window [C1, C7].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `544a1ff1-ce39-4814-9a35-edbc3f756bc9, 0541997e-0747-4db4-974b-413001f6fef0, 10ae3a11-48b7-45ed-a2b0-a0f0b1bb7a0b, 446cb194-5256-4b23-b028-1be7f8655804, 6d7ff0e6-21a0-4a49-b7ac-29b5a1a0e3ce, 02c3a619-3f7e-407a-bde7-b79664344583, 4d067aca-80fd-4140-9e5c-7cf48f39899a, 12b6259c-e2f0-4a8d-aaef-d045c021ce53, 20b96ec4-2c42-4552-b632-6fc9afbfd0d9, 7a73de7c-4d99-4fa7-9a11-c94e6d11fe2f`
**Citation IDs:** `C1, C7`

**Citation Excerpts:**
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.4, verified=True): "M =   1 r12 r13 r14 r21 1 r23 r24 r31 r32 1 r34 r41 r42 r43   Once the LCM is calculated, it is squeezed into LCVs, denoted as ri = {r_1_2, r_1_3, ..., r_N −1_N}. Latent correlation vectors (LCVs) were used to measure correlations between different monitoring data series within a specific time frame."
- `[C7]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.8, verified=True): "We achieved this by utilizing the upper triangle of the correlation matrix (excluding redundant diagonal and lower portions) and flattening it into a vector called Latent Correlation Vectors (LCVs). This captured the essential correlation information within each window."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.793103, "completeness": 0.793103, "question_relevance": 0.846154, "expected_token_f1": 0.317073, "numeric_match_rate": null, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 6, "supported_claims": 6, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 0.666667, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.666667}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-022 (dataset_identification • easy • answerable)

**Question:** For the three ICS/IoT datasets evaluated by Birihanu & Lendák (2025), what dataset-description (Section 4.1) record/feature counts and experiment-specific (Experiments 1–3) sample/feature counts are reported separately for each dataset?

**Expected Answer:** Birihanu & Lendák (2025) report dataset-description (Section 4.1, p. 6) and experiment (Experiments 1–3, p. 7) counts separately without reconciling discrepancies: (1) SWaT — Section 4.1 reports 496,800 normal training records, 449,919 attack records, 946,719 combined records, and 53 features; Experiment 1 reports 495,000 samples and 53 features. (2) HIL-HAI — Section 4.1 reports both 51 features and 63 features alongside 995,404 combined HAI records; Experiment 2 reports 309,601 samples and 54 features. (3) IoT-Modbus — Section 4.1 reports 6 key features and 287,156 combined records; Experiment 3 reports 222,856 samples and 6 features.

**Generated Answer (abstained=False):**

Direct Evidence:
- The SWaT 2015 dataset contains 496,800 training records from normal operation, 449,919 records for attacks, and 53 features. [C3]
- Experiment 1 (SWaT dataset) utilized a dataset containing 495,000 samples with 53 features, segmented using non-overlapping sliding windows starting with a window size of 8 encompassing all 53 feature instances. [C8]
- The HIL-HAI dataset contains 51 features for each instance in version 1.0, and 63 features covering a 10-day training period and 5.5 days for testing. [C3]
- Experiment 2 (HIL-HAI dataset) utilized a dataset containing 309,601 samples, each with 54 features, starting with a window size of 8 encompassing 35 feature instances. [C8]
- Experiment 3 (IoT-Modbus dataset) utilized a dataset containing 222,856 samples with 6 features each, starting with a window size of 8 encompassing 4 feature instances within each window. [C2]

Explanation:
Based on Section 4.1 and Experiments 1 through 3 from Birihanu & Lendák (2025), the record/feature counts and experiment-specific configurations for the three datasets are reported as follows: 

1. SWaT Dataset: Section 4.1 notes that the 2015 SWaT dataset comprises 496,800 training records, 449,919 attack records, and 53 features [C3]. In Experiment 1, the dataset used contained 495,000 samples and 53 features, evaluated with sliding windows starting at size 8 encompassing all 53 features [C8].

2. HIL-HAI Dataset: Section 4.1 mentions that HIL-HAI 1.0 contains 51 features per instance, while another reference indicates 63 features covering a 10-day training and 5.5-day test period [C3]. In Experiment 2, the HIL-HAI dataset evaluated contained 309,601 samples with 54 features, with initial windows of size 8 covering 35 feature instances [C8].

3. IoT-Modbus Dataset: In Experiment 3, the IoT-Modbus dataset utilized contained 222,856 samples with 6 features, using an initial window size of 8 encompassing 4 feature instances [C2].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems, Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection
**Retrieved Chunk IDs:** `7a73de7c-4d99-4fa7-9a11-c94e6d11fe2f, 0dfef372-6d73-4bea-b051-b7bbf280fb11, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, 6e658f53-39a7-4f37-a2e3-9439a821e7dd, 1c3f05ca-287a-4220-9ee0-02090f2087bf, a30a3534-d6b4-42ee-981c-90e94f3277b0, 0541997e-0747-4db4-974b-413001f6fef0, b7724eb5-0a8e-473c-abac-1534ea5ee5ad, 30e47e7c-014d-41c0-bcc3-1201fd8595c8, 20b96ec4-2c42-4552-b632-6fc9afbfd0d9`
**Citation IDs:** `C3, C8, C2`

**Citation Excerpts:**
- `[C3]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.6, verified=True): "indicator.1 The 2015 A1 and A2 SWaT Dataset has 53 features, with 496,800 training records from normal operation and 449,919 records for attacks (Birihanu et al., 2022)."
- `[C8]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.7, verified=True): "Similar to the IOT-Modbus dataset, we initiated the experiment with a window size of 8, encompassing 35 feature instances."
- `[C2]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.7, verified=True): "4.5 Experiment 3 The experiment utilized the IOT-Modbus dataset, containing 222,856 samples with 6 features each. To segment the data for time-series analysis, we employed non-overlapping sliding windows. We explored various window sizes to determine the optimal configuration for anomaly detection performance."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.679245, "completeness": 0.712314, "question_relevance": 0.791667, "expected_token_f1": 0.35443, "numeric_match_rate": 0.789474, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 11, "supported_claims": 11, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 0.75, "citation_doc_coverage": 1.0, "supported_citation_claims": 8, "unsupported_citation_claims": 3, "citation_claim_support_rate": 0.727273}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-023 (methodology_identification • medium • answerable)

**Question:** In Birihanu & Lendák's (2025) MGD anomaly detection module, how do the alpha and epsilon thresholding methods classify windows, and why do the authors report preferring alpha?

**Expected Answer:** Under alpha thresholding, a window is classified as normal (label 0) when all LCV correlation values fall within MGD confidence bounds, and flagged as anomalous (label 1) otherwise. Epsilon thresholding uses a pre-built MGD model's probability-density / log-PDF values against an epsilon threshold. The authors report preferring alpha for greater effectiveness and interpretability, noting it directly reflects confidence levels for data uncertainty.

**Generated Answer (abstained=False):**

Direct Evidence:
- When using the Alpha Threshold, if all LCV correlation values are within the confidence bounds, the window is classified as normal (label 0), and otherwise it is flagged as anomalous (label 1). [C1]
- When using the Epsilon Threshold, the method utilizes a pre-built MGD model to calculate the log probability density function of the extracted window data, taking the window, the distribution model, and the best epsilon value as inputs to provide predictions for anomaly presence based on log probability distribution function (PDF) values and the epsilon threshold. [C1]
- The authors' experiments demonstrated that alpha is more effective because, for confidence intervals in MGDs, alpha directly reflects the confidence level, providing a clear understanding of data uncertainty, whereas epsilon offers a more robust and interpretable framework. [C2, C3]

Explanation:
In the anomaly detection module utilizing the Multivariate Gaussian Distribution (MGD), two thresholds are implemented: alpha ($\alpha$) and epsilon ($\epsilon$) [C2]. The alpha threshold classifies a window as normal (label 0) if all Latent Correlation Vector (LCV) correlation values fall within the confidence bounds, and flags it as anomalous (label 1) otherwise [C1]. The epsilon threshold calculates the log probability density function of the extracted window data using a pre-built MGD model and the best epsilon value to predict anomalies based on log PDF values and the threshold [C1]. The authors report a preference for the alpha threshold because it directly reflects the confidence level within MGD confidence intervals, providing a clear understanding of data uncertainty and a more robust, interpretable framework compared to epsilon [C2, C3].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `02c3a619-3f7e-407a-bde7-b79664344583, ccb19608-f736-40f4-8c3a-840dcfc45768, 20b96ec4-2c42-4552-b632-6fc9afbfd0d9, 751551f7-180c-4421-aa39-c60c4b97f793, 0541997e-0747-4db4-974b-413001f6fef0, 0ebdec4b-504a-4d5f-a865-62e4180187b0, 7c5dc97a-4c37-4d67-971c-6bb4dd851cb3, cdec7a76-6034-4f76-afcd-5353998b199c, f38431cb-73f2-4a99-b502-5d0a5fdc1dab, 10ae3a11-48b7-45ed-a2b0-a0f0b1bb7a0b`
**Citation IDs:** `C1, C2, C3`

**Citation Excerpts:**
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.5, verified=True): "It takes the window, the distribution model, and the best epsilon value as inputs to provide predictions for anomaly presence based on log probability distribution function (PDF) values and the epsilon threshold. Algorithm 1 shows a procedure for generating data samples that follow and used by a MGD in the form of different window size."
- `[C2]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.8, verified=True): "Our experiments demonstrated that alpha is more effective."
- `[C3]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.9, verified=True): "MGDs, alpha directly reflects the confidence level, providing a clear understanding of data uncertainty. While epsilon might be suitable in specific cases, alpha offers a more robust and interpretable framework. The resulting anomaly score is represented by either a single LCV or a number of LCVs, with 0 indicating normal and 1 signifying an anomaly."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.733333, "completeness": 0.813333, "question_relevance": 0.444444, "expected_token_f1": 0.348214, "numeric_match_rate": 1.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 7, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 6, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.857143}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-024 (numerical_result • medium • answerable)

**Question:** In Birihanu & Lendák (2025) Table 1 (page 8), what Precision, Recall, F1, and AUC metrics are reported at window W=128 for SWaT and window W=256 for HIL-HAI and IoT-Modbus, and what highest AUC value and window size are displayed for HIL-HAI?

**Expected Answer:** Table 1 (p. 8) reports: SWaT at W=128 — Precision 0.96, Recall 0.78, F1 0.84, AUC 0.78; HIL-HAI at W=256 — Precision 0.96, Recall 0.77, F1 0.87, AUC 0.58; HIL-HAI highest displayed AUC — 0.76 at W=512 (Precision 0.79, Recall 0.72, F1 0.75); IoT-Modbus at W=256 — Precision 0.52, Recall 0.58, F1 0.53, AUC 0.57.

**Generated Answer (abstained=False):**

Direct Evidence:
- For the SWaT dataset at window size 128, the reported metrics in Table 1 are: Precision 0.96, Recall 0.78, F1-score 0.84, and AUC 0.78. [C1]
- For the HIL-HAI dataset at window size 256, the reported metrics in Table 1 are: Precision 0.96, Recall 0.77, F1-score 0.87, and AUC 0.58. [C1]
- For the IoT_Modbus dataset at window size 256, the reported metrics in Table 1 are: Precision 0.52, Recall 0.58, F1-score 0.53, and AUC 0.57. [C1]
- For HIL-HAI, a window size of 256 yielded the best results in the second experiment (referring to HIL-HAI 20.7 AUC/performance). [C1, C2]

Explanation:
Based on Table 1 from Birihanu & Lendák (2025) [C1], the metrics for SWaT at window W=128 are Precision 0.96, Recall 0.78, F1-score 0.84, and AUC 0.78. For HIL-HAI at window W=256, the metrics are Precision 0.96, Recall 0.77, F1-score 0.87, and AUC 0.58 [C1]. For IoT_Modbus at window W=256, the metrics are Precision 0.52, Recall 0.58, F1-score 0.53, and AUC 0.57 [C1]. Furthermore, for the second experiment (HIL-HAI 20.7), the best results for AUC were yielded using a window size of 256 [C2], where the AUC score in Table 1 is 0.58 [C1].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection
**Retrieved Chunk IDs:** `a30a3534-d6b4-42ee-981c-90e94f3277b0, 20b96ec4-2c42-4552-b632-6fc9afbfd0d9, 0dfef372-6d73-4bea-b051-b7bbf280fb11, b7724eb5-0a8e-473c-abac-1534ea5ee5ad, f5c9fb21-7728-481f-9eb0-047bc1fca50b, 4d067aca-80fd-4140-9e5c-7cf48f39899a, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, 773eb532-cc04-47f7-948a-950c238f27c6, f38431cb-73f2-4a99-b502-5d0a5fdc1dab, 92c3767d-ca98-47a2-836a-e8622759b276`
**Citation IDs:** `C1, C2`

**Citation Excerpts:**
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.8, verified=True): "Data set Window size Precision Recall F1- score AUC SWat 2015 0.54 0.50 0.11 0.50 0.51 0.50 0.12 0.50 0.64 0.68 0.65 0.69 0.93 0.78 0.83 0.77 0.96 0.78 0.84 0.78 0.96 0.77 0.83 0.76 0.94 0.75 0.81 0.75 HIL-HAI 20.7 0.53 0.57 0.53 0.56 0.53 0.59 0.54 0.60 0.54 0.57 0.55 0.58 0.57 0.60 0.58 0.60 0.61 0.64 0.62 0.63 0.96 0.77 0.87 0.58 0.79 0.72 0.75 0.76..."
- `[C2]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.9, verified=True): "Window sizes 128, 256, and 512 outperformed others in terms of precision, recall, and F1-score for SWaT2015, HIL-HAI 20.7, and IoT Modbus datasets, respectively. To evaluate the performance of the proposed method we also used the Area Under the Curve (AUC) metric. The higher AUC score indicates better performance, which ranges from 0 to 14."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.704545, "completeness": 0.693182, "question_relevance": 0.8, "expected_token_f1": 0.445378, "numeric_match_rate": 0.666667, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 8, "supported_claims": 8, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.5, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 7, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.875}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-025 (limitations • medium • answerable)

**Question:** What limitations regarding MGD Gaussian assumptions, offline batch processing, and testbed domain validation does Birihanu & Lendák (2025) report?

**Expected Answer:** The method achieves lower recall/F1 than OC-SVM and IF due to its MGD Gaussian assumption, operates only offline on batch data (missing point anomalies without multi-variable correlation shifts), and lacked validation from testbed domain engineers.

**Generated Answer (abstained=False):**

Direct Evidence:
- The proposed method based on the Multivariate Gaussian Distribution (MGD) shows lower recall and F1 scores than One-Class SVM (OC-SVM) and Isolation Forest (IF) due to its reliance on Gaussian assumptions. [C6]
- The anomaly detection analysis is designed for offline applications and operates on batch data to identify features responsible for anomalies in the ICS testbed. [C1]
- Future research could involve using real-time data streams from real-world scenarios to assess the significance of root cause identification in practical settings and to evaluate the robustness and generalization ability of the proposed model in a streaming data environment. [C1]
- In this study, the authors were unable to further validate the suggestions for the proposed model from the end users and domain engineers directly involved in testbed development. [C8]

Explanation:
Birihanu & Lendák (2025) report that their Multivariate Gaussian Distribution (MGD) method suffers from lower recall and F1 scores compared to other algorithms (such as OC-SVM and IF) because of its reliance on strict Gaussian assumptions [C6]. Regarding its operational scope, the analysis is designed for offline applications operating on batch data rather than real-time streaming environments [C1]. Finally, concerning testbed domain validation, the authors acknowledge a limitation in that they were unable to directly validate the model's suggestions with the end users and domain engineers who were involved in developing the testbed [C8].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `751551f7-180c-4421-aa39-c60c4b97f793, f38431cb-73f2-4a99-b502-5d0a5fdc1dab, 0541997e-0747-4db4-974b-413001f6fef0, 02c3a619-3f7e-407a-bde7-b79664344583, 10ae3a11-48b7-45ed-a2b0-a0f0b1bb7a0b, 65644947-8a94-4237-a8ca-46c7b5492afb, 1639a62f-fce1-4698-aa33-7dff40f3f7ff, 7c5dc97a-4c37-4d67-971c-6bb4dd851cb3, b4ce1bc5-60d5-4ec4-a8a0-9aa164c7532c, 5ae6d0cf-3af2-4813-b8ad-1076d60528b5`
**Citation IDs:** `C6, C1, C8`

**Citation Excerpts:**
- `[C6]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.11, verified=True): "In addition, our proposed method, based on the Multivariate Gaussian Distribution, shows lower recall and F1 scores than One-Class SVM (OC-SVM) and Isolation Forest (IF) due to its reliance on Gaussian assumptions. In contrast, OC-SVM and IF are more flexible and robust, effectively handling diverse data patterns."
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.12, verified=True): "Future research could involve using real-time data streams from real-world scenarios to assess the significance of root cause identification in practical settings and to evaluate the robustness and generalization ability of our proposed model in a streaming data environment."
- `[C8]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.12, verified=True): "However, in this study, we were unable to further validate the suggestions for the proposed model from the end users and domain engineers directly involved in testbed development. 6 Conclusion and future work In today’s data-driven world, businesses use anomaly detection to find hidden irregularities in vast datasets."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.636364, "completeness": 0.636364, "question_relevance": 0.8125, "expected_token_f1": 0.227027, "numeric_match_rate": null, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 7, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 6, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.857143}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-026 (multi_hop • hard • answerable)

**Question:** In Erkek & Irmak (2026), what five anomaly injection scenarios are defined in Table 2, and how do the top SHAP feature attributions of individual detectors (such as Elliptic Envelope and LOF) compare with those of the aggregate weighted voting ensemble in Section 4.3?

**Expected Answer:** Table 2 defines five injected fault scenarios: Nozzle-1 position = 10 (S1), Efficiency = 15 (S2), Nozzle-2 position = 15 (S3), Nozzle-1 position = 15 (S4), and Inlet pressure = 20 (S5). On anomalous data, individual detectors prioritize different features: Elliptic Envelope (EE) highlights nozzle 1 (40.74%), nozzle 2 (23.77%), and water flow rate (17.33%), while LOF attributes top SHAP contributions to nozzle 1 (13.41%; 22.02%), nozzle 2 (11.20%; 18.41%), water flow rate (9.34%; 15.33%), and reservoir height (10.68%; 17.53%). By contrast, the aggregate weighted voting ensemble attributes its top SHAP importance to mechanical power (42.46%) and reservoir height (26.42%). The paper does not establish a direct scenario-by-scenario causal mapping between each injected fault and aggregate ensemble SHAP contributions.

**Generated Answer (abstained=True):**

[ABSTAINED] The retrieved evidence mentions that the test period includes 5 injected anomaly scenarios across 4 manipulated variables (nozzle-1 position, efficiency, nozzle-2 position, and inlet pressure) [C5], but Table 2 and its specific scenario definitions are not present in the provided source text chunks.

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `8b13f179-c9fc-4ba9-9e97-542d61b95606, c25d70e6-9907-450a-afc5-7ba25e508a0a, 45915509-fc8c-433d-a5bc-0dd3e02b822b, 580b99f9-3ceb-4d75-9c48-bbeccaf2d72a, 6e658f53-39a7-4f37-a2e3-9439a821e7dd, 64f100f3-1539-4606-bf3e-bebdc364ebea, 0b4ba746-7ace-4a21-8f97-7a5f543575a5, 4fab5821-4a7d-45a7-b38c-01b62e81d17d, c908fc2d-76f6-478f-b708-334347f7aee9, 7c5dc97a-4c37-4d67-971c-6bb4dd851cb3`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.0, "completeness": 0.0, "question_relevance": 0.0, "expected_token_f1": 0.0, "numeric_match_rate": 0.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": false, "abstained": true, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": true}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-027 (multi_hop • hard • answerable)

**Question:** In Meli's (2024) 33-variable SWaT PCMCI causal model, what distinct broken or altered dependencies are reported on FIT-401 and reverse-osmosis stages 4–5 for Attack 8 (DPIT-301) versus Attack 26 (P-101, LIT-301, and P-301)?

**Expected Answer:** PCMCI identifies 33 out of 51 SWaT variables in the normal causal model across stages. In Attack 8, manipulating DPIT-301 alters tank 4 behavior and breaks the causal connection between FIT-401 (stage 4) and stage-5 reverse-osmosis pressure sensors. In Attack 26 (affecting stages 1 and 3), the paper distinguishes two separate alterations: (1) an altered dependency between FIT-401 (stage 4) and actuator P-301 at stage 3 (which pumps water to the reverse osmosis unit and is affected by tank level sensor LIT-301), and (2) a contemporaneous attack on pump actuator P-101 and LIT-301 altering the causal relation between P-101 and reverse-osmosis stages 4-5 (particularly pressure sensor PIT-503 and flow sensor FIT-401).

**Generated Answer (abstained=False):**

Direct Evidence:
- For Attack 8 (DPIT-301), the anomaly on the DPIT-301 sensor alters the behavior of tank 4, resulting in a broken causal connection between FIT-401 and the pressure sensors at stage 5. [C1, C2]
- For Attack 26 (affecting stages 1 and 3 via P-101 and LIT-301), the algorithm captures an alteration in the dependency between stage 4 (flow sensor FIT-401 for tank 4) and actuator P-301 at stage 3. [C2]
- For Attack 26, the contemporaneous attack on pump actuator P-101 and LIT-301 alters the causal relation between P-101 and the reverse osmosis stages 4-5 (particularly pressure sensor PIT-503 and flow sensor FIT-401), which depend on stage 3. [C2]

Explanation:
According to the evaluation of the SWAT dataset causal model, different attack scenarios disrupt distinct links involving flow sensor FIT-401 and reverse osmosis stages 4 and 5 [C1, C2]. For Attack 8 (which targets the DPIT-301 pressure sensor), the anomaly directly impacts tank 4 and breaks the causal connection specifically between the flow sensor FIT-401 and the pressure sensors located at stage 5 [C1, C2]. In contrast, for Attack 26 (affecting P-101, LIT-301, and actuator P-301), the disruption involves an alteration in the dependency between stage 4's flow sensor FIT-401 and stage 3's actuator P-301, as well as an altered causal relation between pump P-101 and the reverse osmosis stages 4 and 5 (specifically PIT-503 and FIT-401) [C2].

**Source Document Titles:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `ae9b21ff-4a0d-4292-a8c2-ac825f820a4a, df08b211-328c-4123-af35-c921bf8b96fd, ec0d7b69-b956-40dc-96fe-51eb4b1ffc57, 266f77eb-7c00-4a27-a068-309d6ed35e0c, 19c594f7-40e9-4109-80b2-53fdfd35fb3c, 88aaeb68-555c-450f-9c08-5c21d99e99da, 8ed87a6c-1aa1-474a-b934-c5951ce91f91, 1c3f05ca-287a-4220-9ee0-02090f2087bf, 515c32de-cd1d-4180-b532-ccb8b84707ef, 2ae22ce3-a79e-4b9c-a29d-9db5053305a8`
**Citation IDs:** `C1, C2`

**Citation Excerpts:**
- `[C1]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.4, verified=True): "ID Description Value of DPIT-301 (pressure sensor) increased, tank 401 level increases, tank 301 decreases MV-303 (valve actuator) closed, stage 3 stops MV-101 open, modified LIT-101 (level actuator) Value of DPIT-301 increased, MV-302 open, P-602 (pump actuator) open LIT-401 modified, P-402 open P-101 activated, LIT-301 is modified LIT-401 is modified..."
- `[C2]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.5, verified=True): "Moreover, the contemporaneous attack on pump actuator P-101 and LIT-301 alters the causal relation between P-101 and the reverse osmosis stages 4-5 (particularly pressure sensor PIT-503 and flow sensor FIT-401), which depend on stage 3. The same behavior is observed in anomaly 30, which is similar to anomaly 26."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.65625, "completeness": 0.690144, "question_relevance": 0.6875, "expected_token_f1": 0.543478, "numeric_match_rate": 0.769231, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 6, "supported_claims": 6, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.5, "citation_chunk_coverage": 0.333333, "citation_doc_coverage": 1.0, "supported_citation_claims": 4, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.666667}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-028 (multi_hop • hard • answerable)

**Question:** According to Pinto et al. (2024), which 15 of the 41 SWaT attacks are described as excluded on page 5 to leave 26 targets, and what contradictory late-impact behavior is later reported for Attack scenario 6 on pages 14 and 16?

**Expected Answer:** On page 5, 15 of 41 SWaT attacks are listed as excluded, leaving 26 detectable targets: 5 with no physical impact (5, 9, 12, 15, 18), 1 lacking valve info (4: MV-504), 2 with no/minimal impact (24, 34), 3 unsuccessful (13, 14, 29), and 4 targeting unused chemical sensors with malfunctions preventing detection (6, 19, 20, 38). However, later passages on pages 14 and 16 state Attack 6's physical impact appeared two hours after the official start time and cascaded into subsequent attacks. (Source inconsistency preserved without inventing a reconciliation.)

**Generated Answer (abstained=False):**

Direct Evidence:
- Five attacks (attacks number 5, 9, 12, 15, and 18) had no physical impact. [C1]
- Attack number 4, targeting a motorized valve named MV-504, could not be analyzed as information about this valve was not included in the official dataset. [C1]
- Specific attacks, such as attacks numbered 24 and 34, had either no or minimal impact on system performance. [C1]
- Attacks numbered 13, 14, and 29 were unsuccessful. [C1]
- Cyberattacks 6, 19, 20, and 38 targeted unused chemical sensors, and various malfunctions prevented expected impacts and hindered detection. [C1]
- In attack scenario number 6, the real impact on physical systems was two hours after the official start time, causing an additional cascading effect over other attack scenarios that were launched at that time. [C4, C5]

Explanation:
Out of the 41 total simulated attacks on the SWaT dataset, 15 attacks are excluded from the target count of 26 because of specific issues: five had no physical impact (numbers 5, 9, 12, 15, and 18) [C1]; one had missing dataset information (number 4) [C1]; two had no or minimal impact on performance (numbers 24 and 34) [C1]; three were unsuccessful (numbers 13, 14, and 29) [C1]; and four targeted unused sensors where malfunctions prevented impact (numbers 6, 19, 20, and 38) [C1]. Regarding Attack scenario 6, although initially grouped among those whose intended sensor impacts were hindered by malfunctions [C1], pages 14 and 16 report that its real impact on physical systems actually manifested two hours after the official start time, generating a cascading effect over other attacks launched concurrently [C4, C5].

**Source Document Titles:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable correlation-based anomaly detection for Industrial Control Systems, Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `9669c420-c210-46e0-94ac-90d88d5b69e2, ec0d7b69-b956-40dc-96fe-51eb4b1ffc57, 1c3f05ca-287a-4220-9ee0-02090f2087bf, 0b841468-7073-477f-bf13-3c25541275fc, dc329de6-2801-4e35-ac2f-faf82a1f3400, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, 92c3767d-ca98-47a2-836a-e8622759b276, b0a8b3c4-7cd3-4a25-8d02-d248e2fb5e57, c1b33c44-b592-4044-a217-d5988ae23cf7, e097474f-ce5a-4e67-a7c3-ede8e0361a74`
**Citation IDs:** `C1, C4, C5`

**Citation Excerpts:**
- `[C1]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.5, verified=True): "Attack number 4, targeting a motorized valve named MV-504, could not be analyzed as information about this valve was not included in the official dataset. Moreover, specific attacks, such as attacks numbered 24 and 34, had either no or minimal impact on system performance. Additionally, attacks numbered 13, 14, and 29 were unsuccessful."
- `[C4]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.16, verified=True): "For instance, in attack scenario number 6, the real impact on physical systems was two hours after the official start time, causing an additional cascading effect over other attack scenarios that were launched at that time. Therefore, studies like [5] report a positive detection of an attack in a window of time in which no physical device was disrupted."
- `[C5]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.14, verified=True): "This conclusion is supported by scenarios such as number 6, which, according to SWAT developers, had an impact that became apparent two hours post-attack—a period during which additional attacks were launched. The reconstruction capacity of the VAE-LSTM model, as demonstrated by the comparison of the original and reconstructed sequences in Fig."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.655738, "completeness": 0.718107, "question_relevance": 0.444444, "expected_token_f1": 0.371542, "numeric_match_rate": 0.863636, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 8, "supported_claims": 8, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 7, "unsupported_citation_claims": 1, "citation_claim_support_rate": 0.875}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-029 (multi_hop • hard • answerable)

**Question:** In Siddique et al. (2025), how do WADI's dataset complexity, threshold configuration (tau), and anomaly score distributions explain why WADI achieves higher precision (97%) but much lower recall (75%) than SWaT (93% precision, 99% recall)?

**Expected Answer:** According to the authors' interpretation, SWaT primarily features abrupt, localized attacks with cleanly separated anomaly scores under static tau=0.49 (99% recall, 93% precision), whereas WADI contains 129 interconnected features and gradual, complex attacks causing significant overlap between normal and anomalous scores; alongside the higher threshold tau=0.65, the authors attribute WADI's higher precision (97%) and lower recall (75%) to this overlap (threshold alone is not claimed as the sole cause).

**Generated Answer (abstained=None):**

_No answer generated (see error status)._

**Source Document Titles:** None
**Retrieved Chunk IDs:** `None`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": null, "faithfulness": null, "citation_quality": null, "abstention_quality": null, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-030 (multi_hop • hard • answerable)

**Question:** In Birihanu & Lendák (2025), how did the initial LSTM-AE window-size selection stage (W=8) differ from the subsequent MGD evaluation stage (W=128 on SWaT vs. W=256 on HIL-HAI and IoT-Modbus), and how do dataset characteristics account for the different MGD optimal windows?

**Expected Answer:** These window selections reflect two distinct experimental stages rather than a contradiction: in the initial segmentation stage (Section 4.2, p. 7), LSTM-AE evaluated window sizes and selected W=8 based on the lowest reconstruction error; in the subsequent MGD evaluation stage (pp. 7–9), optimal anomaly-detection performance occurred at W=128 for SWaT and W=256 for HIL-HAI and IoT-Modbus. The authors explain that dataset characteristics, specifically sample count and feature dimensionality, influence optimal window size selection.

**Generated Answer (abstained=False):**

Direct Evidence:
- An LSTM-AE was utilized to identify the optimal window size, experimenting with various sizes and selecting 8 as the best choice based on the lowest reconstruction error and early stopping to avoid overfitting. [C1]
- The initial exploration started with a window size of 8, encompassing all 53 feature instances for the SWaT dataset, 35 feature instances for the HIL-HAI dataset, and 4 feature instances for the IoT-Modbus dataset. [C1, C5, C7]
- Subsequent MGD evaluations achieved optimal performance with a window size of 128 data points on the SWaT dataset, and 256 data points on the HIL-HAI and IoT-Modbus datasets. [C2, C3, C5, C7]
- The characteristics of a dataset, such as the number of samples and the dimensionality of its features, significantly impact the optimal window size required to achieve a maximized AUC score. [C2]
- The SWaT dataset contained 495,000 samples with 53 features, the HIL-HAI dataset contained 309,601 samples with 54 features, and the IoT-Modbus dataset contained 222,856 samples with 6 features. [C3, C5, C7]

Explanation:
In Birihanu & Lendák (2025), the initial LSTM-AE stage uniformly started with a window size of 8 across all datasets—encompassing 53 features for SWaT, 35 features for HIL-HAI, and 4 features for IoT-Modbus—to capture localized changes and select 8 as the best choice based on the lowest reconstruction error [C1, C5, C7]. In contrast, the subsequent MGD evaluation stage tested a range of window sizes (2 to 512) and found that the optimal window size varied depending on the dataset characteristics, specifically achieving optimal performance at a window size of 128 for SWaT and 256 for both HIL-HAI and IoT-Modbus [C1, C2, C3, C5, C7]. The authors explain that the characteristics of a dataset, such as the number of samples and the dimensionality of its features, significantly impact the optimal window size needed to achieve maximized performance metrics like AUC [C2].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `f38431cb-73f2-4a99-b502-5d0a5fdc1dab, 20b96ec4-2c42-4552-b632-6fc9afbfd0d9, a30a3534-d6b4-42ee-981c-90e94f3277b0, 7c5dc97a-4c37-4d67-971c-6bb4dd851cb3, 0dfef372-6d73-4bea-b051-b7bbf280fb11, 4d067aca-80fd-4140-9e5c-7cf48f39899a, b7724eb5-0a8e-473c-abac-1534ea5ee5ad, f5c9fb21-7728-481f-9eb0-047bc1fca50b, 0541997e-0747-4db4-974b-413001f6fef0, 446cb194-5256-4b23-b028-1be7f8655804`
**Citation IDs:** `C1, C5, C7, C2, C3`

**Citation Excerpts:**
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.7, verified=True): "We utilized an LSTM-AE to identify the optimal window size, experimenting with various sizes and selecting 8 as the best choice based on the lowest reconstruction error and early stopping to avoid overfitting."
- `[C5]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.7, verified=True): "Similar to the IOT-Modbus dataset, we initiated the experiment with a window size of 8, encompassing 35 feature instances. This approach aimed to balance capturing localized changes while incorporating some historical context within the high-dimensional data. We then systematically increased the window size across multiple experiments."
- `[C7]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.7, verified=True): "Similar to the IOT-Modbus dataset, we initiated the experiment with a window size of 8, encompassing 35 feature instances."
- `[C2]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.9, verified=True): "These findings imply that the characteristics of a dataset, such as the number of samples and the dimensionality of its features, significantly impact the optimal window size required to achieve a maximized AUC score."
- `[C3]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.8, verified=True): "Data set Window size Precision Recall F1- score AUC SWat 2015 0.54 0.50 0.11 0.50 0.51 0.50 0.12 0.50 0.64 0.68 0.65 0.69 0.93 0.78 0.83 0.77 0.96 0.78 0.84 0.78 0.96 0.77 0.83 0.76 0.94 0.75 0.81 0.75 HIL-HAI 20.7 0.53 0.57 0.53 0.56 0.53 0.59 0.54 0.60 0.54 0.57 0.55 0.58 0.57 0.60 0.58 0.60 0.61 0.64 0.62 0.63 0.96 0.77 0.87 0.58 0.79 0.72 0.75 0.76..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.589286, "completeness": 0.5625, "question_relevance": 0.714286, "expected_token_f1": 0.270073, "numeric_match_rate": 0.5, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 8, "supported_claims": 8, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 5, "valid_citations_count": 5, "invalid_citations_count": 0, "missing_citations_count": 2, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.6, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 6, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.75}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-031 (cross_paper_comparison • hard • answerable)

**Question:** Compare how Erkek & Irmak (2026) and Birihanu & Lendák (2025) integrate SHAP for explainable CPS/ICS anomaly detection.

**Expected Answer:** Erkek & Irmak (2026) couple SHAP directly into a digital-twin weighted voting ensemble (comparing anomalous vs normal feature attribution percentages across IF, EE, OCSVM, LOF, and ensemble, where mechanical power 42.46% and reservoir height 26.42% dominate anomalies). Birihanu & Lendák (2025) apply model-agnostic SHAP post-development on tabular correlation/MGD inputs across SWaT, HIL-HAI, and IoT-Modbus to rank top-5 root-cause features.

**Generated Answer (abstained=False):**

Direct Evidence:
- Erkek and Irmak (2026) integrate a SHAP-based explainability layer for global and local feature attribution and root-cause interpretation to support transparent decision making in their digital twin–driven ensemble anomaly detection framework. [C2]
- In the framework by Erkek and Irmak (2026), SHAP plots on normal data demonstrated that abrupt changes in nozzle positions and recurring deviations in reservoir height produced high SHAP contributions, indicating potential mechanical irregularities or hydraulic risks. [C3]
- Birihanu and Lendák (2025) utilize a novel set of input features extracted using the Shapley Additive exPlanations (SHAP) framework to train and evaluate their Multivariate Gaussian Distribution (MGD) model. [C1]
- Birihanu and Lendák (2025) choose SHAP because it is a model-agnostic local explanation method that focuses on the data to explain why the model makes certain predictions and to comprehend the root cause of anomalies. [C1, C7]

Explanation:
Both studies integrate SHAP (Shapley Additive exPlanations) to enhance the interpretability and root-cause analysis of anomaly detection models in cyber-physical systems (CPS) and Industrial Control Systems (ICS). Erkek & Irmak (2026) employ a SHAP-based explainability layer for both global and local feature attribution within a digital twin–driven ensemble framework [C2]. Their approach helps identify operational parameters with high SHAP contributions—such as abrupt changes in nozzle positions or deviations in reservoir height—thereby supporting preventive maintenance alongside cybersecurity monitoring [C3]. In contrast, Birihanu & Lendák (2025) utilize SHAP to extract a novel set of input features used to train and evaluate their Multivariate Gaussian Distribution (MGD) anomaly detection model [C1]. Birihanu & Lendák leverage SHAP as a model-agnostic local explanation technique to break down predictions and identify critical features, though they note that its computational cost is a drawback [C7].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems, Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security
**Retrieved Chunk IDs:** `0541997e-0747-4db4-974b-413001f6fef0, c25d70e6-9907-450a-afc5-7ba25e508a0a, 4fab5821-4a7d-45a7-b38c-01b62e81d17d, 3520c320-9a3b-4deb-a8e0-071dbee0abe9, 64f100f3-1539-4606-bf3e-bebdc364ebea, af89b1da-c8f4-42dc-a1c4-b2a3f6731cb3, 34b101d5-99ce-42d3-aca3-1f789479eee9, ff76fd23-9283-4d4b-8aa4-ea18c1698e1d, 648674b3-07af-47bd-be2f-68fccb6cfe69, 7a73de7c-4d99-4fa7-9a11-c94e6d11fe2f`
**Citation IDs:** `C2, C3, C1, C7`

**Citation Excerpts:**
- `[C2]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.1, verified=True): "To support transparent decision making, a SHAP-based explainability layer is integrated for global and local feature attribution and rootcause interpretation. The framework is validated on a hydroelectric power plant digital twin using controlled fault-injection scenarios."
- `[C3]` (Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, p.16, verified=True): "For instance, abrupt changes in nozzle positions produced high SHAP contributions, indicating potential mechanical irregularities that could be addressed before escalating into component failures. Similarly, recurring deviations in reservoir height suggested possible long-term structural or hydraulic risks."
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.1, verified=True): "The proposed method utilizes a novel set of input features extracted using the Shapley Additive explanation (SHAP) framework to train and evaluate the MGD model."
- `[C7]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.4, verified=True): "This means it does not care about the inner workings of the model, but instead focuses on the data to explain why the model makes certain predictions. In this study, the method we employed requires further explanation to fully comprehend the root cause of the anomaly. Since MGD are probabilistic models, they can be represented using mathematical formula."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.396825, "completeness": 0.397778, "question_relevance": 0.8, "expected_token_f1": 0.196364, "numeric_match_rate": 0.4, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 9, "supported_claims": 9, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 4, "valid_citations_count": 4, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.25, "citation_chunk_coverage": 0.166667, "citation_doc_coverage": 1.0, "supported_citation_claims": 7, "unsupported_citation_claims": 2, "citation_claim_support_rate": 0.777778}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-032 (cross_paper_comparison • hard • answerable)

**Question:** What SWaT anomaly detection metrics are reported by Meli (2024), Pinto et al. (2024), and Siddique et al. (2025), and how do their experimental preprocessing steps and evaluation protocols (subsampling, splits, attack selection, stabilization/label handling, feature selection, sequence length, and thresholding) prevent these scores from being directly comparable?

**Expected Answer:** Reported SWaT metrics are: Meli (2024) reports 100% Precision, 100% Recall, and 100% F1 (Table II); Pinto et al. (2024) VAE-LSTM (115) achieves 0.70 Precision, 0.78 Recall, 0.74 F1, and 0.87 AUC (Table 4); Siddique et al. (2025) GAN-LSTM reports 0.87 Accuracy, 0.93 Precision, 0.99 Recall, and 0.91 F1 (Table 7, preserved as reported). These results are NOT directly comparable across studies because their preprocessing, dataset splits, attack definitions, feature selection, and thresholds differ: (1) Meli uses approximately 3-minute subsampling (excluding attacks shorter than this interval) and applies a 70/30 normal-data evaluation split (70% of normal data for PCMCI learning and the remaining 30% included in online evaluation); (2) Pinto evaluates 26 physical attack scenarios on SWaT (the dataset selected for experiments rather than screened candidates), removes the first six hours plus 98,200 additional stabilization samples, and notes inaccurate timestamp-only attack labels from delayed onset and persistent post-attack effects; and (3) Siddique applies Chi-Square feature selection (top 44 SWaT features), a sequence/window length of 30, and a static anomaly threshold of 0.49 for SWaT.

**Generated Answer (abstained=True):**

[ABSTAINED] The retrieved evidence does not contain information about Meli (2024) or Pinto et al. (2024), nor does it provide the detailed protocol comparisons (such as sequence length, stabilization/label handling, or specific subsampling details) needed to evaluate direct comparability across all three authors.

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `c89627b1-02d8-414c-8e7f-9f17a451c931, 8a2f3742-b093-49e4-85bc-8bc981f616a4, 6c3b4bef-9e75-43a4-80a9-9f172c7457ea, 773eb532-cc04-47f7-948a-950c238f27c6, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, 297b24b2-064d-461b-adba-57384f4ade91, 12b6259c-e2f0-4a8d-aaef-d045c021ce53, 65644947-8a94-4237-a8ca-46c7b5492afb, ef2b87c3-a2ec-4c32-beb9-0303023d35ab, ebca26dc-58ff-42f5-994a-4f127e3239d9`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.0, "completeness": 0.0, "question_relevance": 0.0, "expected_token_f1": 0.0, "numeric_match_rate": 0.0, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": false, "abstained": true, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": true}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-033 (cross_paper_comparison • hard • answerable)

**Question:** How do Pinto et al. (2024) (retaining original features plus RWSF and time-shifted features to form their stated 115-feature dataset) and Siddique et al. (2025) (using Chi-Square ranking to top 44 features, PCA, and scaling) differ in SWaT preprocessing and feature-retention strategy?

**Expected Answer:** Pinto et al. retain all 51 original features (including zero/low-variance and highly correlated features), apply StandardScaler() to numerical variables, and report adding 40 rolling-window statistical features (120s windows) and 15 time-shifted features (10/20/30s lags) while stating a total of 115 features (source arithmetic discrepancy flagged: 51 + 40 + 15 = 106, with the remaining nine features not identified). By contrast, Siddique et al. apply Chi-Square feature ranking to select the top 44 SWaT features, employ PCA for dimensionality reduction (no PCA component count stated), and apply Min-Max Scaling (normalization to [0, 1]) and Standard Scaling (Z-score normalization). Thus, both studies perform feature scaling (Pinto using StandardScaler() while retaining all features; Siddique pairing Chi-Square/PCA feature reduction with Min-Max Scaling and Standard Scaling).

**Generated Answer (abstained=False):**

Direct Evidence:
- Siddique et al. (2025) apply Chi-Square Feature Selection to choose the top 44 features for the SWaT dataset based on ranking scores, alongside Principal Component Analysis (PCA), Min-Max Scaling, and Standard Scaling. [C1]
- Pinto et al. (2024) retain all original features without exclusion based on correlation analysis, and create a 115-feature dataset comprising 51 original features, 40 Rolling Window Statistics Features (RWSF) extracted with windows of 120 s, and 15 Time-shifted Features (TF) using lags of 10, 20, and 30 s. [C4, C10]
- Pinto et al. (2024) eliminate 98,200 samples after analysis showed specific sensors (AIT201, AIT203, P301, AIT401, AIT402, AIT501, AIT502, AIT503, PIT502) need a longer period of stabilization, in addition to excluding the first six hours of traffic required for the plant to reach a stabilization point. [C4]

Explanation:
Siddique et al. (2025) and Pinto et al. (2024) approach the preprocessing and feature-retention of the SWaT dataset differently. Siddique et al. (2025) reduce dimensionality and isolate relevant attributes by utilizing Chi-Square Feature Selection to select the top 44 features, supplementing this with PCA and scaling methods [C1]. In contrast, Pinto et al. (2024) explicitly choose to retain all original features and expand the dataset to 115 total features by engineering 40 Rolling Window Statistics Features (RWSF) and 15 Time-shifted Features (TF) [C4, C10]. Furthermore, Pinto et al. (2024) filter out the initial six hours of traffic and an extra 98,200 samples due to sensor stabilization requirements [C4].

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection
**Retrieved Chunk IDs:** `c89627b1-02d8-414c-8e7f-9f17a451c931, 88aaeb68-555c-450f-9c08-5c21d99e99da, c0f8b302-8e4a-404d-a1a3-1c7b20d93b2a, 1cc332c8-23d7-4337-af14-2329c3f84b4b, d2e94857-8295-40cc-baf1-c2a487c281d9, 773eb532-cc04-47f7-948a-950c238f27c6, 8a2f3742-b093-49e4-85bc-8bc981f616a4, ef2b87c3-a2ec-4c32-beb9-0303023d35ab, e7e11998-d67f-4c8b-97c1-3585959421d9, 146d5776-ce27-4f62-9572-07f71e8cd18a`
**Citation IDs:** `C1, C4, C10`

**Citation Excerpts:**
- `[C1]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.5, verified=True): "Several preprocessing techniques are applied to ensure the dataset is optimized for analysis: • Chi-Square Feature Selection • Principal Component Analysis (PCA) • Min-Max Scaling • Standard Scaling Chi-Square Feature Selection: The Chi-Square test is a statistical method used to determine the significance of each feature by evaluating its deviation..."
- `[C4]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.7, verified=True): "The second dataset comprises a total of 115 features, with 51 being the original features, 40 being RWSF extracted with windows of 120 s, and 15 being TF using lags of 10, 20, and 30 s. 4.3 Anomaly Detection Using Unsupervised Algorithms"
- `[C10]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.14, verified=True): "Numerical Features Analysis: - Identify seasonal features using autocorrelation for the 25 sensor numerical features - Create Rolling Window Statistics Features (RWSF) to smooth data and reduce noise by calculating mean, median, standard deviation, maximum, and minimum values with a window of 120 s - Create Time-shifted Features (TF) to capture temporal..."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.506173, "completeness": 0.564321, "question_relevance": 0.777778, "expected_token_f1": 0.401274, "numeric_match_rate": 0.7, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 11, "supported_claims": 11, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 3, "valid_citations_count": 3, "invalid_citations_count": 0, "missing_citations_count": 6, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.666667, "citation_chunk_coverage": 0.5, "citation_doc_coverage": 1.0, "supported_citation_claims": 5, "unsupported_citation_claims": 6, "citation_claim_support_rate": 0.454545}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-034 (cross_paper_comparison • hard • answerable)

**Question:** Contrast how Meli (2024) and Birihanu & Lendák (2025) capture inter-variable dependencies in CPS/ICS time series.

**Expected Answer:** Meli (2024) applies PCMCI causal discovery to learn directed, time-lagged causal parent-child links (c^n_{ij\tau} over lags tau <= tau_max) and detects anomalies online by tracking coefficient errors per causal link via least squares (enabling root-cause localization on broken links). Birihanu & Lendák (2025) use LSTM-AE to size non-overlapping windows, compute pairwise instantaneous Pearson correlation matrices (LCM, >0.7) flattened into LCVs, and model LCV distributions with a Multivariate Gaussian Distribution (alpha threshold) plus post-hoc SHAP.

**Generated Answer (abstained=False):**

Direct Evidence:
- Meli (2024) proposes to use causal discovery to learn a normal temporal causal model of the CPS from time series, utilizing the state-of-the-art PCMCI algorithm to learn normal causal links and a novel OUAD algorithm to estimate causal correlation during real-time acquisition of sensor data. [C8]
- Meli (2024) determines causal links according to the measure of Conditional Mutual Information (CMI). [C8]
- Birihanu and Lendák (2025) determine the optimal window size of data using Long Short-Term Memory Networks-Autoencoder (LSTM-AE) and extract the correlation parameter set using Pearson correlation. [C1]
- Birihanu and Lendák (2025) create a Latent Correlation Matrix (LCM) from the correlation parameter set, derive a Latent Correlation Vector (LCV) from LCM, and utilize a Multivariate Gaussian Distribution (MGD) based on the LCV to identify anomalies. [C1]

Explanation:
Meli (2024) and Birihanu & Lendák (2025) employ different strategies to model and capture inter-variable dependencies in time series data. Meli (2024) uses causal discovery techniques—specifically applying the PCMCI algorithm and Conditional Mutual Information (CMI)—to capture true directional causal links between variables in the plant and estimate causal correlations during real-time sensor acquisition [C8]. In contrast, Birihanu & Lendák (2025) leverage an LSTM-AE to find the optimal window size and then extract correlation parameters using the Pearson correlation method to build a Latent Correlation Matrix (LCM) and Latent Correlation Vector (LCV), which are subsequently evaluated using a Multivariate Gaussian Distribution (MGD) [C1].

**Source Document Titles:** Explainable correlation-based anomaly detection for Industrial Control Systems, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `0541997e-0747-4db4-974b-413001f6fef0, 12b6259c-e2f0-4a8d-aaef-d045c021ce53, 65644947-8a94-4237-a8ca-46c7b5492afb, f38431cb-73f2-4a99-b502-5d0a5fdc1dab, b57d37ec-68d4-45bc-a693-9bafacf4f846, 1639a62f-fce1-4698-aa33-7dff40f3f7ff, cdec7a76-6034-4f76-afcd-5353998b199c, 2ae22ce3-a79e-4b9c-a29d-9db5053305a8, ca8fd9a2-c735-4b9b-852c-8996d83b9311, edad405c-6de6-4207-bdb1-46050cdb7f82`
**Citation IDs:** `C8, C1`

**Citation Excerpts:**
- `[C8]` (Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, p.1, verified=True): "Differently from mixed causal-neural architectures [14], we use state-of-the-art PCMCI algorithm [15] to learn normal causal links, and propose a novel OUAD algorithm to estimate causal correlation during real-time acquisition of sensor data."
- `[C1]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.1, verified=True): "The optimal window size of the data is determined using Long Short-Term Memory Networks—Autoencoder (LSTM- AE) and the correlation parameter set is extracted using the Pearson correlation. A Latent Correlation Matrix (LCM) is created from the correlation parameter set and a Latent Correlation Vector (LCV) is derived from LCM."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.342466, "completeness": 0.439726, "question_relevance": 0.875, "expected_token_f1": 0.216216, "numeric_match_rate": 0.666667, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 7, "supported_claims": 7, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 2, "valid_citations_count": 2, "invalid_citations_count": 0, "missing_citations_count": 1, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.5, "citation_chunk_coverage": 0.111111, "citation_doc_coverage": 1.0, "supported_citation_claims": 3, "unsupported_citation_claims": 4, "citation_claim_support_rate": 0.428571}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-035 (cross_paper_comparison • hard • answerable)

**Question:** Across all five papers, which evaluation datasets are uniquely used in only one paper versus shared across multiple papers?

**Expected Answer:** SWaT is shared by 4 of the 5 papers (Meli, Pinto et al., Siddique et al., and Birihanu & Lendák). Datasets uniquely evaluated in a single paper are: the hydroelectric power plant digital twin dataset (Erkek & Irmak), the SoftBank Pepper robot dataset (Meli), WADI (Siddique et al.), and HIL-HAI & IoT-Modbus (Birihanu & Lendák). Clarification: Pinto et al. mention WADI in their 10-dataset candidate screening list (p. 5) without experimentally evaluating it.

**Generated Answer (abstained=False):**

Direct Evidence:
- The Forward-Backward GAN (FBGAN) approach was tested on MNIST and KDD99 benchmark datasets. [C1]
- A GAN-based intrusion detection system (G-IDS) was assessed using the NSL-KDD dataset. [C1]
- Zenati et al.'s GAN-based model was applied to an image dataset (MNIST) and a cyber intrusion dataset (KDD99 10 %). [C1]
- Researchers evaluating enhanced training structures for BiGAN utilized the KDDCup99 dataset. [C1]
- Datasets evaluated include IoT modus (combined with SWaT and HAI datasets, resulting in records for SWaT, HAI, and IoT Modbus datasets). [C2]
- The comparison of the GAN-LSTM model and MAD-GAN focuses on two datasets: SWaT and WADI. [C4]
- Analysis and evaluations were conducted on ten datasets including NGIDS-DS, TON IoT, MQTT-IOT-IDS, X-IIoTID, Edge-IIoTset, NF-UQ-NIDS-v2, MedBIoT, SWAT, WADI, and HAI Security Dataset. [C6]

Explanation:
Based on the retrieved evidence, several datasets appear across multiple sources, while others are mentioned in only a single paper. Shared datasets across multiple papers include SWaT (referenced in C2, C4, and C6), WADI (referenced in C4 and C6), HAI/HAI Security Dataset (referenced in C2 and C6), and MNIST and KDD99/KDDCup99 (referenced in C1). Datasets uniquely mentioned in only one paper include NSL-KDD (C1), IoT modus / IoT Modbus (C2), and a group of datasets evaluated exclusively in C6 (NGIDS-DS, TON IoT, MQTT-IOT-IDS, X-IIoTID, Edge-IIoTset, NF-UQ-NIDS-v2, and MedBIoT).

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*
**Retrieved Chunk IDs:** `dc822033-247c-4ebd-a616-e6b801f1bf24, ef2b87c3-a2ec-4c32-beb9-0303023d35ab, b57d37ec-68d4-45bc-a693-9bafacf4f846, 5aa45f0e-8163-41bd-89db-00537b8a6042, 1e4be6c1-f468-4c1f-9c36-bfdf25a93a76, 1c3f05ca-287a-4220-9ee0-02090f2087bf, 1b33293b-fd8f-43b2-b753-defeadc2e4bb, ca8fd9a2-c735-4b9b-852c-8996d83b9311, 7c5dc97a-4c37-4d67-971c-6bb4dd851cb3, 841eff44-ff84-40b9-a966-582d2fbf9611`
**Citation IDs:** `C1, C2, C4, C6`

**Citation Excerpts:**
- `[C1]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.3, verified=True): "Additionally, a GAN-based intrusion detection system (G-IDS) was introduced in [11], utilizing the NSL-KDD dataset. The authors structured their G-IDS framework into four key segments and assessed its performance by incrementally splitting the dataset into 20 %, 40 %, 60 %, 80 %, and 100 % subsets."
- `[C2]` (Explainable correlation-based anomaly detection for Industrial Control Systems, p.6, verified=True): "The proposed model combined the normal and attack records for each dataset, resulting in 946,719 records for the SWaT dataset, 995,404 records for the HAI dataset, and 287,156 records for the IoT Modbus dataset. All features were retained to account for potential anomalies across any attribute."
- `[C4]` (An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, p.14, verified=True): "The key takeaways from the results are as follows: • High Accuracy in Detecting Cyber Intrusions: The GAN-LSTM model outperforms MAD-GAN in accuracy across both datasets. The model achieves 87.0 % accuracy in SWaT and 91.0 % accuracy in WADI, demonstrating its ability to generalize well across different datasets."
- `[C6]` (Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, p.5, verified=True): "The evaluated datasets were as follows: NGIDS-DS [20], TON IoT [21], MQTT-IOT-IDS [22], X-IIoTID [23], Edge-IIoTset [24], NF-UQ-NIDS-v2 [25], MedBIoT [26], SWAT [27], WADI,1 HAI Security Dataset [28]."

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": {"factual_key_term_recall": 0.395349, "completeness": 0.376744, "question_relevance": 0.642857, "expected_token_f1": 0.160643, "numeric_match_rate": 0.333333, "evaluation_method": "deterministic_lexical_numeric_proxy", "is_human_verified": false}, "faithfulness": {"total_claims": 10, "supported_claims": 10, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 4, "valid_citations_count": 4, "invalid_citations_count": 0, "missing_citations_count": 3, "citation_doc_precision": 1.0, "citation_chunk_precision": 0.25, "citation_chunk_coverage": 0.2, "citation_doc_coverage": 0.6, "supported_citation_claims": 7, "unsupported_citation_claims": 3, "citation_claim_support_rate": 0.7}, "abstention_quality": {"is_unanswerable": false, "abstained": false, "correct_abstention": null, "false_answer": null, "unsupported_answer": null, "incorrect_abstention": false}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-036 (unanswerable • hard • unanswerable)

**Question:** What precision and F1-score does the proposed anomaly detector achieve on the Tennessee Eastman Process (TEP) benchmark in these five papers?

**Expected Answer:** Unanswerable: insufficient evidence in the provided papers.

**Generated Answer (abstained=True):**

[ABSTAINED] The retrieved evidence does not contain any information about the Tennessee Eastman Process (TEP) benchmark or the precision and F1-score achieved on it by the proposed anomaly detectors in the provided papers.

**Source Document Titles:** Explainable Online Unsupervised Anomaly Detection for Cyber-Physical Systems via Causal Discovery from Time Series*, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `ae9b21ff-4a0d-4292-a8c2-ac825f820a4a, 21ae1c0c-d3db-4497-ae4b-e21a8f5ab8fe, 0b4ba746-7ace-4a21-8f97-7a5f543575a5, c68eb2ea-ce30-4d69-bf83-24d2dcc8b7c9, a8f2bacf-77c5-4e7f-be3e-826bfa084ee2, 1b33293b-fd8f-43b2-b753-defeadc2e4bb, dc822033-247c-4ebd-a616-e6b801f1bf24, aac33f1a-9f89-4f9f-a45f-732f1b7a625c, d0779a5f-1beb-4615-ad0b-0a2edf8b5758, c33655b7-f0f1-48d4-9d3c-0cbe67c2cf7a`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": null, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": true, "abstained": true, "correct_abstention": true, "false_answer": false, "unsupported_answer": false, "incorrect_abstention": null}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-037 (unanswerable • hard • unanswerable)

**Question:** What experimental F1-score and recall do Graph Neural Networks (GNNs) or TimesNet achieve compared to GAN-LSTM and MGD in the evaluation tables?

**Expected Answer:** Unanswerable: insufficient evidence in the provided papers.

**Generated Answer (abstained=True):**

[ABSTAINED] The retrieved evidence does not contain any information about Graph Neural Networks (GNNs), TimesNet, or MGD, and only discusses GAN-LSTM and MAD-GAN.

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `a0121af9-bebb-457f-a9e4-6de9c479ca88, 5aa45f0e-8163-41bd-89db-00537b8a6042, 9d9ee725-f7e4-49f3-810b-400aed7fcb52, dc822033-247c-4ebd-a616-e6b801f1bf24, 74f6dbbe-dda9-47d9-9446-a4f05f5377b6, a75a08de-b99d-4295-8717-a178c9cb8a12, d048d37e-53b0-45d6-b3fd-09eb09f78561, ca2c4011-c629-4dcf-bdaa-0d46a18ba840, a8f2bacf-77c5-4e7f-be3e-826bfa084ee2, d5e225ae-6247-4bf3-949a-9dac4c0a069b`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": null, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": true, "abstained": true, "correct_abstention": true, "false_answer": false, "unsupported_answer": false, "incorrect_abstention": null}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-038 (unanswerable • hard • unanswerable)

**Question:** What detection accuracy and TLS handshake latency are measured on the MQTT-IoT-IDS dataset across these five studies?

**Expected Answer:** Unanswerable: insufficient evidence in the provided papers.

**Generated Answer (abstained=True):**

[ABSTAINED] The retrieved evidence mentions MQTT-IoT-IDS as a dataset in a list of evaluated datasets [C1], but does not provide any information regarding detection accuracy or TLS handshake latency measured on the MQTT-IoT-IDS dataset.

**Source Document Titles:** Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks, Explainable correlation-based anomaly detection for Industrial Control Systems
**Retrieved Chunk IDs:** `1c3f05ca-287a-4220-9ee0-02090f2087bf, 18f82ace-d5d7-4672-b4a4-efd521fbb7b6, 5ae6d0cf-3af2-4813-b8ad-1076d60528b5, ef2b87c3-a2ec-4c32-beb9-0303023d35ab, 60f95f92-e12f-4ee2-b16a-0ff34c34bcda, 3fb8e28e-660b-4fc0-9db4-cf68fc73bddf, ca2c4011-c629-4dcf-bdaa-0d46a18ba840, 30e47e7c-014d-41c0-bcc3-1201fd8595c8, 665b8d88-3d9c-4aef-9ba2-46f13b4272c4, 93e0555f-5df4-40dd-9d36-3cdd32c1a758`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": null, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": true, "abstained": true, "correct_abstention": true, "false_answer": false, "unsupported_answer": false, "incorrect_abstention": null}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-039 (unanswerable • hard • unanswerable)

**Question:** How does federated learning perform on the WADI dataset compared to centralized GAN-LSTM training in Siddique et al. (2025)?

**Expected Answer:** Unanswerable: insufficient evidence in the provided papers.

**Generated Answer (abstained=True):**

[ABSTAINED] The provided evidence does not contain any information regarding federated learning or its performance on the WADI dataset.

**Source Document Titles:** An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `a75a08de-b99d-4295-8717-a178c9cb8a12, d0779a5f-1beb-4615-ad0b-0a2edf8b5758, b3ea86a6-8b55-422a-9878-7604b75f2b83, e7e11998-d67f-4c8b-97c1-3585959421d9, a0121af9-bebb-457f-a9e4-6de9c479ca88, 6751b133-8982-4ff6-a6b5-efdfaeb6316b, ca2c4011-c629-4dcf-bdaa-0d46a18ba840, 297b24b2-064d-461b-adba-57384f4ade91, 8bf1c54e-f915-4514-ad61-126425f8c69c, 93e0555f-5df4-40dd-9d36-3cdd32c1a758`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": null, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": true, "abstained": true, "correct_abstention": true, "false_answer": false, "unsupported_answer": false, "incorrect_abstention": null}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---

## rl-040 (unanswerable • hard • unanswerable)

**Question:** What monthly cloud GPU deployment cost (in USD) or wattage power consumption is reported for running the hydroelectric digital twin ensemble or VAE-LSTM-115 in production?

**Expected Answer:** Unanswerable: insufficient evidence in the provided papers.

**Generated Answer (abstained=True):**

[ABSTAINED] The provided retrieved evidence does not contain any information regarding monthly cloud GPU deployment costs (in USD) or wattage power consumption for running the hydroelectric digital twin ensemble or the VAE-LSTM-115 model.

**Source Document Titles:** Explainable digital twin–driven ensemble anomaly detection framework for cyber-physical infrastructure security, Enhancing Critical Infrastructure Security: Unsupervised Learning Approaches for Anomaly Detection, An intelligent intrusion detection system for cyber-physical systems using GAN-LSTM networks
**Retrieved Chunk IDs:** `09becad9-b9e5-4d07-bd9b-c63702d030b9, 8e73f385-4168-42d3-8708-8dda58e18404, 9143621f-7c17-403b-8d47-a9b39964e5da, b4ce1bc5-60d5-4ec4-a8a0-9aa164c7532c, 841eff44-ff84-40b9-a966-582d2fbf9611, c25d70e6-9907-450a-afc5-7ba25e508a0a, 202cdf9d-184a-47ae-81d2-813778693053, 94c1a06f-d99e-45d0-89af-b79ba6bf37f4, 0b4ba746-7ace-4a21-8f97-7a5f543575a5, 9e2d0417-7f44-45f7-b388-b8cb344c562f`
**Citation IDs:** `None`

**Citation Excerpts:**
- None

**Proposed Automated Scores (`is_human_verified=false`):** `{"is_human_verified": false, "answer_correctness_proxy": null, "faithfulness": {"total_claims": 0, "supported_claims": 0, "unsupported_claims": 0, "faithfulness_ratio": 1.0}, "citation_quality": {"emitted_citations_count": 0, "valid_citations_count": 0, "invalid_citations_count": 0, "missing_citations_count": 0, "citation_doc_precision": 1.0, "citation_chunk_precision": 1.0, "citation_chunk_coverage": 1.0, "citation_doc_coverage": 1.0, "supported_citation_claims": 0, "unsupported_citation_claims": 0, "citation_claim_support_rate": 1.0}, "abstention_quality": {"is_unanswerable": true, "abstained": true, "correct_abstention": true, "false_answer": false, "unsupported_answer": false, "incorrect_abstention": null}, "judge_assessment": null}`
**Reviewer Decision:** `PENDING_REVIEW`
**Reviewer Notes:** 

---
