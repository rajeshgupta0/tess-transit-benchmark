# Detrending Method Scientific Audit & Comparative Benchmark

**Module Under Audit:** `src/tb/preprocess.py`  
**Underlying Engine:** Wōtan (Hippke et al. 2019) + Custom Flat Normalization  
**Date:** 2026-10-26  

---

## 1. Executive Summary

`src/tb/preprocess.py` specifies support for six detrending methods:
1. **`biweight`** (Time-windowed robust biweight location estimator; default protocol choice)
2. **`median`** (Time-windowed median filter)
3. **`savgol`** (Savitzky-Golay polynomial filter)
4. **`spline`** (Huber robust cubic spline via `hspline`)
5. **`none`** (Median flat normalization, zero high-pass filtering)
6. **`gp`** (Gaussian Process regression)

Each method was evaluated using authentic TESS Sector 14 light curves (`TIC 100011651`, $N=17,080$ cadences) with controlled BATMAN synthetic transit injections ($P = 3.5\text{ d}$, target depth $\delta = 3000\text{ ppm}$, $b = 0.2$).

---

## 2. Quantitative Comparison Table

All methods evaluated with a 0.5-day window length (`window_days: 0.5`, `break_tolerance_days: 0.5`):

| Method | Engine / Sub-method | Window Param | Residual $\sigma_w$ | Residual $\sigma_r$ | Realized Depth | Depth Retention | Status & Computational Viability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`biweight`** | Wōtan `biweight` | 0.5 d | 0.000388 | 0.000466 | 0.002995 | **99.82%** | **PASS / Recommended**. Optimal preservation of transit dips without edge artifacts. |
| **`median`** | Wōtan `median` | 0.5 d | 0.000388 | 0.000452 | 0.002873 | **95.76%** | **PASS**. Robust, slight boxiness at ingress/egress. |
| **`spline`** | Wōtan `hspline` | 0.5 d | 0.000388 | 0.000455 | 0.002889 | **96.30%** | **PASS**. Requires knots $\ge 4$; segments shorter than $4 \times \text{window}$ get NaN fallback. |
| **`none`** | Internal median norm | N/A | 0.000388 | 0.000490 | 0.003004 | **100.12%** | **PASS**. Preserves raw signal, but leaves all stellar variability intact. |
| **`savgol`** | Wōtan `savgol` | 361 cads (0.5 d) | 0.000388 | 0.000351 | 0.001923 | **64.10%** | **CAUTION**. Strongly attenuates unmasked transit dips ($\sim 36\%$ depth loss). |
| **`gp`** | Wōtan `gp` (sklearn) | kernel_size=0.5 d | — | — | — | — | **UNSUPPORTED AT SCALE**. $O(N^3)$ complexity without `celerite`/`celerite2`. Prohibitive runtime on 17k-pt light curves. |

---

## 3. Method-Specific Findings & Failure Modes

### A. Biweight (Recommended Baseline)
- **Strengths:** Iteratively downweights transit dips using Tukey's biweight kernel. Achieves $99.82\%$ depth retention without prior masking.
- **Runtime:** $\sim 0.15$ s per 27-day sector.
- **Edge Behavior:** Gracefully handles mid-sector momentum dumps via `break_tolerance_days`.

### B. Savitzky-Golay (`savgol`)
- **Gotcha:** SciPy `savgol_filter` requires `window_length` in integer cadences (odd integer) larger than polynomial order (`polyorder=2`). Passing float `0.5` causes `ValueError: polyorder must be less than window_length`.
- **Adaptation:** `src/tb/preprocess.py` automatically converts `window_days` to integer cadences ($cads = \text{round}(\Delta t / \text{cadence})$).
- **Scientific Limitation:** When detrending unmasked light curves, the least-squares polynomial pulls down into the transit, eroding $36\%$ of the signal. **Not recommended for blind transit search without masking.**

### C. Splines (`hspline`, `rspline`, `pspline`)
- **Gotcha:** Wōtan does not recognize generic `"spline"`. It provides `"hspline"` (Huber-loss spline), `"rspline"`, and `"pspline"` (P-spline, requires `pygam`).
- **Adaptation:** `src/tb/preprocess.py` routes `"spline"` to `"hspline"` (Huber robust spline).
- **Scientific Limitation:** Requires at least 4 knots per continuous segment. On fragmented data with segments $< 4 \times \text{window}$, segments receive NaN trends.

### D. Gaussian Processes (`gp`)
- **Gotcha:** Wōtan requires `kernel_size` parameter rather than `window_length`.
- **Hardware/Software Blocker:** `celerite`, `celerite2`, and `george` are not installed in the environment. Wōtan falls back to `scikit-learn`'s `GaussianProcessRegressor`, which scales as $O(N^3)$ operations and $O(N^2)$ memory. For $N=17,080$ cadences, matrix inversion requires $\sim 5 \times 10^{12}$ FLOPs ($\sim 30-60\text{ minutes}$ per star), making whole-sector batch runs infeasible.

### E. None (Flat Normalization)
- Divides by global median flux. Useful as an un-filtered control to measure raw stellar variability and white/red noise baseline.

---

## 4. Test Coverage & Verification

Controlled unit tests for detrending methods are added in `tests/test_r2_fixes.py` (`test_detrending_methods_finite_and_retention`):
- Finite values, preserved timestamps, length equality.
- Transit dip preservation metrics.
- Repeatability across repeated invocations.
