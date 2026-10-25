# EXOAI-TESS R2 Scientific Protocol Specification

**Status:** FROZEN  
**Protocol Version:** 2.0.0  
**Effective Date:** 2026-10-26  
**Sector / Mission:** TESS Sector 14, SPOC 2-minute cadence PDCSAP light curves  

---

## 1. Target Inclusion & Exclusion Rules

1. **Source Catalog:** TESS Input Catalog (TIC v8.2) queried through MAST.
2. **Magnitude Constraints:** $8.0 \le T_{\text{mag}} \le 13.0$ inclusive.
   - Missing or non-finite $T_{\text{mag}}$ stars are strictly excluded prior to download.
   - Stars brighter than $T_{\text{mag}} < 8.0$ (saturation / non-linear pixels) or fainter than $T_{\text{mag}} > 13.0$ (photon-noise dominated) are excluded.
3. **Astrophysical Exclusions:**
   - Pre-screened against the ExoFOP-TESS TOI catalog (`data/raw/toi.csv`). Known TOIs and confirmed planetary hosts are excluded from the null search set (`require_not_in_toi: true`).
4. **Target Pre-filtering:** Enforced *before* network download to preserve bandwidth and eliminate unviable observations deterministically.

---

## 2. Quality Control (QC) & Clean Criteria

All acquired light curves must satisfy the following validation criteria:
- **Minimum Data Points:** $N_{\text{valid}} \ge 10,000$ finite flux points.
- **Valid Fraction:** $\text{vf} = N_{\text{valid}} / N_{\text{expected}} \ge 0.80$ ($80\%$).
  - Expected cadences: $\text{round}(\Delta t / \Delta t_{\text{cadence}}) + 1$ over the finite time span.
- **Maximum Data Gap:** $\text{gap}_{\max} \le 6.0$ days (mid-sector orbital downlink gap is typically $\sim 1.0$ day).
- **Flux Integrity:** Strictly positive median flux ($\text{median}(f) > 0$).
- **Time Monotonicity:** Timestamps must be strictly increasing ($\Delta t > 0$).
- **Outlier Cleaning:** Asymmetric outlier clipping via `preprocess.clean(upper_clip_sigma=5.0)` — preserves negative planetary transit dips while clipping positive stellar flares and cosmic ray hits.
- **Provenance Metadata:** Camera and CCD identifiers extracted from FITS headers and recorded for spatial failure clustering analysis.

---

## 3. Dataset Partitioning & Disjoint Split

To guarantee zero data leakage between model calibration and evaluation:
- **Partitioning Level:** Star-disjoint (grouped strictly by `tic_id`). No target may appear in more than one partition.
- **Split Proportions:**
  - Training: $60\%$
  - Validation: $20\%$
  - Test (Held-Out): $20\%$
- **RNG Seed:** Fixed seed `20261026`.
- **Usage Policy:**
  - Detection thresholds calibrated **only** on the Validation split.
  - Held-out Test split evaluated **only once** for final reporting (`tracking.test_already_used` guard enforced).

---

## 4. Detrending & Noise Estimation

- **Primary Detrending Engine:** Wōtan biweight filter (`method: biweight`, `window_days: 0.5` = 12.0 hours, `break_tolerance_days: 0.5`).
- **Transit Masking Policy:**
  - Real Null Pipeline: **Always detrended unmasked** (`detrend_masked: false`).
  - Synthetic Injection: Detrended unmasked in standard benchmark; detrended with true transit mask in separate `ORACLE` benchmark.
- **Noise Metrics (Pont et al. 2006):**
  - White noise $\sigma_w$: Computed via MAD of first differences ($\sigma_w = 1.4826 \times \text{MAD}(\Delta f) / \sqrt{2}$).
  - Red noise $\sigma_r$: Binned scatter over transit timescales (0.5 h, 1.0 h, 2.0 h = 15, 30, 60 cadences):
    $$V(n) = \frac{\sigma_w^2}{n} + \sigma_r^2 \implies \sigma_r = \sqrt{\max\left(0, \text{median}\left(\sigma_n^2 - \frac{\sigma_w^2}{n}\right)\right)}$$

---

## 5. Synthetic Transit Injection Protocol

