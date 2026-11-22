# EXOAI-TESS — Phase 1: Frozen Master Experimental Protocol

**Document Target:** Complete Master Protocol for B1, B2, B3, B4, B5, ML-A Improvement, B6, and Confirmatory R4  
**Protocol Version:** 1.0.0 (Officially Frozen)  
**Date:** 2026-11-08  
**Auditor / Author:** Senior Astronomical Research Scientist, ML Experimental Design Engineer & Reproducibility Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Protocol Governance Status:** **FROZEN & SEALED**  

---

## 1. Locked Research Identity

- **Frozen Research Title:**  
  *Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves.*

- **Core Research Gap:**  
  A blind-search comparison of classical matched filters (BLS and TLS) and deep learning transit detectors using shared real-noise presumed-negative controls and controlled detrending, evaluated rigorously as a function of stellar and instrumental noise, remains insufficiently characterized in the astronomical literature.

- **Five Foundational Scientific Contributions:**  
  1. **Blind-Search Recovery Comparison:** An apples-to-apples sensitivity evaluation where AI and classical detectors operate as blind periodic transit finders across identical detrended light curves, rather than classifying idealized ground-truth phase folds.
  2. **Controlled Detrending Analysis:** Systematic quantification of transit depth attenuation and recovery sensitivity under oracle-masked versus unmasked moving biweight filters and duration-adaptive filtering.
  3. **Shared Real-Noise Presumed-Negative Null:** Rigorous calibration of decision thresholds and empirical false-alarm rates using identical un-injected quiet stars, preventing optimistic or mismatched false-positive baselines.
  4. **Noise-Conditional Sensitivity:** Empirical mapping of recovery completeness across white-noise (\sigma_w), red-noise (\sigma_r), and signal-to-noise (S_r) regimes using Pont et al. (2006) formulation and star-clustered logistic regression.
  5. **Practical Detector-Selection Guidance:** An evidence-backed operational matrix defining specific observational regimes where deep learning candidate ranking outperforms, complements, or is superseded by classical matched filtering.

> [!IMPORTANT]
> **Scientific Wording Restriction:** Do not claim 'first ever' or 'universal superiority' in any section of the research manuscript.

---

## 2. Cohort Governance & Protocol Status Boundaries

To ensure absolute scientific integrity and avoid post-hoc bias:

1. **R3 Sector 14 Development Cohort ($N=400$ stars):**  
   - Partitioned into 240 training, 80 validation, and 80 quarantined test stars (`targets_r3_split.csv`, SHA-256: `e73d384e4f0a3a85ef7bdb43dcf7b4e8a93fa94ef30466349f61720bd985b980`).
   - The 80 test stars remain strictly quarantined and must NEVER be used for model training, hyperparameter tuning, loss function selection, or threshold calibration.
2. **Sector 15 Exploratory Generalization Cohort ($N=160$ stars):**  
   - 80 presumed-negative controls and 80 injection hosts ($N=236$ accepted injections).
   - Because Sector 15 has already been fully evaluated in P3.5 (BLS/TLS) and P3.6 (ML-A), its results are officially designated as an **independent post-hoc exploratory generalization benchmark**.
   - It CANNOT be claimed in the manuscript as an untouched confirmatory cohort.
3. **R4 Confirmatory Cohort ($N=240$ stars):**  
   - A fresh, independent cohort drawn from TESS Sector 16 or later near the Northern CVZ.
   - Dedicated strictly to confirmatory testing of hypotheses pre-registered in this document.

---

## 3. Detailed Specifications for Remaining Experiments

### B2 — Large Presumed-Negative Control Cohort
- **Target Size:** Minimum 1,000 unique QC-passing stars.
- **Photometric & Data Policy:** Identical SPOC 2-minute PDCSAP pipeline:
  - Photometric magnitude: $T_{\rm mag} \in [8.0, 13.0]$.
  - Valid cadences $\ge 10,000$.
  - Valid fraction $\ge 0.80$ ($80.0\%$ of nominal baseline).
  - Maximum time gap $\le 6.0$ days.
  - Quality bitmask 17087.
  - Finite, monotonic timestamps; positive median flux.
- **Exclusion Filters:** Cross-matched against NASA Exoplanet Archive and TESS TOI releases to eliminate all confirmed planets, TOIs, and eclipsing binaries.
- **Partitioning:** Split star-disjointly into:
  - Calibration Cohort: 500 stars (used to establish empirical threshold \tau_\alpha).
  - Evaluation Cohort: 500 stars (used to evaluate empirical false alarm rate \hat{\alpha}).
- **Reporting:** Empirical FAR \hat{\alpha} = k / 500 and exact two-sided 95% Clopper-Pearson binomial confidence intervals.
- **Mandatory Caveat:** Explicitly disclose that presumed-negative stars may harbor undiscovered low-amplitude exoplanets or uncataloged astrophysical variability.

### B1 — Controlled Detrending Experiment
- **Filter Grid:**
  1. Biweight window = 0.5 days (frozen baseline).
  2. Biweight window = 1.0 days.
  3. Biweight window = 2.0 days.
  4. Duration-adaptive filter: window width dynamically scaled to approximately 3.0 x T_14 using Wotan.
- **Masking Conditions:**
  - *Oracle-Masked:* In-transit cadences (|t - t0| <= 0.6 T_14) masked during polynomial estimation.
  - *Unmasked:* Direct filtering of raw light curve (blind operational search).
- **Control Parity:** Identical host stars and identical synthetic injections evaluated across all 8 detrending configurations.
- **Metrics:** Transit depth attenuation Delta delta = delta_detrended - delta_true, SNR loss, and recovery sensitivity across BLS, TLS, and ML-A.

