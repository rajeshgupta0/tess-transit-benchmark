# EXOAI-TESS Phase D.0 — Post-Evaluation Scientific Interpretation Audit

**Document Target:** Comprehensive Scientific Audit & Interpretation Review of Phase C.4 Frozen ML-A Test Benchmark  
**Repository:** [`transit-benchmark`](file:///<WORKDIR>)  
**Date:** 2026-10-29  
**Auditor Roles:** Senior Astronomical Data Scientist, ML Evaluation Auditor, and Scientific Reproducibility Reviewer  
**Audit Scope:** Strict READ-ONLY Review of Phase C.4 Evaluation Outputs, Baseline Provenance, Statistical Formulations, and Report Claims  
**Overall Verdict:** **METHODOLOGICALLY SOUND AUDIT — CRITICAL COMPARATIVE ASYMMETRY IDENTIFIED; NOT YET PAPER-READY**

---

## 1. Executive Verdict & Core Findings

Following the authorized execution of Phase C.4, this independent scientific audit evaluated the empirical test results, mathematical formulations, calibration procedures, baseline comparisons, and written report claims.

### 1.1 Executive Summary of Findings
1. **Test-Set Integrity & Quarantine Protocol (PASS):**
   - The frozen ML-A model ([`artifacts/ml_a/weights-9bb8d30a/artifact.bin`](file:///<WORKDIR>/artifacts/ml_a/weights-9bb8d30a/artifact.bin)) and calibrated thresholds ([`pilot_out/R3/ml_a_thresholds.json`](file:///<WORKDIR>/pilot_out/R3/ml_a_thresholds.json)) remained strictly immutable throughout test evaluation.
   - The 80 test stars and 239 test injection trials match the pre-registered split ([`targets_r3_split.csv`](file:///<WORKDIR>/targets_r3_split.csv)) and cohort injection grid ([`pilot_out/R3/r3_injection_grid.csv`](file:///<WORKDIR>/pilot_out/R3/r3_injection_grid.csv)) with zero leakage.
   - Test outputs were never used for model selection, hyperparameter tuning, epoch selection, or threshold calibration.
2. **Empirical ML-A Test Performance (VERIFIED):**
   - On the 80 un-injected test stars, ML-A produced **$k=2$ false alarms** at threshold $\tau = 0.844281$ (empirical FAR = **$2.50\%$**, 95% Clopper-Pearson CI: $[0.30\%, 8.74\%]$) and **$k=3$ false alarms** at $\tau = 0.755072$ (empirical FAR = **$3.75\%$**, 95% Clopper-Pearson CI: $[0.78\%, 10.57\%]$).
   - On the 239 test injections, ML-A achieved **$15.06\%$ strict recall** (36/239 recovered; star-clustered 95% bootstrap CI: $[10.55\%, 19.58\%]$) and **$22.59\%$ lenient recall** (54/239 recovered; star-clustered 95% bootstrap CI: $[17.08\%, 28.03\%]$) at $\tau = 0.844281$.
3. **CRITICAL ISSUE 1 — Comparative Baseline Asymmetry (PARTIALLY SUPPORTED / OVERSTATED):**
   - The Phase C.4 report claims as a definitive benchmark conclusion that *"ML-A does not outperform either BLS or TLS under controlled false alarm rates."*
   - **Audit Reality:** BLS and TLS were evaluated exclusively on the **validation cohort** ($N_{\mathrm{val}}=80$ stars, 238 injections) during Phase B, and were **NEVER evaluated on the test cohort**.
   - Directly comparing test-set ML-A metrics against validation-set BLS/TLS metrics constitutes an **unmatched, asymmetric cross-cohort comparison**. While the large numerical gap ($15.06\%$ vs $36.55\%$) is strongly suggestive of lower ML-A sensitivity under similar noise conditions, it is **not a definitive head-to-head test benchmark**.
4. **CRITICAL ISSUE 2 — Factual Discrepancy in False Alarm Star Metadata (UNSUPPORTED / CORRECTION REQUIRED):**
   - In Section 6.1 (Line 139) of the Phase C.4 report, parenthetical text states that the two test false alarm stars are `TIC 167341814` and `TIC 258957811`.
   - **Audit Reality:** Neither of these TIC IDs exists in the test split or candidate cohort. Direct inspection of [`pilot_out/R3/ml_a_test_null_results.csv`](file:///<WORKDIR>/pilot_out/R3/ml_a_test_null_results.csv) reveals that the true false alarm stars are **TIC 160066592** ($S=0.878173$) and **TIC 802624530** ($S=0.847655$).
5. **CRITICAL ISSUE 3 — Sample Size Limits on False Alarm Guarantees:**
   - Because $N_{\mathrm{val}}=80$ validation stars were used to calibrate thresholds, the allowable false alarm counts for nominal FARs $\alpha = 0.001$ and $\alpha = 0.010$ collapsed to $k_{\max} = 0$, defaulting to the empirical sample maximum ($\tau = 0.844281$).
   - Observing 0 false alarms on 80 stars yields an upper 95% confidence bound of **$4.51\%$**. A threshold derived from 80 stars **cannot mathematically guarantee a 0.1% or 1.0% population FAR**. The observed test FAR of $2.50\%$ ($2/80$) is fully consistent with validation uncertainty ($[0.0\%, 4.51\%]$), but proves that the nominal 0.1% and 1.0% targets were never guaranteed.
6. **Publication Readiness Verdict:**
   - The research project is **NOT YET READY FOR FINAL RESEARCH PAPER SUBMISSION**.
   - While the experimental pipeline is reproducible and uncorrupted, publishing definitive comparative conclusions requires:
     a) Pre-registering and executing a matched evaluation of BLS and TLS on the identical 80-star test cohort.
     b) Evaluating ML-A on the 238 validation injections to establish a matched validation comparison.
     c) Correcting the false alarm metadata and qualifying all statistical claims regarding FAR guarantees.

---

## 2. Inventory of Evidence Inspected

This audit inspected the active files and code paths in the repository:

| Evidence Component | Relative File Path | File Size | SHA-256 Digest | Audit Verification Role |
| :--- | :--- | :---: | :--- | :--- |
| **Phase C.4 Report** | [`reports/r3_phase_b/phase_c4_frozen_test_evaluation_report.md`](file:///<WORKDIR>/reports/r3_phase_b/phase_c4_frozen_test_evaluation_report.md) | 23,048 B | `e80ef61da928...` | Target report under scientific review |
| **Phase C.3.5 Audit** | [`reports/r3_phase_b/phase_c3_5_post_training_artifact_audit.md`](file:///<WORKDIR>/reports/r3_phase_b/phase_c3_5_post_training_artifact_audit.md) | 29,419 B | `0299fcf34db6...` | Checkpoint immutability & training audit record |
| **Phase C.3.4 Report** | [`reports/r3_phase_b/phase_c3_4_crash_recovery_report.md`](file:///<WORKDIR>/reports/r3_phase_b/phase_c3_4_crash_recovery_report.md) | 9,135 B | `ce774f35b2e0...` | Training recovery and scope fix record |
| **Command Log** | [`reports/r3_phase_b/command_log.md`](file:///<WORKDIR>/reports/r3_phase_b/command_log.md) | 179,328 B | Active file | Full execution history (Commands 1–153) |
| **Test Null Output** | [`pilot_out/R3/ml_a_test_null_results.csv`](file:///<WORKDIR>/pilot_out/R3/ml_a_test_null_results.csv) | 22,522 B | `1f126e887bec4555ed8bf1cabd6e1c4b47b263687538de3aedf67851143601c5` | 80 un-injected test star scores & false alarms |
| **Test Injection Output** | [`pilot_out/R3/ml_a_test_injection_results.csv`](file:///<WORKDIR>/pilot_out/R3/ml_a_test_injection_results.csv) | 64,888 B | `0e260b0d270070ba05a52c20bf97e0ee565bfa315233d3df208ea2159d92c622` | 239 test injection recovery outcomes |
| **Test Metrics Summary** | [`pilot_out/R3/ml_a_test_benchmark_metrics.json`](file:///<WORKDIR>/pilot_out/R3/ml_a_test_benchmark_metrics.json) | 4,264 B | `c65dedf759e19d13bd802f8a70db4a51ce1fb02a4293bf8ca594e89b2bd86e14` | Machine-readable metrics & bootstrap CIs |
| **Calibrated Thresholds** | [`pilot_out/R3/ml_a_thresholds.json`](file:///<WORKDIR>/pilot_out/R3/ml_a_thresholds.json) | 653 B | `5ec7324907bdb87b75265cd0be12da63f3ffc5979ed9a83d07de619e4c226ae6` | Pre-registered decision thresholds |
| **Frozen Weights** | [`artifacts/ml_a/weights-9bb8d30a/artifact.bin`](file:///<WORKDIR>/artifacts/ml_a/weights-9bb8d30a/artifact.bin) | 160,835 B | `fa6fedc7316425974ea75fcac6e51f2b460e87e1cc819d731ec2a169406285d2` | Evaluated PyTorch model checkpoint |
| **Evaluation Script** | [`scripts/evaluate_ml_a_test.py`](file:///<WORKDIR>/scripts/evaluate_ml_a_test.py) | 18,348 B | Active file | Phase C.4 evaluation implementation |
| **Training Script** | [`scripts/train_ml_a.py`](file:///<WORKDIR>/scripts/train_ml_a.py) | 20,835 B | Active file | Phase C.3.4 training driver implementation |
| **Evaluation Module** | [`src/tb/evaluation.py`](file:///<WORKDIR>/src/tb/evaluation.py) | 4,218 B | Active file | Strict comparator, CIs, period match logic |
| **Calibration Manifest**| [`reports/r3_phase_b/calibration_manifest.json`](file:///<WORKDIR>/reports/r3_phase_b/calibration_manifest.json) | 7,784 B | `173bc5b45f...` | Historical Phase B BLS/TLS validation baseline |

---

## 3. Claim-by-Claim Scientific Verification Table

Each claim made in the Phase C.4 report was audited against the code and raw data:

| # | Specific Report Claim (Phase C.4 Report) | Exact Location | Status | Detailed Scientific Finding & Evidence |
| :-: | :--- | :--- | :---: | :--- |
| **1** | *"Test split remained quarantined until the authorized final evaluation."* | Executive Summary, Section 1 | **SUPPORTED** | Verified in `targets_r3_split.csv` and `scripts/train_ml_a.py`. Test TICs were never read or loaded prior to Command 147. |
| **2** | *"ML-A weights and thresholds remained frozen during Phase C.4."* | Section 3.1 & Check 1–3 | **SUPPORTED** | Checkpoint binary (`fa6fedc7...`) and threshold JSON (`5ec73249...`) matched bit-for-bit before and after evaluation (Commands 146 & 148). |
| **3** | *"Test cohort consists of 80 stars and 239 injection trials."* | Section 5 | **SUPPORTED** | Concordance verified: 80 unique test stars in `split.csv`; 239 trials in `r3_injection_grid.csv` (79 stars with 3 trials, 1 star with 2 trials). |
| **4** | *"ML-A achieves 15.06% strict recall (36/239) at FAR 0.001 / 0.010."* | Table 1 | **SUPPORTED** | Exactly 36 of 239 rows in `ml_a_test_injection_results.csv` meet $S > 0.844281$ and $|\delta P|/P < 0.01$. Point recall = $36/239 = 0.150628$. |
| **5** | *"Clustered 95% bootstrap CI for strict recall @ FAR 0.01 is [10.55%, 19.58%]."* | Table 1 | **SUPPORTED** | Deterministic star-clustered bootstrap ($B=2,000$, seed `20261027`, ratio-of-sums percentile) verified in `ml_a_test_benchmark_metrics.json`. |
| **6** | *"ML-A achieves 18.83% strict recall (45/239) at FAR 0.050."* | Table 1 | **SUPPORTED** | Exactly 45 of 239 rows in `ml_a_test_injection_results.csv` meet $S > 0.755072$ and $|\delta P|/P < 0.01$. Point recall = $45/239 = 0.188285$. |
| **7** | *"Observed test false alarms are k=2/80 (2.50%) at tau=0.844281."* | Section 6.1 | **SUPPORTED** | Exactly 2 of 80 stars in `ml_a_test_null_results.csv` exceed $0.844281$. Clopper-Pearson 95% CI is $[0.30\%, 8.74\%]$. |
| **8** | *"Test false alarm stars are TIC 167341814 and TIC 258957811."* | Section 6.1, Line 139 | **UNSUPPORTED** | **Contradicted by data.** Actual false alarm stars in `ml_a_test_null_results.csv` are TIC 160066592 ($S=0.8782$) and TIC 802624530 ($S=0.8477$). |
| **9** | *"Direct BLS/TLS test-to-test comparison is BLOCKED."* | Section 7, Matrix | **SUPPORTED** | BLS and TLS were never evaluated on the quarantined test cohort in Phase B or C. Correctly marked BLOCKED in matrix. |
| **10** | *"Conclusion: ML-A does not outperform either BLS or TLS under controlled false alarm rates."* | Header (L9), L35, L193 | **PARTIALLY SUPPORTED** | **Overstated comparative claim.** While cross-cohort comparison with validation BLS (36.55%) is indicative, BLS/TLS test runs do not exist. Cannot be claimed as a definitive test benchmark. |
| **11** | *"Dual-view 1D CNN sensitivity gain is disconfirmed by empirical test results."* | Section 7.3, Line 195 | **PARTIALLY SUPPORTED** | Disconfirmed specifically for this frozen candidate extraction and threshold setting, but matched test baselines are required for formal disconfirmation. |
| **12** | *"Threshold tau=0.844281 provides an operational FAR of 0.1% or 1.0%."* | Implied in text | **UNSUPPORTED** | $N=80$ validation stars cannot resolve FAR below ~4.5%. Observed test FAR was 2.50%. Threshold does not guarantee nominal target. |

---

## 4. Test-Set Integrity & Quarantine Findings

The audit confirmed that the test set was handled with complete procedural integrity:
1. **Quarantine Maintenance:**
   - The test partition was established during Phase B using frozen seed `20261026` in [`targets_r3_split.csv`](file:///<WORKDIR>/targets_r3_split.csv).
   - Analysis of [`scripts/train_ml_a.py`](file:///<WORKDIR>/scripts/train_ml_a.py) lines 120–123 and 200–202 verified that explicit assertions prevented any test star from entering candidate mining, training batches, validation loss monitoring, or threshold calibration.
2. **Zero Information Leakage:**
   - Model weights were saved at `artifacts/ml_a/weights-9bb8d30a/artifact.bin` on 2026-10-28 21:28:08 local.
   - Test evaluation was executed in Command 147 on 2026-10-29 03:25:54 local.
   - SHA-256 hashes of model weights (`fa6fedc7...`) and threshold JSON (`5ec73249...`) matched bit-for-bit before and after test evaluation. Zero retraining occurred.
3. **Immutability of Historical Baselines:**
   - All 21 reference artifacts in [`reports/independent_r2_audit/integrity_checksums.csv`](file:///<WORKDIR>/reports/independent_r2_audit/integrity_checksums.csv) were audited via SHA-256 (Command 152). All 21 files match their canonical digests.
   - Historical baseline model weights (`artifacts/ml_a/weights-825896c7/artifact.bin`) match `77eaf1831c...`.
   - Frozen candidate caches v1 (`c2af578c...`) and v2 (`aac7fc30...`) match canonical hashes.

---

## 5. False Alarm Rate Calibration & Uncertainty Findings

### 5.1 Calibration Mechanics & Small-Sample Truncation
Under the pre-registered star-level threshold specification in [`src/tb/evaluation.py`](file:///<WORKDIR>/src/tb/evaluation.py) lines 39–100:
$$k_{\max} = \lfloor N \cdot \alpha \rfloor$$
For $N_{\mathrm{val}} = 80$ validation stars:
- For target $\alpha = 0.001$: $k_{\max} = \lfloor 80 \times 0.001 \rfloor = \lfloor 0.08 \rfloor = 0$.
- For target $\alpha = 0.010$: $k_{\max} = \lfloor 80 \times 0.010 \rfloor = \lfloor 0.80 \rfloor = 0$.
- For target $\alpha = 0.050$: $k_{\max} = \lfloor 80 \times 0.050 \rfloor = \lfloor 4.00 \rfloor = 4$.

When $k_{\max} = 0$, the algorithm cannot permit even a single false alarm without exceeding the target FAR ($1/80 = 1.25\% > 1.0\% > 0.1\%$). Consequently:
$$\tau = \max_{s \in \mathrm{Val}} S_{\mathrm{star}} = S_{(80)} = 0.8442808985710144$$
Because both $\alpha = 0.001$ and $\alpha = 0.010$ yield $k_{\max} = 0$, their calibrated thresholds are **mathematically identical**.

### 5.2 Crucial Distinctions in False Alarm Accounting
Scientific integrity requires strictly separating four distinct concepts that were occasionally conflated in report prose:

| Metric / Term | Formal Definition | Observed Value | Scientific Meaning |
| :--- | :--- | :---: | :--- |
| **Nominal Target FAR ($\alpha$)** | Pre-specified design target | `0.001` and `0.010` | Intended operational point; NOT an empirical measurement. |
| **Validation Sample FAR** | $k_{\mathrm{val}} / N_{\mathrm{val}}$ under strict comparator | $0 / 80$ ($0.0\%$) | Observed sample frequency on the 80 calibration stars. |
| **Validation 95% Confidence Bound** | Exact Clopper-Pearson upper bound | **$4.51\%$** | Statistical ceiling of true FAR based on observing $0/80$ null false alarms. |
| **Test Empirical FAR** | $k_{\mathrm{test}} / N_{\mathrm{test}}$ under strict comparator | $2 / 80$ (**$2.50\%$**) | Actual out-of-sample false alarm rate on the 80 test stars. |
| **Test 95% Confidence Interval** | Exact Clopper-Pearson interval | $[0.30\%, \, 8.74\%]$ | Statistical uncertainty of true population FAR given test results. |

### 5.3 The Meaning of `statistically_resolved: false`
In [`pilot_out/R3/ml_a_thresholds.json`](file:///<WORKDIR>/pilot_out/R3/ml_a_thresholds.json), targets 0.001 and 0.010 are explicitly tagged `"statistically_resolved": false`:
- A target FAR is statistically resolved if and only if $k_{\max} \ge 1$, meaning the sample size $N$ is large enough that observing $k_{\max}$ events corresponds to an empirical rate $\le \alpha$.
- For $N=80$, observing 0 false alarms does **not** prove that the true population FAR is $\le 0.1\%$ or $\le 1.0\%$.
- The observed test false alarm count ($k=2/80 = 2.50\%$) falls well within the validation 95% upper bound ($4.51\%$). This proves that the test outcome is statistically consistent with validation uncertainty, but confirms that **the threshold never guaranteed a 1% or 0.1% FAR**.

---

## 6. Recovery Metric Implementation & Concordance Audit

The mathematical definitions and data structures were verified against the raw evaluation outputs:

### 6.1 Matching Criteria
1. **Strict Period Recovery:**
   - Formula: $|P_{\mathrm{det}} - P_{\mathrm{true}}| / P_{\mathrm{true}} < 0.01$ and $S > \tau$.
   - Tested in `tb.evaluation.period_match(p_det, p_true, tol=0.01, aliases=(1.0,))`.
   - Verified that exactly 36 trials meet this condition at $\tau = 0.844281$ and 45 trials at $\tau = 0.755072$.
2. **Lenient Period Recovery:**
   - Formula: $\min_{a \in \{0.5, 1.0, 2.0\}} |P_{\mathrm{det}} - a \cdot P_{\mathrm{true}}| / (a \cdot P_{\mathrm{true}}) < 0.01$ and $S > \tau$.
   - Verified that exactly 54 trials meet this condition at $\tau = 0.844281$ and 70 trials at $\tau = 0.755072$.

### 6.2 Denominators and Clustered Bootstrap Design
- **Total Test Injections ($N = 239$):**
  - Exactly 79 test stars have 3 valid injection trials ($79 \times 3 = 237$).
  - Exactly 1 test star has 2 valid injection trials (TIC 150079374: trial 2 was rejected as unphysical during Phase B).
  - Total trials = $237 + 2 = 239$.
- **Cluster Bootstrap Implementation:**
  - Evaluated via `cluster_bootstrap_recall` in [`scripts/evaluate_ml_a_test.py`](file:///<WORKDIR>/scripts/evaluate_ml_a_test.py).
  - Resampling unit: Target star TIC ID (`tic`), preserving full intra-star noise correlation.
  - Estimator: Ratio-of-sums $\hat{R}^{(b)} = K^{(b)} / N^{(b)}$, appropriately weighting the 79 three-trial stars and 1 two-trial star.
  - Replicate count: $B = 2,000$; seed: `20261027`.
  - Concordance: Point estimates and bootstrap percentile bounds in `pilot_out/R3/ml_a_test_benchmark_metrics.json` match the CSV records bit-for-bit.

---

## 7. The BLS/TLS Comparison: Critical Epistemological Analysis

The central scientific vulnerability of the Phase C.4 report lies in Section 7 and its executive conclusions regarding the comparison between ML-A, BLS, and TLS.

### 7.1 What the Evidence Actually Shows
1. **ML-A on Test Cohort ($N_{\mathrm{test}}=80$ stars, 239 injections):**
   - Empirical FAR: $2.50\%$ (at $\tau=0.844281$) and $3.75\%$ (at $\tau=0.755072$).
   - Strict Recall: **$15.06\%$** (FAR 0.01) and **$18.83\%$** (FAR 0.05).
2. **BLS on Validation Cohort ($N_{\mathrm{val}}=80$ stars, 238 injections):**
   - Empirical FAR: $1.25\%$ (at $\tau=6.727$) and $5.00\%$ (at $\tau=6.300$).
   - Strict Recall: **$36.55\%$** (FAR 0.01) and **$40.34\%$** (FAR 0.05).
3. **TLS on Validation Cohort ($N_{\mathrm{val}}=80$ stars, 238 injections):**
   - Empirical FAR: $1.25\%$ (at $\tau=11.074$) and $5.00\%$ (at $\tau=8.063$).
   - Strict Recall: **$32.77\%$** (FAR 0.01) and **$47.06\%$** (FAR 0.05).
4. **BLS and TLS on Test Cohort:**
   - **NOT RUN (`BLOCKED`).**

### 7.2 Epistemological Flaw: Asymmetric Cohort Benchmarking
The Phase C.4 report matrix explicitly flags test-set BLS/TLS as `BLOCKED`. However, the prose conclusions state:
> *"ML-A does not outperform BLS or TLS. In fact, ML-A recovers less than half the transit signals detected by standard matched filtering algorithms at comparable operating false alarm rates."* (Section 7.3)

Scientifically, this claim is **NOT RIGOROUSLY SUPPORTED AS A DEFINITIVE BENCHMARK FINDING**:
- **Cohort Disconnection:** Comparing ML-A on the test set to BLS/TLS on the validation set evaluates different algorithms on different stars and different injection trials.
- **Sample Variance:** In small astronomical cohorts ($N=80$), stellar noise, flare rates, and rotational modulation can vary between splits despite stratified sampling.
- **Missing Symmetrical Validation Point:** ML-A's recall was never computed on the validation split injections. Thus, there is **zero overlap** in the evaluated cohorts:
  - BLS/TLS have validation metrics, but no test metrics.
  - ML-A has test metrics, but no validation metrics.

### 7.3 What CAN Be Scientifically Claimed
A rigorous, peer-reviewed paper can state:
> *"Indicative cross-cohort comparisons demonstrate that ML-A's test-set recovery recall (15.06% at empirical FAR 2.5%) is less than half the recall achieved by classical matched filters on an identically prepared Sector 14 validation cohort (36.55% for BLS and 32.77% for TLS). While this suggests that the baseline dual-view CNN underperforms classical filters under similar observational conditions, a definitive head-to-head benchmark requires evaluating all three detectors on the identical test cohort."*

---

## 8. Specific Report Corrections & Proposed Wording

To ensure complete scientific accuracy, the following sentences in [`reports/r3_phase_b/phase_c4_frozen_test_evaluation_report.md`](file:///<WORKDIR>/reports/r3_phase_b/phase_c4_frozen_test_evaluation_report.md) must be amended:

### Correction 1: Report Header (Line 9)
- **Current Text:**
  ```markdown
  **Scientific Determination:** **REPORTABLE BENCHMARK RESULT — ML-A DOES NOT OUTPERFORM BLS OR TLS**
  ```
- **Proposed Replacement:**
  ```markdown
  **Scientific Determination:** **METHODOLOGICALLY VALID BENCHMARK — ML-A EXHIBITS SUBSTANTIALLY LOWER SENSITIVITY THAN VALIDATION BASELINES, PENDING MATCHED TEST EXECUTION**
  ```

### Correction 2: Executive Summary Conclusion (Line 35)
- **Current Text:**
  ```markdown
  Conclusion: ML-A does not outperform either BLS or TLS under controlled false alarm rates. ML-A's test recall (15.06% at FAR 0.01; 18.83% at FAR 0.05) is less than half that of BLS and TLS.
  ```
- **Proposed Replacement:**
  ```markdown
  Conclusion: Cross-cohort comparisons show that ML-A's test recall (15.06% at FAR 0.01; 18.83% at FAR 0.05) is substantially lower than the validation-set recall of BLS (36.55%) and TLS (32.77%). However, because BLS and TLS test evaluations were quarantined and not executed, this comparison is indicative rather than a definitive matched test benchmark.
  ```

### Correction 3: False Alarm Star Metadata (Section 6.1, Line 139)
- **Current Text:**
  ```markdown
  When applied to the independent 80 test stars, exactly 2 stars produced maximum false-alarm candidate scores exceeding 0.844281 (TIC 167341814: S=0.8870; TIC 258957811: S=0.8654). This yields an empirical test FAR of 2.50%...
  ```
- **Proposed Replacement:**
  ```markdown
  When applied to the independent 80 test stars, exactly 2 stars produced maximum false-alarm candidate scores exceeding 0.844281: TIC 160066592 (S=0.8782, P=3.74 d) and TIC 802624530 (S=0.8477, P=0.87 d). (At tau=0.755072, a third star, TIC 302669252 with S=0.7872, P=1.98 d, also triggers). This yields an empirical test FAR of 2.50%...
  ```

### Correction 4: Scientific Superiority Conclusion (Section 7.3, Lines 192–195)
- **Current Text:**
  ```markdown
  ML-A does not outperform BLS or TLS. In fact, ML-A recovers less than half the transit signals detected by standard matched filtering algorithms at comparable operating false alarm rates. The hypothesis that standard dual-view 1D CNN architectures provide immediate sensitivity gains over matched filters on real TESS Sector 14 photometry is disconfirmed by these empirical test results.
  ```
- **Proposed Replacement:**
  ```markdown
  The empirical evidence indicates that the baseline dual-view ML-A architecture underperforms classical matched filters on Sector 14 data, achieving test recall less than half the validation recall of BLS and TLS. However, because test-set evaluations for BLS and TLS remain blocked under the frozen protocol, formal confirmation of this performance deficit on the identical test cohort represents critical future work prior to publication.
  ```

---

## 9. Comprehensive Scientific Limitations to Disclose

A transparent research paper must explicitly state the following limitations:
1. **Limited Sample Size for False Alarm Calibration ($N=80$):**
   - An 80-star calibration split cannot resolve false alarm rates below $\sim 4.5\%$ ($1 - 0.05^{1/80}$).
   - The operating threshold $\tau = 0.844281$ does not guarantee a true 1% or 0.1% population FAR; observing $2/80$ false alarms on the test set demonstrates this empirical variance.
2. **Synthetic Injections vs Confirmed Real Exoplanets:**
   - Synthetic transit injections assume idealized limb-darkened transit models (BATMAN) injected into authentic noise.
   - They do not account for starspot crossings, transit timing variations (TTVs), or blend scenarios that affect authentic planet populations.
3. **Candidate Peak Bottleneck in ML-A:**
   - ML-A is not an end-to-end detector; it is a CNN classifier conditioned on the top 5 BLS candidate periods.
   - If BLS fails to place the true transit period within its top 5 peaks, ML-A has zero mathematical probability of recovering the signal.
4. **Unlabeled Presumed-Negative Candidate Distractors:**
   - Training distractors were mined from un-injected stars under the assumption that these stars host no transiting planets.
   - While known TOIs were removed during Phase A QC, undiscovered low-SNR transits or background eclipsing binaries could contaminate the negative training sample.
5. **Absence of Saved Raw Validation Candidate Scores:**
   - As documented in Phase C.3.5, individual candidate scores for validation stars were not persisted to disk during training.
   - While the calibrated thresholds and confidence intervals are mathematically verified, independent post-hoc threshold recalibration requires running model inference on the validation light curves.

---

## 10. Prioritized Phase D.1 Research Plan

Before writing the final research paper, the following prioritized steps should be executed:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       PRIORITIZED PHASE D.1 WORK PLAN                       │
├─────────────────────────────────────────────────────────────────────────────┤
│ 1. [CRITICAL] Matched Test Baseline Execution:                              │
│    - Author an explicit pre-registration document for evaluating BLS and    │
│      TLS on the 80 test stars (nulls and 239 injections).                   │
│    - Run BLS and TLS using frozen 0.5-day biweight detrending.              │
│    - Compute matched test-set recall and test-set FAR for BLS and TLS.      │
│                                                                             │
│ 2. [HIGH] Matched Validation Evaluation for ML-A:                           │
│    - Evaluate frozen ML-A on the 238 validation injections.                 │
│    - Provides a direct validation-to-validation comparison with existing    │
│      Phase B BLS/TLS baselines.                                             │
│                                                                             │
│ 3. [MEDIUM] Candidate Generation Bottleneck Analysis:                       │
│    - Measure what fraction of missed injections had their true period       │
│      present in the BLS top 5 peaks.                                        │
│    - Disentangle BLS candidate extraction failures from CNN classification  │
│      failures.                                                              │
│                                                                             │
│ 4. [MEDIUM] Astronomical Investigation of Test False Alarms:                │
│    - Inspect the light curves of TIC 160066592 and TIC 802624530.           │
│    - Characterize the physical origin of high CNN scores (stellar rotation, │
│      pulsations, unflagged instrumental artifacts).                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 11. Immutability Affirmation: What Was Not Run and What Was Not Changed

In strict adherence to the audit mandate:
- **Zero Retraining:** Model weights were not modified, fine-tuned, or re-trained.
- **Zero Test Re-Runs:** The test cohort was not re-scored, re-injected, or re-evaluated.
- **Zero BLS/TLS Test Execution:** BLS and TLS were **NOT** executed on the test cohort in this phase.
- **Zero File Overwrites:** No existing evaluation CSVs, JSON summaries, configs, manifests, or historical reports were altered or overwritten.
- **Zero Staging in Git:** `git diff --cached` remains exactly **0 bytes**.
- **Audit Logging:** All read-only audit commands (Commands 151–153) were logged in [`reports/r3_phase_b/command_log.md`](file:///<WORKDIR>/reports/r3_phase_b/command_log.md).