- **Transit Generator:** BATMAN (Kreidberg 2015) non-linear model.
- **Stellar Limb Darkening:** Quadratic limb darkening with TESS bandpass coefficients $[u_1, u_2] = [0.40, 0.25]$.
- **Depth Calibration (Fix A):**
  - Requested depth defined at center of transit: $\delta_{\text{target}}$.
  - Local intensity factor at impact parameter $b$:
    $$C(b, u_1, u_2) = \frac{1 - u_1(1 - \sqrt{1 - b^2}) - u_2(1 - \sqrt{1 - b^2})^2}{1 - u_1/3 - u_2/6}$$
  - Radius ratio $k = R_p / R_{\star}$ computed via `k_from_depth` with 1-step numerical refinement.
  - Realized depth $d = 1 - \min(\text{model})$ must match $\delta_{\text{target}}$ within tolerance ($|\text{ratio} - 1| \le 0.05$).
- **Parameter Distributions:**
  - Orbital Period $P$: $0.5 - 13.0$ days (log-uniform).
  - Target Signal-to-Red-Noise $S_r$: $3.0 - 20.0$ (log-uniform).
  - Impact parameter $b$: $0.0 - 0.8$ (uniform).
  - Transit epoch $t_0$: Uniformly drawn over $[t_{\min}, t_{\min} + P]$.
  - Physical validity gate: $a / R_{\star} > 1 + k$, $k \le 0.3$.

---

## 6. Detector Search & Recovery Criteria

- **Detectors:**
  1. **BLS** (Astropy BoxLeastSquares): Standard periodic box-least-squares search.
  2. **TLS** (TransitLeastSquares 2.0.1): Physically motivated transit search with limb-darkened template cache.
- **Grid Range:**
  - Periods: $0.5$ to $13.0$ days.
  - Durations: $0.04, 0.06, 0.09, 0.13, 0.20, 0.30$ days.
  - Frequency oversampling: standard autoperiod grid.
  - TLS threading: Single-thread safe mode on Windows (`tls_threads: 1`).
- **Recovery Criteria:**
  - Strict Period Match: $|\hat{P} - P_{\text{true}}| / P_{\text{true}} \le 0.01$ ($1\%$).
  - Alias Matches Accepted: Harmonic ratios $[0.5, 2.0, 1/3, 3.0, 1.5, 2/3]$ within $1\%$.
  - Detection Gate: Candidate detection score $\ge \text{threshold}$ calibrated on validation nulls.

---

## 7. Threshold Calibration & Evaluation Metrics

- **Validation Calibration:**
  - False Alarm Rate (FAR) target calibrated empirically on **Validation Nulls only**.
  - Target Nominal FAR: $10\%$ at pilot scale ($N_{\text{val}} \le 100$ stars); $5\%$ reported as sensitivity check.
  - **1% FAR Full Protocol Notice:** A 1% FAR cannot be statistically resolved at $N_{\text{val}} \le 100$ (e.g. $1 / 100 = 0.01$, Poisson uncertainty exceeds the estimate). Any 1% FAR claim at pilot scale is marked **INCONCLUSIVE**.
- **Performance Metrics:**
  - Recall / Sensitivity on Injections: $R = \text{Recovered} / \text{Injected}$.
  - False Alarm Rate on Nulls: $\text{FAR} = \text{False Detections} / N_{\text{null}}$.
  - Confidence Intervals: 95% Clopper-Pearson exact binomial intervals.
  - Stratification: Performance evaluated across $\sigma_r$ tertiles (Low, Mid, High).

---

## 8. Separate Oracle-Masked Comparison

- **Run Identifier:** `R2_ORACLE`
- **Definition:** Transit model points are excluded from trend estimation during detrending (`transit_mask = (model < 1.0)`).
- **Purpose:** Measures the theoretical upper bound on sensitivity when stellar variability is removed without transit distortion.
- **Separation Policy:** Oracle metrics are reported strictly in separate tables and never pooled with blind search results.

---

## 9. Failure Conditions & Limitations

1. **Small Sample Regime:** Confidence intervals are wide when $N \le 100$.
2. **Single Sector Baseline:** Periods are bounded at 13.0 days ($< 27\text{ d} / 2$) to ensure $\ge 2$ transit events.
3. **GP Scalability:** Full Gaussian Process detrending is excluded from large-scale batch runs due to $O(N^3)$ computational scaling in the absence of `celerite`.
