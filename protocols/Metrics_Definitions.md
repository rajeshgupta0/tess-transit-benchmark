# EXOAI-TESS — Phase R4 Confirmatory Metrics & Mathematical Definitions

**Document Title:** Phase R4 Confirmatory Metrics Definitions  
**Document Target:** Canonical Mathematical and Algorithmic Metric Definitions for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.3.0 (Scientific Weak-Null Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.2.0: `protocols/archive_v2.2/Metrics_Definitions.v2.2.md`  
- Version 2.1.0: `protocols/archive_v2.1/Metrics_Definitions.v2.1.md`  
- Version 2.0.0: `protocols/archive_v1/Metrics_Definitions.v1.md`  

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
The recovery pipeline for ML-A v2 decomposes into three mutually exclusive failure stages:
1. **Frontend Proposals:** Candidate pool capture rate $\text{PoolCap}^{(5)}$.
2. **Classifier Selection:** Strict Top-1 ranking rate among captured candidates.
3. **Threshold Gating:** Top-1 score passing operating threshold $\tau_\alpha$.

---

## 3. Photometric Noise & Signal Metrics

### 3.1 White Noise ($\sigma_w$)
Robust high-frequency photometric scatter estimated via the median absolute deviation (MAD) of first-order successive flux differences:
$$\sigma_w = \frac{\text{MAD}(f_{t+1} - f_t)}{\sqrt{2}}$$
where $\text{MAD}(x) = 1.4826 \times \text{median}(|x - \text{median}(x)|)$.

### 3.2 Red Noise ($\sigma_r$)
Correlated red noise on the transit duration timescale $\tau_{\text{dur}}$ estimated using the Pont, Zucker, & Queloz (2006) formulation:
$$\sigma_r = \sqrt{\max\left(0, \; \sigma_l^2 - \frac{\sigma_w^2}{n_w}\right)}$$
where $\sigma_l$ is the sample standard deviation of binned flux averages over sliding bins of length $l = \tau_{\text{dur}}$, and $n_w$ is the average number of points per bin.

### 3.3 Noise-Corrected Signal-to-Noise Ratio ($S_r$)
$$S_r = \frac{\delta \sqrt{N_{\text{tr}}}}{\sqrt{\frac{\sigma_w^2}{n_w} + \sigma_r^2}}$$
where $\delta$ is transit depth, $N_{\text{tr}}$ is the number of transits observed, and $n_w$ is the number of points in transit per event.

---

## 4. Empirical False Alarm Rates & Confidence Bounds

### 4.1 Empirical Star-Level False Alarm Rate (FAR)
On an un-injected quiet star control cohort of $C$ stars:
$$\widehat{\text{FAR}}(\tau) = \frac{1}{C} \sum_{c=1}^C \mathbb{I}\left( \max_{k \in \{1, \dots, K\}} s_{c}^{(k)} \ge \tau \right)$$

### 4.2 Clopper-Pearson Exact Confidence Intervals
For $k$ observed detections in $n$ trials, the exact $100(1-\alpha)\%$ binomial confidence interval $[\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}]$ is:
$$\text{CI}_{\text{lo}} = \text{Beta}\left( \frac{\alpha}{2}; \; k, \; n - k + 1 \right)$$
$$\text{CI}_{\text{hi}} = \text{Beta}\left( 1 - \frac{\alpha}{2}; \; k + 1, \; n - k \right)$$
with boundary conventions $\text{CI}_{\text{lo}} = 0$ for $k = 0$ and $\text{CI}_{\text{hi}} = 1$ for $k = n$.
