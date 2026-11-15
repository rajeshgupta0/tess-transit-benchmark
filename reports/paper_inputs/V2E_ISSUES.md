# EXOAI-TESS Benchmark: Manuscript Preparation and Release Audit (v2e Issues)

**Audit Date:** 2026-11-16  
**Auditor:** Antigravity AI Assistant  
**Repository:** `transit-benchmark` (`https://github.com/rajeshgupta0/tess-transit-benchmark`)  
**Commit Context:** Pre-release verification for `release/paper-v2d`  

---

## 1. Task 1 Reconciliations and Discrepancies

### 1a. Correlated Red Noise ($\sigma_r$) Units, True Definition, and Strata Labeling Discrepancy

- **Code Trace:**
  - Implemented in `src/tb/rednoise.py` via function `estimate_sigma_r(flux, cadence_min, timescales_hours=(0.5, 1.0, 2.0))`.
  - Implements the analytical formulation of Pont, Zucker, & Queloz (2006, MNRAS, 373, 231, Eq. 2):
    $$V(n) = \frac{\sigma_w^2}{n} + \sigma_r^2 \implies \sigma_r = \sqrt{\max\left(0, \operatorname{median}\left(\sigma_n^2 - \frac{\sigma_w^2}{n}\right)\right)}$$
    where $\sigma_w$ is the white noise estimate derived from the median absolute deviation (MAD) of successive first differences ($\sigma_w = \operatorname{MAD}(\Delta f) / \sqrt{2}$) on relative normalized flux (dimensionless, median flux normalized to 1.0).
- **True Definition and Physical Unit:**
  - $\sigma_r$ is strictly **dimensionless** (relative fractional flux variation). Across R4 Sector 16 injection host light curves, $\sigma_r$ spans from 0 to $\sim 10^{-3}$ with a median of $6.9 \times 10^{-5}$ ($0.000069$, or $69$ parts per million / ppm) and mean of $2.33 \times 10^{-4}$ ($233$ ppm).
  - In astrophysical literature and GEE regression models, it is frequently expressed in units of **ppm** ($\sigma_r \times 10^6$) for readability.
- **Source of Discrepancy ($1.04\text{--}1.28$ vs $\sim 10^{-4}$):**
  - In `scripts/paper_inputs/generate_all_tables_v2.py` (line 424), tertile binning was applied via:
    `pd.qcut(acc["sigma_r"], q=3, labels=["Low Red Noise (<1.04)", "Medium Red Noise (1.04-1.28)", "High Red Noise (>1.28)"])`.
  - The cutpoint values $1.04$ and $1.28$ in the string labels were mistakenly copied from a variance ratio / $\beta$ noise factor or magnitude binning rubric. However, the underlying partition correctly divides the actual $\sigma_r$ data into three empirical tertiles:
    1. Low Red Noise: $\sigma_r \le 3.59 \times 10^{-5}$ ($< 36$ ppm; $N=159$)
    2. Medium Red Noise: $3.59 \times 10^{-5} < \sigma_r \le 1.22 \times 10^{-4}$ ($36\text{--}122$ ppm; $N=160$)
    3. High Red Noise: $\sigma_r > 1.22 \times 10^{-4}$ ($> 122$ ppm; $N=159$)
- **Canonical Sentence for Manuscript:**
  > "Correlated red noise $\sigma_r$ is defined following Pont et al. (2006) as the excess bin-to-bin scatter over white noise of relative normalized flux (dimensionless, median $6.9 \times 10^{-5}$ or $69$ ppm across R4 injection hosts); red-noise tertiles correspond to $\sigma_r < 36$ ppm, $36\text{--}122$ ppm, and $> 122$ ppm."

---

### 1b. Definitional Reconciliation: BLS Frontend Rank-1 (262 Hits) vs Standalone BLS Strict Top-1 (261 Hits)

- **Empirical Observation:**
  - Section 3.6 (`r4_ranking_v2.csv` / `r4_rank_changes_v2.csv`): ML-A frontend candidate proposal (BLS rank 1) recovers **262 / 478 (54.81%)** injections.
  - Section 3.1 (`r4_primary_endpoint_v2.csv`): Standalone BLS raw ungated Top-1 recovers **261 / 478 (54.60%)** injections.
