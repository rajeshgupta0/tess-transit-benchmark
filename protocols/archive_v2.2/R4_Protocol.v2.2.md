# EXOAI-TESS — Phase R4 Confirmatory Experimental Protocol

**Document Title:** Phase R4 Confirmatory Experimental Protocol  
**Document Target:** Authoritative Confirmatory Benchmark Specification for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Protocol Version:** 2.2.0 (Statistical Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.1.0: `protocols/archive_v2.1/R4_Protocol.v2.1.md`  
- Version 2.0.0: `protocols/archive_v1/R4_Protocol.v1.md`  

---

## 1. Locked Research Identity & Foundational Architecture

### 1.1 Frozen Research Title
*Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves.*

### 1.2 Research Question
> *Does a deep convolutional neural network (ML-A), operating downstream of a classical candidate-generation frontend, improve strict transit recovery over classical matched-filtering baselines (BLS, TLS) when evaluated on an identical, quarantined test cohort at pre-calibrated, matched false-alarm rates?*

### 1.3 Core Research Gap (Gap v2.1)
> *A blind-search comparison of classical matched filters (BLS and TLS) and deep learning transit detectors using shared real-noise presumed-negative controls and controlled detrending, evaluated rigorously as a function of stellar and instrumental noise, remains insufficiently characterized in the astronomical literature.*

### 1.4 Five Foundational Scientific Contributions (C1–C5)
1. **C1 — Blind-Search Recovery Comparison:** An apples-to-apples sensitivity evaluation where AI and classical detectors operate as blind periodic transit finders across identical detrended light curves, rather than classifying idealized ground-truth phase folds.
2. **C2 — Controlled Detrending Analysis:** Systematic quantification of transit depth attenuation and recovery sensitivity under oracle-masked versus unmasked moving biweight filters and duration-adaptive filtering.
3. **C3 — Shared Real-Noise Presumed-Negative Null:** Rigorous calibration of decision thresholds and empirical false-alarm rates using identical un-injected quiet stars, preventing optimistic or mismatched false-positive baselines.
4. **C4 — Noise-Conditional Sensitivity:** Empirical mapping of recovery completeness across white-noise ($\sigma_w$), red-noise ($\sigma_r$), and signal-to-noise ($S_r$) regimes using the Pont, Zucker, & Queloz (2006) formulation and star-clustered logistic regression.
5. **C5 — Practical Detector-Selection Guidance:** An evidence-backed operational matrix defining specific observational regimes where deep learning candidate ranking outperforms, complements, or is superseded by classical matched filtering.

> [!IMPORTANT]
> **Scientific Protocol Standard:** This document constitutes a **pre-specified, hashed protocol**. In accordance with scientific research governance, exploratory benchmark results (Sector 14 exploratory, Sector 15 exploratory, and Phase B1 detrending) cannot support confirmatory claims. Phase R4 is the sole confirmatory cohort for this investigation.

---

## 2. Hypothesis Architecture & Formal Confirmatory Definitions

### 2.1 Formal Confirmatory Hypothesis 1 (F-H1): ML-A v2 vs. BLS
- **Substantive Claim:** The deep learning classifier (ML-A v2), operating downstream of a BLS candidate proposal engine, achieves superior strict transit recovery relative to the classical Box Least Squares (BLS) Top-1 baseline on the independent R4 confirmatory cohort at the pre-calibrated nominal False Alarm Rate of 0.05.
- **Statistical Formulations:**
  $$\mathcal{H}_{0,1}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{BLS}) \le 0$$
  $$\mathcal{H}_{1,1}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{BLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{BLS}}$ (percentage points).
- **Primary Hypothesis Test:** Host-Clustered Paired Permutation Test ($P_{\text{perm}} = 10,000$ sign-flip permutations, PRNG seed `20261108`, clustering unit `tic`).
- **Superiority $p$-Value:** Exact finite-sample one-sided permutation $p$-value:
  $$p_{\text{perm, sup}} = \frac{1 + \sum_{p=1}^{P_{\text{perm}}} \mathbb{I}\left( T^{(p)} \ge T_{\text{obs}} \right)}{P_{\text{perm}} + 1}$$