### Noise Analysis Methodology
- **Correlated Noise Formulation:** Pont, Zucker, & Queloz (2006) formulation:
  $$\sigma^2(n) = \frac{\sigma_w^2}{n} + \sigma_r^2, \quad S_r = \frac{\delta}{\sqrt{\sigma_w^2/n + \sigma_r^2}}$$
- **Prohibition:** Never use the inflation factor \beta as a synonym for red-noise amplitude \sigma_r.
- **Noise Stratification:** Quantile tertiles of \sigma_r (Low, Medium, High red noise).
- **Statistical Model:** Mixed-effects logistic regression clustered on star:
  $$\text{recovered} \sim \text{detector} \times \log(\sigma_r) + \log(\delta) + \log(P) + (1 \mid \text{star})$$

### B4 & B5 — Sensitivity Stratification & Complementarity
- **Heatmap Bins:** Strict recovery computed across pre-specified 2D grids:
  - S_r in [3, 7), [7, 12), [12, 20].
  - P in [0.5, 3.0), [3.0, 7.0), [7.0, 13.0] days.
  - Depth delta in [50, 300), [300, 1000), [1000, 10000] ppm.
- **Forensic Pipeline Tracking:** Track each signal through the three-stage candidate funnel (N_pool -> N_rank1 -> N_threshold).
- **Complementarity Accounting:** Quantify unique detections (N_ML-A_only, N_BLS_only, N_joint).

### ML-A Improvement Protocol (Exactly One Round)
- **Cohort Restriction:** Trained and evaluated strictly on R3 training (4,765 candidate views) and validation (1,190 candidate views) datasets.
- **Quarantine Preservation:** Zero access to R3 test partition or Sector 15 data.
- **Loss Function:** Pre-specified combined objective:
  $$\mathcal{L} = \mathcal{L}_{\rm BCE}(y, \hat{y}) + 1.0 \cdot \mathcal{L}_{\rm rank}(s_{\rm pos}, s_{\rm neg})$$
- **Candidate Budget:** Maximum 12 hyperparameter configurations across learning rates {1e-4, 3e-4, 1e-3} and ranking margins {0.1, 0.2, 0.3}.
- **Model Checkpoints:** Historical baseline `weights-825896c7` preserved untouched. Candidate-aligned model saved as `m3_candidate_aligned_v1`.

### B3 & B6 — Learning Curves and Cross-Validation
- **Data Scaling:** Models trained on 25%, 50%, and 100% of R3 training data.
- **Replication:** 3 fixed random seeds (20261101, 20261102, 20261103).
- **Cross-Validation:** 3-fold star-disjoint CV on R3 development cohort.
- **Reporting:** Mean strict ranking recall and standard deviations.

---

## 4. Final R4 Confirmatory Protocol

1. **Target Cohort:** Fresh independent TESS sector (e.g. Sector 16+ near Northern CVZ).
2. **Sample Size:** 240 stars (80 calibration controls, 80 evaluation controls, 80 injection hosts).
3. **Injections:** 240 synthetic transit injections matching frozen S_r in [3, 20] log-uniform grid.
4. **Primary Threshold Policy:** Frozen R3 threshold transfer (evaluating real-world domain transfer robustness).
5. **Secondary Threshold Policy:** Independent in-domain threshold calibration on R4 calibration controls.
6. **Primary Endpoint:** Strict Top-1 recall (|Delta P|/P < 0.01, harmonics excluded) at nominal FAR 0.05.
7. **Secondary Endpoints:**
   - C.4 lenient recovery (0.5x, 1.0x, 2.0x).
   - Phase B 7-harmonic recovery (reported separately).
   - Strict recovery at nominal FAR 0.01.
8. **Statistical Hypothesis Testing:**
   - 2,000-replicate star-clustered bootstrap (seed 20261108, unit tic).
   - Exact two-sided McNemar test on paired discordant trials with Holm-Bonferroni correction.
   - Exact 95% Clopper-Pearson confidence intervals on empirical false-alarm rates.
9. **Non-Modification Directive:** No experimental results from R4 may be used to modify model architectures, loss functions, or evaluation protocols.

---

## 5. Authoritative Artifact & Checkpoint References

- **Baseline Model Checkpoint:** `artifacts/ml_a/weights-825896c7/artifact.bin` (SHA-256: `77eaf1831c1f391a4c5dc422bd5b708eb4c855484233081063662534a91da9ed`)
- **Candidate-Aligned Checkpoint:** `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin` (SHA-256: `efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c`)
- **Pilot R2 Pipeline Configuration:** `configs/pilot/pilot_r2.yaml` (SHA-256: `2866d80788ade8423fb0fa1d49920eec85979b33e253f2c568683e2a2fcda051`)
- **R3 Cohort Split Partitions:** `targets_r3_split.csv` (SHA-256: `e73d384e4f0a3a85ef7bdb43dcf7b4e8a93fa94ef30466349f61720bd985b980`)
- **R3 Baseline Calibration Manifest:** `reports/r3_phase_b/calibration_manifest.json` (SHA-256: `7d863b6252ec41ad59108d71aad447afee5535bc99f72c8fada6cf076fa661a7`)
- **ML-A Validation Threshold Ledger:** `pilot_out/R3/ml_a_thresholds.json` (SHA-256: `5ec7324907bdb87b75265cd0be12da63f3ffc5979ed9a83d07de619e4c226ae6`)
- **Sector 15 Final Cohort Manifest:** `reports/ml_a_phase_p3_sector15_final_cohort_manifest.json` (SHA-256: `6e1159857d19de11cbd66f17f995c45c30cfaa1fca5a43cf1341d3d87c3de5eb`)