- **Exact Definitional Cause:**
  - In `scripts/r4_evaluate_detectors.py`:
    - Standalone BLS (Step 3) searches a standard **6-duration grid**: `[0.04, 0.06, 0.09, 0.13, 0.20, 0.30]` days with `bls.autoperiod(bls_durs, minimum_period=0.5, maximum_period=13.0, frequency_factor=1.0)`.
    - ML-A candidate extraction (Step 4, `extract_bls_candidates` in `src/tb/detectors/ml_a.py`) utilizes a **4-duration training-aligned grid**: `[0.04, 0.08, 0.12, 0.20]` days with `bls.autoperiod(durations, minimum_period=0.5, maximum_period=13.0, frequency_factor=1.0)`.
  - Because `autoperiod()` period frequency spacing and duration trial combinations differ between 4-duration and 6-duration searches, the argmax period peak differs on exactly **13 out of 478 injections**:
    - In **7 injections** (e.g., TIC 159877673 trial 0, TIC 236767740 trial 0, TIC 409477086 trial 0), the 4-duration grid identified the true transit period as Rank 1 while the 6-duration grid chose an alias or noise peak.
    - In **6 injections** (e.g., TIC 141819864 trial 1, TIC 155873169 trial 1, TIC 233309592 trial 1), the 6-duration grid identified the true period while the 4-duration grid chose an alias or subharmonic.
    - Net difference: $262 - 7 + 6 = 261$ hits (net difference of $+1$ candidate).
- **Canonical Sentence for Manuscript:**
  > "The ML-A frontend candidate proposal extracts the top-1 candidate from a training-aligned 4-duration BLS grid ([0.04, 0.08, 0.12, 0.20] d; 262/478 strict matches), whereas standalone BLS evaluates a standard 6-duration grid ([0.04, 0.06, 0.09, 0.13, 0.20, 0.30] d; 261/478 strict matches); peak selection differs on 13 injections (7 recovered only by 4-duration, 6 only by 6-duration, net difference +1)."

---

### 1c. Title Alignment and Evolution

- **Protocol & Design Title (Protocol v1.1 / Memory):**
  - *"Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves"*
- **Current Repository & CITATION.cff Title:**
  - *"Controlled Injection-Recovery Comparison of Deep Learning and Classical Transit Detectors on TESS Light Curves: Statistical Sensitivity and Detector Overlap"*
- **Audit Decision:**
  - Both titles are valid and documented. The repository and citation title reflects the finalized benchmark scope covering statistical sensitivity, threshold calibration, and detector overlap across BLS, TLS, and ML-A. Neither title will be overwritten; both are acknowledged in documentation.

---

### 1d. Protocol Claims and Wording Audit

- **Review of README.md and CITATION.cff:**
  - Audited for unsupported claims of external pre-registration (e.g., "preregistered on OSF").
  - The repository strictly adheres to the approved phrasing:
    `"pre-specified, hash-sealed protocol (statistical plan); execution scripts and config recorded post hoc"`.
  - In `README.md` Section 6, subheading was adjusted from "Config Registration Timestamp" to "Config Creation Timestamp" for precision.

---

## 2. Release Hygiene & Environment Audit (Task 5)

### 2a. Sensitive String and Information Leakage Scan

A full text inspection was conducted across configuration, manifest, and execution tracking ledgers:
- `env.json`: Contains Python version (3.12.3), OS platform (`Windows-11-10.0.26300-SP0`), core dependency versions, and base git commit hash (`402a2e5`). 0 absolute local filesystem paths, 0 user account names (`rajes`, `ByteRanger`), 0 API keys/tokens, and 0 personal email addresses.
- `MANIFEST.json`: Contains repository file manifest and cryptographic SHA-256 hashes. 0 absolute paths, 0 usernames, 0 tokens, 0 emails.
- `results/logs/experiments.jsonl`: Contains run metadata and relative experiment artifact paths (e.g., `results\runs\20261026-004855-4baf2eaea0dd-2205\metrics.json`). 0 absolute paths, 0 usernames, 0 tokens, 0 emails.

### 2b. LaTeX Compiler Environment Notice

- Neither `pdflatex`, `latexmk`, nor `xelatex` is installed on the local execution host environment.
- The manuscript skeleton and generated tables have been prepared strictly under standard Elsevier `elsarticle` formatting (`paper/main.tex`, `paper/tables/*.tex`, `paper/figures_captions.tex`), ready for direct build via MiKTeX/TeX Live or cloud compilation on Overleaf.

### 2c. Large File Exclusions (> 5 MB)

The repository working tree contains 18 files exceeding 5 MB, all of which are raw FITS downloads, zipped archives, or large interim metadata:
- `pilot_out.zip` (3,093 MB)
- `pilot_out/b2_controls.zip` (2,039 MB)
- `data.zip` (721 MB)
- `pilot_out/lc.zip` (90 MB)
- `pilot_out/R4/fits/*.fits` (11 FITS files, 10--16 MB each)
- `reports/ml_a_phase_p3_sector15_raw_metadata.csv` (7.95 MB)
- `artifacts.zip` (6.04 MB)

All 18 files are excluded from git tracking via `.gitignore` rules (`*.zip`, `*.fits`, `pilot_out/`, `data/`, and `reports/ml_a_phase_p3_sector15_raw_metadata.csv`).
Total files currently tracked in git: 47 (all $< 5$ MB).
