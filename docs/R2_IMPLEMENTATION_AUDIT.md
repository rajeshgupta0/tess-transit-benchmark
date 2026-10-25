# R2 Implementation & Scientific Protocol Audit

**Date:** 2026-10-26  
**Repository:** `transit-benchmark` (`c:\ByteRanger\Codes\WorkSpace\transit-benchmark`)  
**Lead Engineer / Researcher:** Antigravity AI Assistant  

---

## 1. Baseline Repository Inspection (Section 1)

Before modifying code or running R2 experiments, the baseline state was audited and confirmed:

- **Git Branch:** `master`
- **Initial Commit:** `402a2e5 Initial commit: transit-benchmark framework`
- **Git Tags:** None prior to R1/R2 fixes.
- **Uncommitted Tracked Changes:** Modifications in `scripts/pilot_real.py` (Windows multiprocessing spawn guard), `scripts/run_experiment.py`, `src/tb/detectors/ml_a.py`, `src/tb/preprocess.py`, `src/tb/qc.py`, `tests/test_pilot_components.py`.
- **Existing Authentic Data:**
  - 36 authentic Sector 14 SPOC 2-minute cadence PDCSAP light curves located in `data/raw/lightkurve/mastDownload/TESS/`.
  - 36 SHA-256 checksums recorded in `data/raw/MANIFEST.json`. All 36 files exist and match their recorded checksums.
  - Authentic TOI catalog present at `data/raw/toi.csv` (8,153 entries, 3.8 MB).
  - Note: `data/raw/tess_s001_targets.csv` contains an old 404 HTML response; actual targets are loaded from `targets.csv`.
- **Preserved R1 Deliverables:**
  - `pilot_out/R1/pilot_report.md` (3,062 bytes)
  - `pilot_out/R1/qc_table.csv` (4,210 bytes, 35 targets evaluated, 21 passed)
  - `pilot_out/R1/null_results.csv` (4,370 bytes, 21 stars processed)
  - `pilot_out/R1/injection_results.csv` (6,538 bytes, 21 stars processed)
  - `pilot_out/R1/split.csv` (358 bytes, 21 stars partitioned train:12, val:4, test:5)
  - `pilot_out/R1/acquire_log.csv` (501 bytes, 35 stars acquired)
  - `results/logs/experiments.jsonl` (contains prior run logs)
  - **Policy Enforced:** R1 artifacts will remain untouched throughout all subsequent runs.
- **Stray Empty Run Directories:**
  - `pilot_out/run-20261026-004414` (verified empty)
  - `pilot_out/run-20261026-012240` (verified empty)
- **Literature References:**
  - `docs/refs/`: Directory and Pont, Zucker & Queloz (2006) PDF are not present in the workspace. In accordance with Section 11 instructions, citation of equations from this source is marked **BLOCKED** until the authentic PDF is provided.

---

## 2. Stage 1 Verification Gate — PASS

*Stage 1 encompasses Sections 1–4: Inspection, Four Required Fixes, Test Suite, and Git Checkpoint.*

- **Fix A (Limb-darkening-aware injection depth):** **PASS**
  - Implemented `limb_dark_intensity_factor` and `k_from_depth` with BATMAN numerical refinement in `src/tb/injection.py`.
  - Injected model central depths match requested depth to within $<0.01\%$ across test parameters (ratio $0.9999 \pm 0.0001$).
  - Carried `depth_ratio`, `u1`, `u2`, and `ld_factor` into injection result tables.
- **Fix B (Tmag prefilter before downloading):** **PASS**
  - Implemented prefiltering in `scripts/pilot_real.py` (`acquire` stage) to check $8.0 \le T_{\text{mag}} \le 13.0$ and drop invalid/NaN values prior to download.
  - Updated `scripts/make_targets.py` to preserve catalog `tmag` and save query provenance.
  - Enriched existing `targets.csv` with authentic MAST catalog Tmag (100% finite, 0 missing) and wrote `data/raw/targets_provenance.json`.
  - Guaranteed deterministic `--limit` application after filtering.
