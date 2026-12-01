# scripts/draft_r4_protocol_artifacts.py
"""
Script: scripts/draft_r4_protocol_artifacts.py
Purpose: Author canonical Phase R4 Confirmatory Protocol documents:
         1. protocols/R4_Protocol.md
         2. protocols/Metrics_Definitions.md
         3. protocols/Statistical_Analysis_Plan.md
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTOCOLS = ROOT / 'protocols'
PROTOCOLS.mkdir(exist_ok=True)

# -----------------------------------------------------------------------------
# 1. protocols/R4_Protocol.md
# -----------------------------------------------------------------------------
r4_protocol_content = """# EXOAI-TESS — Phase R4 Confirmatory Experimental Protocol

**Document Title:** Phase R4 Confirmatory Experimental Protocol  
**Document Target:** Authoritative Confirmatory Benchmark Specification for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Protocol Version:** 2.0.0 (Confirmatory Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  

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

### 3.1 Neural Network Checkpoints
- **Confirmatory Evaluated Model (ML-A v2):**
  - Checkpoint Path: `artifacts/ml_a/weights-v2-selected/artifact.bin`
  - Cryptographic Checksum (SHA-256): `2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2`
  - Architecture: 1D dual-view CNN (Global View: 201 bins; Local View: 61 bins) trained with candidate-aligned loss (weighted BCE + pairwise margin ranking loss $\gamma = 0.20$, $\lambda = 1.0$, learning rate $3 \times 10^{-4}$, dropout 0.10; CFG-12).
- **Historical Baseline Model (ML-A v1 — Preserved Pristine):**
  - Checkpoint Path: `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin`
  - Cryptographic Checksum (SHA-256): `efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c`
  - Governance Directive: Preserved strictly read-only; never overwritten or deployed for confirmatory evaluation.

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
   - Decision thresholds $\tau$ must NEVER be calibrated or tuned on B2 evaluation controls, Sector 15 controls, or R4 evaluation controls.
   - B2 calibration controls ($N = 539$, containing 459 pure controls) are used strictly for establishing the empirically matched threshold $\tau_{\text{matched}} = 0.7019420862197876$.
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
- **R4 In-Domain Control Stars:** Exactly **160 un-injected quiet stars** (partitioned star-disjointly into 80 calibration controls and 80 evaluation controls).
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

## 5. Control Cohorts & False Alarm Rate Resolution

### 5.1 Presumed-Negative Control Architecture
To evaluate empirical false alarm rates without data leakage:
1. **Corrected B2 Independent Evaluation Cohort ($N = 500$ untouched controls):**
   - Comprises the 461 original uncontaminated controls plus 39 verified pristine replacement controls.
   - Zero overlap with calibration controls or Sector 15 controls.
   - Evaluated as an independent multi-sector empirical null benchmark.
2. **R4 In-Domain Control Cohorts ($N = 160$ stars):**
   - **R4 Calibration Controls ($N = 80$):** Reserved exclusively for optional in-domain threshold calibration.
   - **R4 Evaluation Controls ($N = 80$):** Held out blindly for independent empirical false alarm rate evaluation.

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
"""

with open(PROTOCOLS / 'R4_Protocol.md', 'w', encoding='utf-8') as f:
    f.write(r4_protocol_content.strip() + '\n')
print(f'Wrote: {PROTOCOLS / "R4_Protocol.md"}')

# -----------------------------------------------------------------------------
# 2. protocols/Metrics_Definitions.md
# -----------------------------------------------------------------------------
metrics_content = """# EXOAI-TESS — Phase R4 Confirmatory Metrics & Mathematical Definitions

**Document Title:** Phase R4 Confirmatory Metrics Definitions  
**Document Target:** Canonical Mathematical and Algorithmic Metric Definitions for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.0.0 (Confirmatory Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  

---

## 1. Period Recovery Metrics

### 1.1 Strict Period Recovery (Primary Matching Criterion)
A detected period $\hat{P}$ is classified as a strict period match to the true injected orbital period $P_{\text{true}}$ if and only if the fractional period error is strictly less than 1%:
$$\mathcal{M}_{\text{strict}}(\hat{P}, P_{\text{true}}) = \mathbb{I}\left( \frac{|\hat{P} - P_{\text{true}}|}{P_{\text{true}}} < 0.01 \right)$$
Harmonics, sub-harmonics, and aliases are strictly excluded from the positive numerator under strict matching.

### 1.2 Lenient Period Recovery (C.4 Matching Criterion)
A detected period $\hat{P}$ is classified as a lenient period match if it matches the true period or its fundamental octave harmonics ($0.5\times, 1.0\times, 2.0\times$) within 1%:
$$\mathcal{M}_{\text{lenient}}(\hat{P}, P_{\text{true}}) = \mathbb{I}\left( \min_{\lambda \in \{0.5, 1.0, 2.0\}} \frac{|\hat{P} - \lambda P_{\text{true}}|}{\lambda P_{\text{true}}} < 0.01 \right)$$

### 1.3 Phase B 7-Alias Period Recovery
For detailed physical misclassification analysis, the full Phase B 7-alias harmonic set is evaluated:
$$\Lambda_{7} = \left\{ 0.5, 2.0, \frac{1}{3}, 3.0, 1.5, \frac{2}{3}, 1.0 \right\}$$
$$\mathcal{M}_{\text{alias7}}(\hat{P}, P_{\text{true}}) = \mathbb{I}\left( \min_{\lambda \in \Lambda_7} \frac{|\hat{P} - \lambda P_{\text{true}}|}{\lambda P_{\text{true}}} < 0.01 \right)$$

---

## 2. Detection, Ranking, and Candidate Funnel Metrics

### 2.1 Top-1 Gated Recovery Recall
For any detector $D \in \{\text{BLS}, \text{TLS}, \text{ML-A v2}\}$ operating at decision threshold $\tau_\alpha$:
$$y_{i, D}(\tau_\alpha) = \mathbb{I}\left( \mathcal{M}_{\text{strict}}(\hat{P}_{i, D}^{(1)}, P_{i, \text{true}}) = 1 \quad \wedge \quad s_{i, D}^{(1)} \ge \tau_\alpha \right)$$
where $\hat{P}_{i, D}^{(1)}$ and $s_{i, D}^{(1)}$ are the period and detection score of the Rank-1 candidate for trial $i$.

The cohort-level recall point estimate is:
$$\hat{R}_D(\tau_\alpha) = \frac{\sum_{i=1}^{N_{\text{trials}}} y_{i, D}(\tau_\alpha)}{N_{\text{trials}}}$$
where $N_{\text{trials}}$ is the total number of accepted injection trials across all host stars.

### 2.2 Candidate Pool Capture Ceiling (Top-5 Recovery)
For detectors evaluating multi-candidate pools (BLS frontend and ML-A v2):
$$y_{i, \text{pool}}^{(K)} = \mathbb{I}\left( \exists k \in \{1, \dots, K\} : \mathcal{M}_{\text{strict}}(\hat{P}_i^{(k)}, P_{i, \text{true}}) = 1 \right)$$
where $K = 5$. The candidate pool capture rate is:
$$\text{PoolCap}^{(K)} = \frac{\sum_{i=1}^{N_{\text{trials}}} y_{i, \text{pool}}^{(K)}}{N_{\text{trials}}}$$

### 2.3 Three-Stage Forensic Funnel Decomposition
The candidate retention pipeline is partitioned into three mutually exclusive operational stages:
1. **Stage 1 — Candidate Generation Capture ($N_{\text{pool}}$):** Injections where the true period is present in the top 5 proposed candidates.
2. **Stage 2 — Candidate Ranking Retention ($N_{\text{rank1}}$):** Injections where the true period candidate is placed at Rank 1.
   - Ranking Attrition: $\Delta N_{\text{rank}} = N_{\text{pool}} - N_{\text{rank1}}$.
3. **Stage 3 — Operational Thresholding Retention ($N_{\text{thresh}}$):** Injections where the Rank-1 true period candidate exceeds the decision threshold $\tau_\alpha$.
   - Thresholding Attrition: $\Delta N_{\text{thresh}} = N_{\text{rank1}} - N_{\text{thresh}}$.
   - Net Pipeline Loss: $\text{Net Loss} = N_{\text{pool}} - N_{\text{thresh}}$.

---

## 3. Stellar and Correlated Noise Metrics (Pont et al. 2006)

### 3.1 White Noise ($\sigma_w$)
Computed from the Median Absolute Deviation (MAD) of successive photometric differences to isolate high-frequency Gaussian scatter:
$$\sigma_w = \frac{1.4826}{\sqrt{2}} \cdot \text{MAD}(\Delta f), \quad \text{where } \Delta f_t = f_{t+1} - f_t$$

### 3.2 Red Noise ($\sigma_r$)
Calculated by binning light curves over representative transit durations $l \in \{15, 30, 60\}$ cadences (corresponding to 0.5, 1.0, and 2.0 hours):
$$\sigma^2(n) = \frac{\sigma_w^2}{n} + \sigma_r^2$$
$$\sigma_r = \sqrt{ \max\left(0, \; \text{median}_{l} \left( \sigma_l^2 - \frac{\sigma_w^2}{l} \right) \right) }$$

### 3.3 Effective Signal-to-Red-Noise ($S_r$)
The operational transit signal-to-noise ratio accounting for correlated red noise:
$$S_r = \frac{\delta_{\text{true}}}{\sqrt{\frac{\sigma_w^2}{n} + \sigma_r^2}}$$
where $\delta_{\text{true}}$ is the true limb-darkened transit depth, and $n = T_{14} / \Delta t_{\text{cadence}}$ is the number of in-transit points.

---

## 4. False Alarm Rate (FAR) Metrics

### 4.1 Empirical False Alarm Rate ($\hat{\alpha}$)
Evaluated on un-injected presumed-negative control stars ($N_{\text{null}}$):
$$\hat{\alpha}(\tau) = \frac{\sum_{j=1}^{N_{\text{null}}} \mathbb{I}(s_j \ge \tau)}{N_{\text{null}}}$$
where $s_j$ is the peak detection score on un-injected star $j$.

### 4.2 Exact Binomial Confidence Intervals (Clopper-Pearson)
Exact two-sided $95\%$ confidence intervals $[\alpha_{\text{lo}}, \alpha_{\text{hi}}]$ for empirical false alarm rates are computed from Beta distribution quantiles:
$$\alpha_{\text{lo}} = \mathrm{Beta}\left(\frac{\alpha_{\text{crit}}}{2}; \; k, \; N_{\text{null}} - k + 1\right)$$
$$\alpha_{\text{hi}} = \mathrm{Beta}\left(1 - \frac{\alpha_{\text{crit}}}{2}; \; k + 1, \; N_{\text{null}} - k\right)$$
where $k = \sum_{j=1}^{N_{\text{null}}} \mathbb{I}(s_j \ge \tau)$ and $\alpha_{\text{crit}} = 0.05$.

---

## 5. Paired Effect Size & Statistical Comparative Metrics

### 5.1 Paired Difference in Recall ($\Delta \text{Recall}$)
$$\Delta \text{Recall}(A - B) = \hat{R}_A(\tau_A) - \hat{R}_B(\tau_B)$$

### 5.2 Host-Clustered Standard Error ($\text{SE}_{\text{boot}}$)
The empirical standard deviation of $\Delta \text{Recall}^{(b)}$ across $B = 2,000$ host-clustered bootstrap resamples:
$$\text{SE}_{\text{boot}} = \sqrt{ \frac{1}{B-1} \sum_{b=1}^B \left( \Delta \text{Recall}^{(b)} - \overline{\Delta \text{Recall}}^* \right)^2 }$$

### 5.3 Discordant Pair Counts & McNemar Odds Ratio
From the paired contingency table:
- $b$: Number of trials recovered by Detector A but missed by Detector B ($A^+ B^-$).
- $c$: Number of trials missed by Detector A but recovered by Detector B ($A^- B^+$).
- Paired Odds Ratio: $\text{OR} = b / c$ (undefined if $c = 0$).
"""

with open(PROTOCOLS / 'Metrics_Definitions.md', 'w', encoding='utf-8') as f:
    f.write(metrics_content.strip() + '\n')
print(f'Wrote: {PROTOCOLS / "Metrics_Definitions.md"}')

# -----------------------------------------------------------------------------
# 3. protocols/Statistical_Analysis_Plan.md
# -----------------------------------------------------------------------------
sap_content = """# EXOAI-TESS — Phase R4 Confirmatory Statistical Analysis Plan (SAP)

**Document Title:** Phase R4 Confirmatory Statistical Analysis Plan  
**Document Target:** Canonical Statistical Methodology and Inference Procedures for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.0.0 (Confirmatory Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  

---

## 1. Primary Inference: Host-Clustered Bootstrap

### 1.1 Justification of the Cluster Unit
In synthetic injection-recovery benchmarks on real astronomical photometry, multiple synthetic planetary transits are injected into the light curve of each host star (typically 1 to 3 trials per star). Because trials within the same host star share identical:
- High-frequency Gaussian noise amplitude ($\sigma_w$),
- Stellar rotation and correlated red noise amplitude ($\sigma_r$),
- SPOC momentum dumps, Earth/Moon stray light, and observational data gaps,
they violate the independent and identically distributed (i.i.d.) assumption of standard trial-level tests.

Therefore, the **Host Star TIC ID (`tic`)** is mandated as the sole unit of clustering for primary statistical inference.

### 1.2 Mathematical Formulation of Cluster Bootstrap
Let the confirmatory cohort contain $M$ unique host stars $\mathcal{U} = \{s_1, s_2, \dots, s_M\}$ with $M \ge 160$.
For host star $s \in \mathcal{U}$:
- $n_s \ge 1$ is the number of accepted injection trials on star $s$.
- $k_{s, D} \in \{0, \dots, n_s\}$ is the number of trials where detector $D$ successfully recovered the transit under strict Top-1 criteria.

Total injection trials: $N = \sum_{s \in \mathcal{U}} n_s$.  
Total recoveries: $K_D = \sum_{s \in \mathcal{U}} k_{s, D}$.  
Unbootstrapped point recall:
$$\hat{R}_D = \frac{\sum_{s \in \mathcal{U}} k_{s, D}}{\sum_{s \in \mathcal{U}} n_s}$$

#### Resampling Algorithm
1. Fix pseudorandom number generator: NumPy `PCG64` via `np.random.default_rng(20261108)`.
2. Fix replicate count: $B = 2,000$.
3. For replicate $b = 1, \dots, B$:
   - Draw $M$ host stars uniformly with replacement from $\mathcal{U}$:
     $$\mathcal{S}^{(b)} = (s_{(1)}^{(b)}, \dots, s_{(M)}^{(b)})$$
   - Aggregate total detections and total trials across all resampled clusters:
     $$K_D^{(b)} = \sum_{j=1}^M k_{s_{(j)}^{(b)}, D}, \quad N^{(b)} = \sum_{j=1}^M n_{s_{(j)}^{(b)}}$$
   - Compute replicate-level recall via the ratio-of-sums:
     $$\hat{R}_D^{(b)} = \frac{K_D^{(b)}}{N^{(b)}}$$
   - Compute paired difference:
     $$\Delta \text{Recall}^{(b)}(A - B) = \hat{R}_A^{(b)} - \hat{R}_B^{(b)}$$

### 1.3 Percentile Confidence Intervals & Empirical $p$-Values
Sort the $B = 2,000$ resampled paired differences: $\Delta_{(1)} \le \Delta_{(2)} \le \dots \le \Delta_{(B)}$.
- **Two-Sided 95% Bootstrap Confidence Interval:**
  $$\text{CI}_{95} = \left[ \Delta_{(\lfloor B \cdot 0.025 \rfloor)}, \; \Delta_{(\lceil B \cdot 0.975 \rceil)} \right] = [\Delta_{(50)}, \; \Delta_{(1950)}]$$
- **Empirical One-Sided Bootstrap $p$-Value (testing $\mathcal{H}_0: \Delta \le 0$):**
  $$p_{\text{boot}} = \frac{1 + \sum_{b=1}^B \mathbb{I}(\Delta^{(b)} \le 0)}{B + 1}$$
  (with standard Monte Carlo continuity correction).

---

## 2. Hypothesis Testing & Family-Wise Error Rate Control

### 2.1 Pre-Specified Hypothesis Families
To prevent alpha inflation across multiple comparisons, all statistical tests are partitioned into mutually exclusive families with Holm-Bonferroni step-down correction applied strictly within each family:

```
========================================================================================================
Table: Pre-Specified Hypothesis Families and Testing Specifications
========================================================================================================
Family    Hypothesis ID    Comparison            Endpoint         Operating Point    Correction
--------------------------------------------------------------------------------------------------------
Family 1  F-H1 (Primary)   ML-A v2 vs. BLS       Strict Top-1     Nominal FAR 0.05   Holm (m = 2)
          F-H2 (Primary)   ML-A v2 vs. TLS       Strict Top-1     Nominal FAR 0.05   Holm (m = 2)
--------------------------------------------------------------------------------------------------------
Family 2  F-H3 (Secondary) ML-A v2 vs. BLS       Lenient Top-1    Nominal FAR 0.05   Holm (m = 4)
          F-H4 (Secondary) ML-A v2 vs. TLS       Lenient Top-1    Nominal FAR 0.05   Holm (m = 4)
          F-H5 (Secondary) ML-A v2 vs. BLS       Strict Top-1     Nominal FAR 0.01   Holm (m = 4)
          F-H6 (Secondary) ML-A v2 vs. TLS       Strict Top-1     Nominal FAR 0.01   Holm (m = 4)
--------------------------------------------------------------------------------------------------------
Family 3  F-H7 (Matched)   ML-A v2 vs. BLS       Strict Top-1     B2-Matched FAR     Holm (m = 2)
          F-H8 (Matched)   ML-A v2 vs. TLS       Strict Top-1     B2-Matched FAR     Holm (m = 2)
========================================================================================================
```

### 2.2 Holm-Bonferroni Step-Down Procedure
For any family with $m$ hypothesis tests and ordered $p$-values $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$:
1. Index $k = 1$.
2. Compare $p_{(k)}$ against adjusted alpha threshold $\alpha_k = \frac{\alpha}{m - k + 1}$.
3. If $p_{(k)} \le \alpha_k$, reject $\mathcal{H}_{0,(k)}$ and proceed to $k \leftarrow k + 1$.
4. If $p_{(k)} > \alpha_k$, stop testing; do NOT reject $\mathcal{H}_{0,(j)}$ for any $j \ge k$.

---

## 3. Secondary Paired Analysis: Exact McNemar Test

As a complementary non-parametric test of marginal homogeneity on paired injection trials, exact two-sided McNemar tests are reported:
- Discordant pair counts: $b = N(A^+ B^-)$ and $c = N(A^- B^+)$.
- Test statistic: Under the null hypothesis of marginal homogeneity $H_0: p(A^+ B^-) = p(A^- B^+)$, $b \sim \text{Binomial}(b + c, 0.5)$.
- Exact two-sided $p$-value:
  $$p_{\text{McNemar}} = 2 \sum_{i=0}^{\min(b, c)} \binom{b+c}{i} 0.5^{b+c}$$
  (or $p = 1.0$ if $b = c$).

> [!WARNING]
> **Secondary Reporting Directive:** The McNemar test treats each injection trial as conditionally independent. Because trials nested within the same host star share noise backgrounds, the McNemar test is designated strictly as a secondary descriptive test. Primary scientific decisions are governed exclusively by the star-clustered bootstrap.

---

## 4. Correlated Noise & Detrending Modeling: Logistic GEE

To assess detector sensitivity as a continuous function of stellar and correlated red noise (C4 contribution), a Generalized Estimating Equations (GEE) population-averaged logistic model is fitted:
$$\text{logit}\left(\mathbb{P}(Y_{ij} = 1)\right) = \beta_0 + \beta_1 \log(S_{r, ij}) + \beta_2 \log(P_{ij}) + \beta_3 \log(\sigma_{r, i}) + \beta_4 \text{Detector}_{ij} + \beta_5 \left( \text{Detector}_{ij} \times \log(\sigma_{r, i}) \right)$$
- Clustering variable: Host star TIC ID (`tic`).
- Working correlation structure: Exchangeable.
- Robust variance estimator: Huber-White sandwich estimator.
- Hypotheses tested: Interaction coefficient $\beta_5$ assesses whether the sensitivity gap between ML-A and classical matched filters widens significantly in high red-noise environments.

---

## 5. Strict Scientific Interpretation Rules

1. **Non-Equivalence Mandate:** A failure to reject the null hypothesis ($p > \alpha$) must NEVER be interpreted or reported as proof of equivalence, non-inferiority, or model parity.
2. **Absence of Significance $\ne$ Absence of Overfitting:** A non-significant performance gap between training/validation and confirmatory cohorts cannot be cited as proof of zero overfitting.
3. **Strict Adherence to Denominators:** Denominators for all recovery rates are fixed to the total number of accepted physical injections. Unphysical parameter draws rejected during generation are excluded from the denominator but fully reported in the rejection ledger.
4. **Missing Data & Light Curve Dropouts:** Light curves that fail download or corrupt data transfers must be recorded in the acquisition audit manifest and replaced by pre-specified reserve candidates drawn from the same sector pool prior to injection generation.
"""

with open(PROTOCOLS / 'Statistical_Analysis_Plan.md', 'w', encoding='utf-8') as f:
    f.write(sap_content.strip() + '\n')
print(f'Wrote: {PROTOCOLS / "Statistical_Analysis_Plan.md"}')

print("All protocol artifacts authored successfully.")