- **Effect Size & Uncertainty Estimation:** 2,000-replicate host-clustered ratio-of-sums bootstrap 95% confidence interval ($B = 2,000$, seed `20261108`, unit `tic`): $\text{CI}_{95} = [\Delta_{(50)}, \Delta_{(1950)}]$.
- **Confirmatory Superiority Criterion:** $\mathcal{H}_{0,1}$ is rejected in favor of $\mathcal{H}_{1,1}$ if and only if $p_{\text{perm, sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Test:** Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.2 Formal Confirmatory Hypothesis 2 (F-H2): ML-A v2 vs. TLS
- **Substantive Claim:** The deep learning classifier (ML-A v2), operating downstream of a BLS candidate proposal engine, achieves superior strict transit recovery relative to the Transit Least Squares (TLS) Top-1 baseline on the independent R4 confirmatory cohort at the pre-calibrated nominal False Alarm Rate of 0.05.
- **Statistical Formulations:**
  $$\mathcal{H}_{0,2}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) \le 0$$
  $$\mathcal{H}_{1,2}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{TLS}}$ (percentage points).
- **Primary Hypothesis Test:** Host-Clustered Paired Permutation Test ($P_{\text{perm}} = 10,000$ sign-flip permutations, PRNG seed `20261108`, clustering unit `tic`).
- **Superiority $p$-Value:** Exact finite-sample one-sided permutation $p$-value:
  $$p_{\text{perm, sup}} = \frac{1 + \sum_{p=1}^{P_{\text{perm}}} \mathbb{I}\left( T^{(p)} \ge T_{\text{obs}} \right)}{P_{\text{perm}} + 1}$$
