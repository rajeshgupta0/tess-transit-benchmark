# EXOAI-TESS — Phase R4 Confirmatory Metrics & Mathematical Definitions

**Document Title:** Phase R4 Confirmatory Metrics Definitions  
**Document Target:** Canonical Mathematical and Algorithmic Metric Definitions for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.0.0 (Confirmatory Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  

---

## 1. Period Recovery Metrics

### 1.1 Strict Period Recovery (Primary Matching Criterion)
A detected period $\hat{P}$ is classified as a strict period match to the true injected orbital period $P_{	ext{true}}$ if and only if the fractional period error is strictly less than 1%:
$$\mathcal{M}_{	ext{strict}}(\hat{P}, P_{	ext{true}}) = \mathbb{I}\left( rac{|\hat{P} - P_{	ext{true}}|}{P_{	ext{true}}} < 0.01 ight)$$
Harmonics, sub-harmonics, and aliases are strictly excluded from the positive numerator under strict matching.

### 1.2 Lenient Period Recovery (C.4 Matching Criterion)
A detected period $\hat{P}$ is classified as a lenient period match if it matches the true period or its fundamental octave harmonics ($0.5	imes, 1.0	imes, 2.0	imes$) within 1%:
$$\mathcal{M}_{	ext{lenient}}(\hat{P}, P_{	ext{true}}) = \mathbb{I}\left( \min_{\lambda \in \{0.5, 1.0, 2.0\}} rac{|\hat{P} - \lambda P_{	ext{true}}|}{\lambda P_{	ext{true}}} < 0.01 ight)$$

### 1.3 Phase B 7-Alias Period Recovery
For detailed physical misclassification analysis, the full Phase B 7-alias harmonic set is evaluated:
$$\Lambda_{7} = \left\{ 0.5, 2.0, rac{1}{3}, 3.0, 1.5, rac{2}{3}, 1.0 ight\}$$
$$\mathcal{M}_{	ext{alias7}}(\hat{P}, P_{	ext{true}}) = \mathbb{I}\left( \min_{\lambda \in \Lambda_7} rac{|\hat{P} - \lambda P_{	ext{true}}|}{\lambda P_{	ext{true}}} < 0.01 ight)$$

---

## 2. Detection, Ranking, and Candidate Funnel Metrics

### 2.1 Top-1 Gated Recovery Recall
For any detector $D \in \{	ext{BLS}, 	ext{TLS}, 	ext{ML-A v2}\}$ operating at decision threshold $	au_lpha$:
$$y_{i, D}(	au_lpha) = \mathbb{I}\left( \mathcal{M}_{	ext{strict}}(\hat{P}_{i, D}^{(1)}, P_{i, 	ext{true}}) = 1 \quad \wedge \quad s_{i, D}^{(1)} \ge 	au_lpha ight)$$
where $\hat{P}_{i, D}^{(1)}$ and $s_{i, D}^{(1)}$ are the period and detection score of the Rank-1 candidate for trial $i$.

The cohort-level recall point estimate is:
$$\hat{R}_D(	au_lpha) = rac{\sum_{i=1}^{N_{	ext{trials}}} y_{i, D}(	au_lpha)}{N_{	ext{trials}}}$$
where $N_{	ext{trials}}$ is the total number of accepted injection trials across all host stars.

### 2.2 Candidate Pool Capture Ceiling (Top-5 Recovery)
For detectors evaluating multi-candidate pools (BLS frontend and ML-A v2):
$$y_{i, 	ext{pool}}^{(K)} = \mathbb{I}\left( \exists k \in \{1, \dots, K\} : \mathcal{M}_{	ext{strict}}(\hat{P}_i^{(k)}, P_{i, 	ext{true}}) = 1 ight)$$
where $K = 5$. The candidate pool capture rate is:
$$	ext{PoolCap}^{(K)} = rac{\sum_{i=1}^{N_{	ext{trials}}} y_{i, 	ext{pool}}^{(K)}}{N_{	ext{trials}}}$$

### 2.3 Three-Stage Forensic Funnel Decomposition
The candidate retention pipeline is partitioned into three mutually exclusive operational stages:
1. **Stage 1 — Candidate Generation Capture ($N_{	ext{pool}}$):** Injections where the true period is present in the top 5 proposed candidates.
2. **Stage 2 — Candidate Ranking Retention ($N_{	ext{rank1}}$):** Injections where the true period candidate is placed at Rank 1.
   - Ranking Attrition: $\Delta N_{	ext{rank}} = N_{	ext{pool}} - N_{	ext{rank1}}$.
3. **Stage 3 — Operational Thresholding Retention ($N_{	ext{thresh}}$):** Injections where the Rank-1 true period candidate exceeds the decision threshold $	au_lpha$.
   - Thresholding Attrition: $\Delta N_{	ext{thresh}} = N_{	ext{rank1}} - N_{	ext{thresh}}$.
   - Net Pipeline Loss: $	ext{Net Loss} = N_{	ext{pool}} - N_{	ext{thresh}}$.

---

## 3. Stellar and Correlated Noise Metrics (Pont et al. 2006)

### 3.1 White Noise ($\sigma_w$)
Computed from the Median Absolute Deviation (MAD) of successive photometric differences to isolate high-frequency Gaussian scatter:
$$\sigma_w = rac{1.4826}{\sqrt{2}} \cdot 	ext{MAD}(\Delta f), \quad 	ext{where } \Delta f_t = f_{t+1} - f_t$$

### 3.2 Red Noise ($\sigma_r$)
Calculated by binning light curves over representative transit durations $l \in \{15, 30, 60\}$ cadences (corresponding to 0.5, 1.0, and 2.0 hours):
$$\sigma^2(n) = rac{\sigma_w^2}{n} + \sigma_r^2$$
$$\sigma_r = \sqrt{ \max\left(0, \; 	ext{median}_{l} \left( \sigma_l^2 - rac{\sigma_w^2}{l} ight) ight) }$$

### 3.3 Effective Signal-to-Red-Noise ($S_r$)
The operational transit signal-to-noise ratio accounting for correlated red noise:
$$S_r = rac{\delta_{	ext{true}}}{\sqrt{rac{\sigma_w^2}{n} + \sigma_r^2}}$$
where $\delta_{	ext{true}}$ is the true limb-darkened transit depth, and $n = T_{14} / \Delta t_{	ext{cadence}}$ is the number of in-transit points.

---

## 4. False Alarm Rate (FAR) Metrics

### 4.1 Empirical False Alarm Rate ($\hat{lpha}$)
Evaluated on un-injected presumed-negative control stars ($N_{	ext{null}}$):
$$\hat{lpha}(	au) = rac{\sum_{j=1}^{N_{	ext{null}}} \mathbb{I}(s_j \ge 	au)}{N_{	ext{null}}}$$
where $s_j$ is the peak detection score on un-injected star $j$.

### 4.2 Exact Binomial Confidence Intervals (Clopper-Pearson)
Exact two-sided $95\%$ confidence intervals $[lpha_{	ext{lo}}, lpha_{	ext{hi}}]$ for empirical false alarm rates are computed from Beta distribution quantiles:
$$lpha_{	ext{lo}} = \mathrm{Beta}\left(rac{lpha_{	ext{crit}}}{2}; \; k, \; N_{	ext{null}} - k + 1ight)$$
$$lpha_{	ext{hi}} = \mathrm{Beta}\left(1 - rac{lpha_{	ext{crit}}}{2}; \; k + 1, \; N_{	ext{null}} - kight)$$
where $k = \sum_{j=1}^{N_{	ext{null}}} \mathbb{I}(s_j \ge 	au)$ and $lpha_{	ext{crit}} = 0.05$.

---

## 5. Paired Effect Size & Statistical Comparative Metrics

### 5.1 Paired Difference in Recall ($\Delta 	ext{Recall}$)
$$\Delta 	ext{Recall}(A - B) = \hat{R}_A(	au_A) - \hat{R}_B(	au_B)$$

### 5.2 Host-Clustered Standard Error ($	ext{SE}_{	ext{boot}}$)
The empirical standard deviation of $\Delta 	ext{Recall}^{(b)}$ across $B = 2,000$ host-clustered bootstrap resamples:
$$	ext{SE}_{	ext{boot}} = \sqrt{ rac{1}{B-1} \sum_{b=1}^B \left( \Delta 	ext{Recall}^{(b)} - \overline{\Delta 	ext{Recall}}^* ight)^2 }$$

### 5.3 Discordant Pair Counts & McNemar Odds Ratio
From the paired contingency table:
- $b$: Number of trials recovered by Detector A but missed by Detector B ($A^+ B^-$).
- $c$: Number of trials missed by Detector A but recovered by Detector B ($A^- B^+$).
- Paired Odds Ratio: $	ext{OR} = b / c$ (undefined if $c = 0$).
