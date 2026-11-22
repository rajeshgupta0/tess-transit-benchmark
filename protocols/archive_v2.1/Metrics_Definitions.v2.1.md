# EXOAI-TESS — Phase R4 Confirmatory Metrics & Mathematical Definitions

**Document Title:** Phase R4 Confirmatory Metrics Definitions  
**Document Target:** Canonical Mathematical and Algorithmic Metric Definitions for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.1.0 (Targeted Consistency Correction Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival Reference:** `protocols/archive_v1/Metrics_Definitions.v1.md`  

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