- **Effect Size & Uncertainty Estimation:** 2,000-replicate host-clustered ratio-of-sums bootstrap 95% confidence interval ($B = 2,000$, seed `20261108`, unit `tic`): $\text{CI}_{95} = [\Delta_{(50)}, \Delta_{(1950)}]$.
- **Confirmatory Superiority Criterion:** $\mathcal{H}_{0,2}$ is rejected in favor of $\mathcal{H}_{1,2}$ if and only if $p_{\text{perm, sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Test:** Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.3 Hypothesis Families & Multiplicity Control
Multiplicity is controlled separately within each pre-specified hypothesis family using the Holm-Bonferroni step-down procedure:

1. **Family 1 (Primary Confirmatory Family — FWER $\alpha = 0.05$):**
   - Members: **F-H1** (ML-A v2 vs. BLS Top-1 @ FAR 0.05) and **F-H2** (ML-A v2 vs. TLS Top-1 @ FAR 0.05).
   - Multiplicity Adjustment: Ordered permutation $p$-values $p_{(1)} \le p_{(2)}$.
     - If $p_{(1)} \le 0.025$ ($\alpha / 2$), reject $\mathcal{H}_{0,(1)}$.
     - If $\mathcal{H}_{0,(1)}$ is rejected, test $p_{(2)} \le 0.05$ ($\alpha / 1$).
     - If $p_{(1)} > 0.025$, neither null hypothesis is rejected.

2. **Family 2 (Secondary / Robustness Family — FWER $\alpha = 0.05$):**
   - Members:
     - **F-H3:** ML-A v2 vs. BLS under Lenient Top-1 period recovery (harmonics $0.5\times, 1.0\times, 2.0\times$) @ nominal FAR 0.05.
     - **F-H4:** ML-A v2 vs. TLS under Lenient Top-1 period recovery (harmonics $0.5\times, 1.0\times, 2.0\times$) @ nominal FAR 0.05.
     - **F-H5:** ML-A v2 vs. BLS under Strict Top-1 period recovery @ nominal FAR 0.01.
     - **F-H6:** ML-A v2 vs. TLS under Strict Top-1 period recovery @ nominal FAR 0.01.
   - Multiplicity Adjustment: 4-step Holm-Bonferroni adjustment with thresholds $\alpha/4 = 0.0125, \alpha/3 = 0.0167, \alpha/2 = 0.025, \alpha = 0.05$.

3. **Family 3 (Empirically FAR-Matched Family — FWER $\alpha = 0.05$):**
   - Members:
     - **F-H7:** ML-A v2 vs. BLS under Strict Top-1 recovery at B2-calibrated FAR-matched threshold (5.01% empirical FAR).
     - **F-H8:** ML-A v2 vs. TLS under Strict Top-1 recovery at B2-calibrated FAR-matched threshold (5.01% empirical FAR).
   - Multiplicity Adjustment: 2-step Holm-Bonferroni adjustment ($\alpha/2 = 0.025, \alpha = 0.05$).

### 2.4 Provenance Audit of Symbolic Labels
The substantive hypotheses, mathematical endpoints, paired permutation tests, and Holm correction logic were originally specified in `reports/phase1_experimental_design.md` (Section 5.1), `protocols/sector15_r4_experimental_protocol.md` (Section 4), and `reports/r3_phase_b/manuscript.md` (Section 1). The literal alphanumeric identifiers **F-H1** and **F-H2** designate Formal Confirmatory Hypothesis 1 and Formal Confirmatory Hypothesis 2 respectively. Their definitions, endpoints, test statistics, and family memberships are 100% recovered from authoritative project records without assumption or alteration.

---

## 3. Frozen Models, Checkpoints, and Operating Points

### 3.1 Neural Network Checkpoints & Verified CFG-12 Configuration
- **Confirmatory Evaluated Model (ML-A v2):**
  - Checkpoint Path: `artifacts/ml_a/weights-v2-selected/artifact.bin`
  - Cryptographic Checksum (SHA-256): `2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2`
  - Architecture: Dual-branch 1D convolutional neural network (Global View: 201 bins; Local View: 61 bins).
  - **Authoritative CFG-12 Training Hyperparameters (Verified from `configs/ml_a_v2/cfg_12.json`):**
    - Loss Formulation: Focal Classification Loss + Pairwise Margin Ranking Loss
    - Focal Loss Parameters: Focusing parameter $\gamma_{\text{focal}} = 2.0$, class-weighting factor $\alpha_{\text{focal}} = 0.25$
    - Pairwise Margin Ranking Loss Weight: $\lambda_{\text{rank}} = 0.5$
    - Ranking Margin: $\text{margin} = 1.0$
    - Optimization: AdamW optimizer, initial learning rate $\eta = 1 \times 10^{-3}$, weight decay $1 \times 10^{-4}$
    - Regularization: Dropout rate $p_{\text{drop}} = 0.20$
    - Training Schedule: 25 epochs, batch size 64, deterministic random seed 42
    - Validation Performance (Epoch 9 Selection): Strict Top-1 recovery $113 / 238$ ($47.48\%$), Top-5 recovery $163 / 238$ ($68.49\%$), candidate classification accuracy $86.55\%$
- **Historical Baseline Model (ML-A v1 — Preserved Pristine):**
  - Checkpoint Path: `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin`
  - Cryptographic Checksum (SHA-256): `efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c`
  - Governance Directive: Preserved strictly read-only; never overwritten, re-evaluated, or deployed for confirmatory evaluation.

### 3.2 Detection Operating Points & Decision Thresholds
The following detection thresholds are frozen prior to R4 evaluation:

| Detector | Operating Point Descriptor | Detection Threshold ($\tau$) | Calibration Provenance | Target Empirical FAR |
| :--- | :--- | :---: | :--- | :---: |
| **BLS** | Nominal Operating Point | $\text{SDE} \ge 6.300237$ | R3 Presumed-Negative Quiet Stars | 5.00% |
| **TLS** | Nominal Operating Point | $\text{SDE} \ge 8.063254$ | R3 Presumed-Negative Quiet Stars | 5.00% |
| **ML-A v2** | Nominal Operating Point | $\text{Score} \ge 0.755072$ | R3 Presumed-Negative Quiet Stars | 5.00% |
| **ML-A v2** | Strict Operating Point | $\text{Score} \ge 0.887625$ | R3 Presumed-Negative Quiet Stars | 1.00% |
| **ML-A v2** | B2-Calibrated Matched Point | $\text{Score} \ge 0.701942$ | Remediation B2 Calibration Controls | 5.01% (Observed) |

---

## 4. Confirmatory Target Cohort & Data Governance

### 4.1 Cohort Architecture & Minimum Sample Size
- **Minimum Confirmatory Host Stars:** $M \ge 160$ independent quiet TESS targets.
- **Minimum Presumed-Negative Controls:** $C \ge 160$ independent un-injected quiet stars.
- **Total R4 Star Targets:** $\ge 320$ stars total.
- **Physical Injections per Star:** 1 to 3 realistic planetary transits per host star (target total injections $N \approx 470$–$480$ trials).
- **Physical Parameter Bounds:**
  - Orbital Period: $1.0 \le P \le 12.0$ days
  - Planet Radius: $1.0 \le R_p \le 4.0 \, R_\oplus$
  - Impact Parameter: $0.0 \le b \le 0.85$
  - Target Depth: $200 \le \delta \le 3000$ ppm

### 4.2 Light Curve Detrending Specification
- **Algorithm:** Robust moving biweight filter via `wotan`.
- **Window Length:** Unmasked $0.5$-day window ($12.0$ hours).
- **Cadence:** Standard TESS SPOC 2-minute cadence ($120$ seconds).
- **Flux Type:** Pre-search Data Conditioning Simple Aperture Photometry (`pdcsap_flux`).
- **Quality Masking:** Hard bitmask filtering removing all quality flags $> 0$ (momentum dumps, Earth/Moon stray light, cosmic ray hits).

### 4.3 Control Cohort Separation Governance
- **Remediated B2 Cohort Isolation:**
  - Calibration Cohort: Exactly 539 controls (500 original + 39 reclassified Sector 15 controls). Used strictly for exploratory calibration.
  - Evaluation Cohort: Exactly 500 untouched controls (461 original + 39 newly acquired replacements). Preserved with zero Sector 15 contamination.
- **R4 Control Cohort Invariants:**
  - Exactly 160 independent un-injected quiet stars acquired concurrently with R4 injection hosts.
  - Split deterministically into 80 R4 Calibration Controls and 80 R4 Evaluation Controls using PRNG seed `20261108`.
  - **NO R4 controls shall be used to tune, calibrate, or adjust detection thresholds for any confirmatory hypothesis.** The B2-calibrated threshold ($0.701942$) and nominal thresholds remain frozen.
  - The 80 R4 Calibration Controls are designated solely for the exploratory, non-confirmatory domain drift diagnostic metric (F-D1).

---

## 5. Execution Pipeline Integrity & Quarantine Directive

### 5.1 Strict Data Quarantine
1. **R3 Test Partition Quarantine:** The 80 stars and 239 injection trials of the Sector 14 R3 test partition remain strictly quarantined. Zero read, evaluation, or tuning operations shall access R3 test data.
2. **R4 Pre-Acquisition Freeze:** No astronomical target search, light curve download, injection generation, or pipeline execution for Phase R4 shall begin until this protocol suite is cryptographically verified, hashed, and locked.
3. **Execution Script Isolation:** R4 execution scripts shall read frozen configuration files directly and shall not contain hard-coded threshold adjustments or heuristic overrides.
