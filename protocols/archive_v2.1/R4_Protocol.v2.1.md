# EXOAI-TESS — Phase R4 Confirmatory Experimental Protocol

**Document Title:** Phase R4 Confirmatory Experimental Protocol  
**Document Target:** Authoritative Confirmatory Benchmark Specification for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Protocol Version:** 2.1.0 (Targeted Consistency Correction Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival Reference:** `protocols/archive_v1/R4_Protocol.v1.md`  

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
- **Primary Test:** 2,000-replicate star-clustered bootstrap ($B = 2,000$, seed `20261108`, resampling unit `tic`).
- **Superiority $p$-Value:** Empirical bootstrap one-sided $p$-value testing $\mathcal{H}_{0,1}$:
  $$p_{\text{boot, sup}} = \frac{1 + \sum_{b=1}^B \mathbb{I}(\Delta^{(b)} \le 0)}{B + 1}$$
- **Superiority Criterion:** $\mathcal{H}_{0,1}$ is rejected in favor of $\mathcal{H}_{1,1}$ if and only if $p_{\text{boot, sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Test:** Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.2 Formal Confirmatory Hypothesis 2 (F-H2): ML-A v2 vs. TLS
- **Substantive Claim:** The deep learning classifier (ML-A v2), operating downstream of a BLS candidate proposal engine, achieves superior strict transit recovery relative to the Transit Least Squares (TLS) Top-1 baseline on the independent R4 confirmatory cohort at the pre-calibrated nominal False Alarm Rate of 0.05.
- **Statistical Formulations:**
  $$\mathcal{H}_{0,2}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) \le 0$$
  $$\mathcal{H}_{1,2}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{TLS}}$ (percentage points).
- **Primary Test:** 2,000-replicate star-clustered bootstrap ($B = 2,000$, seed `20261108`, resampling unit `tic`).
- **Superiority $p$-Value:** Empirical bootstrap one-sided $p$-value testing $\mathcal{H}_{0,2}$:
  $$p_{\text{boot, sup}} = \frac{1 + \sum_{b=1}^B \mathbb{I}(\Delta^{(b)} \le 0)}{B + 1}$$
- **Superiority Criterion:** $\mathcal{H}_{0,2}$ is rejected in favor of $\mathcal{H}_{1,2}$ if and only if $p_{\text{boot, sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Test:** Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.3 Hypothesis Families & Multiplicity Control
Multiplicity is controlled separately within each pre-specified hypothesis family using the Holm-Bonferroni step-down procedure:

1. **Family 1 (Primary Confirmatory Family — FWER $\alpha = 0.05$):**
   - Members: **F-H1** (ML-A v2 vs. BLS Top-1 @ FAR 0.05) and **F-H2** (ML-A v2 vs. TLS Top-1 @ FAR 0.05).
   - Multiplicity Adjustment: Ordered $p$-values $p_{(1)} \le p_{(2)}$.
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
The substantive hypotheses, mathematical endpoints, paired bootstrap tests, and Holm correction logic were originally specified in `reports/phase1_experimental_design.md` (Section 5.1), `protocols/sector15_r4_experimental_protocol.md` (Section 4), and `reports/r3_phase_b/manuscript.md` (Section 1). The literal alphanumeric identifiers **F-H1** and **F-H2** designate Formal Confirmatory Hypothesis 1 and Formal Confirmatory Hypothesis 2 respectively. Their definitions, endpoints, test statistics, and family memberships are 100% recovered from authoritative project records without assumption or alteration.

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

| Detector | Operating Mode | Decision Threshold ($\tau$) | Source Cohort & Sample Size | Calibration False Alarm Rate |
| :--- | :--- | :---: | :--- | :---: |
| **BLS** | Nominal FAR = 0.01 | **6.727117** | R3 Validation ($N = 80$ stars) | 1 / 80 (1.25%) |
| **BLS** | Nominal FAR = 0.05 | **6.300237** | R3 Validation ($N = 80$ stars) | 4 / 80 (5.00%) |
| **BLS** | Nominal FAR = 0.10 | **5.632707** | R3 Validation ($N = 80$ stars) | 8 / 80 (10.00%) |
| **TLS** | Nominal FAR = 0.01 | **11.073808** | R3 Validation ($N = 80$ stars) | 1 / 80 (1.25%) |
| **TLS** | Nominal FAR = 0.05 | **8.063254** | R3 Validation ($N = 80$ stars) | 4 / 80 (5.00%) |
| **TLS** | Nominal FAR = 0.10 | **7.359650** | R3 Validation ($N = 80$ stars) | 8 / 80 (10.00%) |
| **ML-A v2** | Nominal FAR = 0.01 | **0.844281** | R3 Validation ($N = 80$ stars) | 0 / 80 (0.00%*) |
| **ML-A v2** | Nominal FAR = 0.05 | **0.755072** | R3 Validation ($N = 80$ stars) | 3 / 80 (3.75%) |
| **ML-A v2** | Nominal FAR = 0.10 | **0.690467** | R3 Validation ($N = 80$ stars) | 8 / 80 (10.00%) |
| **ML-A v2** | B2-Calibrated FAR-Matched | **0.701942** | B2 Calibration ($N = 459$ pure controls) | 23 / 459 (5.01089%) |

*\*Note on ML-A nominal FAR 0.01:* Due to finite sample quantization ($1/80 = 1.25\% > 1.0\%$), the nominal 0.01 threshold maps to the maximum order statistic on R3 validation nulls.

### 3.3 Operating Point Governance & Policy
1. **Separation of Calibration and Evaluation:**
   - Decision thresholds $\tau$ must NEVER be calibrated, re-tuned, or adjusted on B2 evaluation controls, Sector 15 controls, or R4 controls (neither R4 calibration nor R4 evaluation controls).
   - B2 calibration controls ($N = 539$, containing 459 pure controls) are used strictly for establishing the empirically matched threshold $\tau_{\text{matched}} = 0.7019420862197876$. This threshold is immutable.
2. **Three-Way Comparison Categorization:**
   - **Nominal Operating Point:** BLS ($6.300237$), TLS ($8.063254$), ML-A ($0.755072$).
   - **Empirically FAR-Matched:** ML-A evaluated at $\tau = 0.701942$ matching empirical $5.01\%$ false positive rate.
   - **Independent Empirical FAR Evaluation:** Evaluated on the untouched B2 evaluation cohort ($N = 500$) and R4 evaluation controls ($N = 80$).
3. **Prohibition of Equivalence Claims:**
   - It is strictly forbidden to claim that nominal thresholds guarantee identical empirical false alarm rates across distinct observational sectors. Empirical false alarm rates must be reported with exact 95% Clopper-Pearson confidence intervals.

---

## 4. Confirmatory R4 Cohort Design & Target Curation

### 4.1 Cohort Architecture & Scale Requirements
The confirmatory R4 cohort must satisfy the following minimum scale:
- **Independent Host Stars:** Minimum **160 unique, non-overlapping target stars** dedicated to synthetic transit injection.
- **R4 Control Stars:** Exactly **160 un-injected quiet stars** (partitioned star-disjointly into 80 calibration controls and 80 evaluation controls).
- **Total R4 Stellar Sample:** Minimum **320 unique stars** acquired from an untouched TESS sector.
- **Target Sector:** Fresh, untouched TESS sector drawn from Sector 16 or later near the Northern Continuous Viewing Zone (Northern CVZ, ecliptic latitude $\beta > 78^\circ$, e.g., Sector 16).

### 4.2 Photometric Data Specifications
- **Data Product:** NASA TESS SPOC 2-minute high-cadence Target Pixel File / Light Curve data.
- **Flux Type:** Pre-search Data Conditioning Simple Aperture Photometry (`pdcsap_flux`).
- **Quality Bitmask:** Standard SPOC hard quality bitmask `17087` (filtering cosmic rays, momentum dumps, stray Earth/Moon light, and severe detector anomalies).

### 4.3 Target Quality Control (QC) Gates
Every acquired light curve must satisfy the locked R2/R3 QC waterfall:
1. **Magnitude Gate:** $8.0 \le T_{\text{mag}} \le 13.0$ (finite, non-null in TIC v8.2).
2. **Cadence Count Gate:** $N_{\text{valid}} \ge 10,000$ valid, finite photometric observations.
3. **Cadence Completeness Gate:** Valid fraction $\text{vf} = N_{\text{valid}} / N_{\text{expected}} \ge 0.80$ ($80.0\%$ completeness over sector baseline).
4. **Data Gap Gate:** Maximum unobserved gap $\le 6.0$ consecutive days (accommodates normal $\approx 1$-day perigee downlink).
5. **Photometric Regularity:** Strictly monotonic timestamps ($\Delta t > 0$) and positive median flux ($\text{median}(f) > 0$).
6. **Astrophysical Exclusion Filter:** Pre-screened against NASA Exoplanet Archive and TESS TOI releases. Stars hosting confirmed planets, cataloged TOIs, high-amplitude variables ($> 0.1$ mag), or known eclipsing binaries are strictly excluded.

### 4.4 Synthetic Transit Injection Protocol
- **Injection Density:** 1 to 3 synthetic transit signals injected per host star across the $\ge 160$ host stars, yielding $\ge 320$ planned injection trials.
- **Transit Synthesis Engine:** Analytic Mandel & Agol (2002) model via BATMAN (Kreidberg 2015) with quadratic limb darkening coefficients $[u_1, u_2] = [0.40, 0.25]$.
- **Parameter Distributions:**
  - Orbital Period: $P \in [0.5, 13.0]$ days (log-uniform distribution).
  - Target Signal-to-Red-Noise: $S_r \in [3.0, 20.0]$ (log-uniform distribution, calibrated via Pont et al. 2006 red-noise formulation).
  - Impact Parameter: $b \in [0.0, 0.8]$ (uniform distribution).
  - Radius Ratio: $k \equiv R_p / R_\star \in [0.01, 0.30]$ (uniform distribution).
  - Transit Epoch: $t_0 \in [t_{\min}, t_{\min} + P]$ (uniform distribution).
- **Physical Validity & Rejection Protocol:**
  - Orbital physics gate: Semi-major axis $a / R_\star > 1 + k$.
  - Geometric transit gate: $b < a / R_\star$.
  - Limb-darkened transit depth fidelity: Realized numerical depth $d = 1 - \min(f_{\text{transit}})$ must match requested target depth $\delta_{\text{target}}$ within $5\%$ ($|d / \delta_{\text{target}} - 1| \le 0.05$).
  - **Strict Rejection Accounting:** Any parameter draw violating physical constraints is rejected without retry (`continue`). Every rejected draw must be recorded in the R4 injection rejection ledger with star TIC, reason, and parameters. The primary recovery denominator consists strictly of accepted injections.

---

## 5. Control Cohorts & Clarification of Control Roles

### 5.1 Definitive Specification of Control Roles
To ensure absolute methodological purity and eliminate any risk of post-hoc threshold tuning or data leakage:

1. **Corrected B2 Independent Evaluation Cohort ($N = 500$ untouched controls):**
   - Comprises the 461 original uncontaminated controls plus 39 verified pristine replacement controls.
   - Zero overlap with calibration controls or Sector 15 controls.
   - Role: **Primary independent multi-sector empirical false-alarm rate evaluation**.
2. **R4 In-Domain Evaluation Controls ($N = 80$ untouched stars):**
   - 80 quiet un-injected stars passing all QC gates in the confirmatory R4 sector.
   - Role: **Primary independent in-domain empirical false-alarm rate evaluation**.
3. **R4 In-Domain Calibration Controls ($N = 80$ stars) — Delimited Role:**
   - **Explicit Confirmation of Prohibitions:**
     - **NO R4 controls shall be used to tune, calibrate, or adjust detection thresholds for any confirmatory hypothesis testing (F-H1 through F-H8).**
     - **NO R4 controls shall be used for model selection, architecture search, or weight training.**
     - **The B2 calibration threshold ($\tau = 0.7019420862197876$) remains strictly frozen and is the sole calibrated threshold evaluated on R4.**
   - **Legitimate Pre-Specified Role — Exploratory Domain-Shift Diagnostic (F-D1):**
     - Purpose: To quantify sector-to-sector photometric noise variation and measure **Empirical Threshold Drift Across Observation Sectors**.
     - Pre-Specified Endpoint: Determine the empirical 95th percentile detection score $\tau_{\text{R4, cal, 0.05}}$ for BLS, TLS, and ML-A v2 on these 80 calibration stars.
     - Diagnostic Metric: Compute $\Delta \tau_{\text{drift}} = \tau_{\text{R4, cal, 0.05}} - \tau_{\text{B2, cal, 0.05}}$.
     - Reporting Procedure: Reported strictly as a descriptive domain-transfer diagnostic. Any threshold derived from these 80 stars is **NEVER** applied to evaluate recovery or rank candidates on the R4 synthetic injection cohort.
   - **Recommendation for Future Amendments:** In any future revision of the benchmark framework, pooling all 160 R4 controls into a single unified 160-star independent evaluation cohort is recommended to improve discrete FAR resolution from $1.25\%$ to $0.625\%$. To preserve the frozen protocol structure without silent reclassification, the 80 calibration / 80 evaluation structural partition is preserved with this strictly delimited diagnostic role.

### 5.2 Control Granularity & Statistical Resolution
- **Resolution of $N = 500$ Cohort:** Discrete resolution is $1 / 500 = 0.0020$ ($0.20\%$).
  - An empirical FAR of $5.0\%$ ($25 / 500$) yields an exact 95% Clopper-Pearson confidence interval of $[3.26\%, 7.28\%]$ (margin of error $\pm 2.01$ pp).
- **Resolution of $N = 80$ Cohort:** Discrete resolution is $1 / 80 = 0.0125$ ($1.25\%$).
  - An empirical FAR of $5.0\%$ ($4 / 80$) yields an exact 95% Clopper-Pearson confidence interval of $[1.38\%, 12.35\%]$ (margin of error $\approx 5.5$ pp).
- **Mandatory Caveats:**
  - Control stars are formally designated as **presumed-negative controls** (not confirmed absolute nulls), acknowledging the possibility of low-amplitude sub-threshold planets or uncataloged astrophysical dips.
  - Sub-percent precision cannot be claimed from $N \le 100$ control samples.

---

## 6. Execution Pipeline & Detector Configurations

### 6.1 Detrending Standardization
- Detrending algorithm: Moving biweight filter via Wotan.
- Standard benchmark window: 0.5 days (12.0 hours).
- Break tolerance: 0.5 days.
- Masking policy: Blind operational unmasked detrending (`detrend_masked: false`).

### 6.2 Classical Matched Filters
- **Box Least Squares (BLS):**
  - Search grid: Period $P \in [0.5, 13.0]$ days.
  - Durations: $[0.04, 0.06, 0.09, 0.13, 0.20, 0.30]$ days.
  - Detection statistic: Signal Detection Efficiency $\mathrm{SDE}_{\text{BLS}}$.
  - Top-$K$ output: Top 5 candidate peaks recorded with period, epoch, duration, depth, and SDE.
- **Transit Least Squares (TLS):**
  - Search grid: Period $P \in [0.5, 13.0]$ days.
  - Template: Mandel & Agol (2002) transit profile with quadratic limb darkening.
  - Detection statistic: Signal Detection Efficiency $\mathrm{SDE}_{\text{TLS}}$.
  - Top-1 output recorded with period, epoch, duration, depth, and SDE.

### 6.3 Deep Learning Detector (ML-A v2)
- Input: Top 5 candidate peaks proposed by BLS frontend.
- Feature Representation: Dual-view phase folded light curves (Global View: 201 bins; Local View: 61 bins).
- Evaluation: Frozen inference with `weights-v2-selected/artifact.bin` (CFG-12).
- Candidate Ranking: Candidates sorted in descending order of neural score.
- Detection Rule: Top-1 candidate satisfies period match AND neural score $\ge \tau$.

---

## 7. Mandatory Governance, Quarantine, and Scope Boundaries

1. **Protocol Immobility:** This protocol is cryptographically sealed in `protocols/Protocol_Hash.txt`. No parameter, threshold, model weight, or evaluation criterion may be altered post-hashing.
2. **Absolute Quarantine of R3 Test Partition:** The 80 stars and 239 injection trials of the R3 test partition remain strictly quarantined. They must NEVER be evaluated, read, or utilized.
3. **Exploratory Status of Historical Data:** Sector 15 and Phase B1 detrending are officially exploratory. Confirmatory claims are reserved solely for R4.
4. **Data Acquisition Boundary:** Zero R4 astronomical data (light curves, candidate lists, or injection tables) may be downloaded or inspected until this protocol is sealed and approved by the User.
5. **Non-Modification Directive:** Outcomes from Phase R4 will not be used to modify model architectures, loss functions, or benchmark protocols.