- **Fix C (Portable POSIX manifest paths & verification):** **PASS**
  - Updated `src/tb/acquire.py` (`write_manifest` and new `verify_manifest`) to enforce POSIX-style relative paths (`/`) across Windows and Unix.
  - Normalized `data/raw/MANIFEST.json` and `MANIFEST.json`. All 36 authentic FITS files verified with exact SHA-256 hashes.
- **Fix D (Camera/CCD-aware QC reporting):** **PASS**
  - Added `camera` and `ccd` columns to `qc_table.csv` in `scripts/pilot_real.py`.
  - Implemented `camera_ccd_summary` in `src/tb/qc.py` to report sample count, pass rate, median valid fraction, and reason breakdown grouped by camera/CCD.
- **Idempotent Patch Script:** **PASS**
  - Created `apply_patches.py`. Executed and verified idempotent behavior (`[IDEMPOTENT CHECK] All 4 fixes verified`).
- **Test Suite Execution:** **PASS**
  - Command: `python -m pytest tests/ -v --tb=short`
  - Result: **30 passed in 8.25s** (including dedicated tests in `tests/test_r2_fixes.py`).
- **Git Checkpoint:** **PASS**
  - Commit Hash: `556cf2a`
  - Checkpoint Tag: `pilot-r1-fixes`
  - Removed stray empty directories: `pilot_out/run-20261026-004414` and `pilot_out/run-20261026-012240`.

---

## 3. Stage 2 Verification Gate — PASS

*Stage 2 encompasses Sections 5–7: Detrending Audit, ML-A Review, and R2 Scientific Protocol Freeze.*

- **Section 5 (Detrending Method Audit):** **PASS**
  - Evaluated all 6 candidate methods (`biweight`, `median`, `savgol`, `spline`, `none`, `gp`) on authentic TESS Sector 14 data with injected controlled transit signals.
  - Documented findings in [`docs/DETRENDING_METHOD_AUDIT.md`](file:///c:/ByteRanger/Codes/WorkSpace/transit-benchmark/docs/DETRENDING_METHOD_AUDIT.md).
  - Biweight confirmed as optimal baseline: $99.82\%$ transit depth retention and low residual red noise ($\sigma_r = 4.66 \times 10^{-4}$).
  - Documented Savitzky-Golay attenuation ($\sim 36\%$ depth loss without masking) and GP $O(N^3)$ computational scaling limitation without `celerite`.
  - Added unit test `test_detrending_methods_finite_and_retention` to test suite.
- **Section 6 (ML-A Pipeline Review):** **PASS**
  - Inspected `src/tb/detectors/ml_a.py`, `scripts/run_experiment.py`, and `tests/test_ml_a.py`.
  - Confirmed: Light curves are standardized independently per target in `phase_fold_and_bin`; no global dataset scaler exists to cause cross-split leakage.
  - Confirmed: Target-disjoint partitioning enforced strictly; model weights trained on training targets only.
  - Added target leakage test (`test_mla_no_target_leakage_across_splits`) and candidate period edge case test (`test_extract_bls_candidates_edge_cases`). All 7 ML-A tests pass.
- **Section 7 (R2 Scientific Protocol Freeze):** **PASS**
  - Formulated and frozen protocol in [`docs/R2_SCIENTIFIC_PROTOCOL.md`](file:///c:/ByteRanger/Codes/WorkSpace/transit-benchmark/docs/R2_SCIENTIFIC_PROTOCOL.md).
  - Specifies: Target inclusion ($8.0 \le T_{\text{mag}} \le 13.0$, non-TOI), valid fraction $\ge 80\%$, star-disjoint 60/20/20 split, quadratic limb darkening depth calibration (Fix A), BLS/TLS search grid, validation-only threshold calibration (nominal 10% FAR at pilot scale, 5% sensitivity check, 1% marked inconclusive), separate `R2_ORACLE` run, and computational constraints.

**Stage 2 Status:** **PASS**


