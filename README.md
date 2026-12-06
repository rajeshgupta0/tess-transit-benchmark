# Controlled Injection-Recovery Benchmark of BLS, TLS and an ML Candidate Re-ranker on TESS Light Curves

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python: 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/downloads/)
[![Protocol: Pre-specified & Hash-Sealed](https://img.shields.io/badge/Protocol-Pre--specified%20%26%20Hash--Sealed-green.svg)](protocols/R4_Protocol.md)

Controlled injection–recovery benchmark comparing deep learning (ML-A v2 TransitCNN) against classical periodic transit detectors (Transit Least Squares [TLS], Box Least Squares [BLS]) on real NASA TESS 2-minute PDCSAP light curves.

Repository Target: `https://github.com/rajeshgupta0/tess-transit-benchmark`

**Authors:** Rajesh Gupta, Dheeraj Patel, Dr. Ashish Kumar Mishra  
**Affiliation:** Department of Computer Science & Engineering, Bharat Ratna Babasaheb Bhimrao Ambedkar Rajkiya Engineering College Pratapgarh, Uttar Pradesh, India

---

## 1. Overview and Core Findings

The EXOAI-TESS benchmark provides a pre-specified, hash-sealed protocol (statistical plan); execution scripts and config recorded post hoc. It evaluates detectors on identical real TESS photometric noise across developmental (Sector 14), exploratory (Sector 15, B1/B2), and confirmatory (Sector 16, R4) cohorts.

Continuous noise sensitivity and population-averaged detection effects are evaluated using logistic regression fitted by BFGS with Huber-White host-clustered sandwich covariance (own implementation, fit_logistic_cluster_robust in scripts/paper_inputs/generate_results_v2h.py); SAP section 4 specified GEE with exchangeable correlation.

### Primary Confirmatory Findings (Sector 16 / R4, N = 478 Physical Injections, 160 Host Stars)
1. **Nominal False-Alarm-Gated Detection ($\text{FAR} \le 0.05$):**
   - **BLS:** 173 / 478 (36.19%)
   - **TLS:** 188 / 478 (39.33%)
   - **ML-A v2:** 0 / 478 (0.00%)
2. **Ungated Raw Top-1 Strict Recovery:**
   - **BLS:** 261 / 478 (54.60%)
   - **TLS:** 232 / 478 (48.54%)
   - **ML-A v2:** 191 / 478 (39.96%)
3. **ML-A Architecture & Re-ranking Dynamics:**
   - ML-A v2 is a compact dual-branch 1-D TransitCNN processing global (201-bin) and local (61-bin) phase-folded views, with 37,409 parameters, operating as a candidate re-ranker on BLS candidate proposal periods.
   - Its BLS-based frontend captures 316 / 478 (66.11%) true transit signals in its Top-5 candidate pool, and places the true period at Rank 1 in 262 / 478 (54.81%) cases.
   - However, the 1-D TransitCNN demoted 94 true transits away from Rank 1 while promoting only 23 transits into Rank 1 (a 4.09 : 1 demotion-to-promotion ratio), yielding a net loss of 71 transits relative to its own frontend.
4. **Statistical Hypothesis Testing (Sealed Protocol v2.3.0 & SAP Section 1.6):**
   - Per SAP Section 1.6, *"Formal confirmatory superiority is declared for primary hypothesis F-H1 or F-H2 if and only if BOTH of the following pre-specified criteria are satisfied: ... The lower bound of the two-sided 95% host-clustered bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$)."*
   - **F-H1 (ML-A v2 vs. BLS):** $\Delta = -36.19$ pp ($-173$ transits), $t = -15.87$; superiority not supported; 95% CI entirely below zero (host-clustered bootstrap 95% CI: $[-40.59\%, -31.66\%]$, exact two-sided binomial McNemar $p = 1.67 \times 10^{-52}$).
   - **F-H2 (ML-A v2 vs. TLS):** $\Delta = -39.33$ pp ($-188$ transits), $t = -17.26$; superiority not supported; 95% CI entirely below zero (host-clustered bootstrap 95% CI: $[-43.75\%, -34.94\%]$, exact two-sided binomial McNemar $p = 5.10 \times 10^{-57}$).
   - **RECOMP (TLS vs. BLS):** $\Delta = +3.14$ pp ($+15$ transits), exact two-sided McNemar $p = 0.0864$, mid-p $= 0.0681$, continuity-corrected $\chi^2 = 2.9254, p = 0.0872$. Host-clustered permutation test $p_{\text{perm, sup}} = 0.0648$ (10,000 sign-flips, seed 20261108). Host-clustered bootstrap 95% CI: $[-0.63\%, +7.08\%]$ spans zero; labeled as exploratory, unplanned, not significant at 0.05.
5. **CNN Score Compression:**
   - ML-A v2 sigmoid output scores are compressed ($<0.56$) across all evaluated cohorts (developmental, calibration, evaluation, and injection). Consequently, frozen decision thresholds ($0.755072$, $0.844281$, $0.887625$) yielded 0 false alarms but 0 detections. Threshold $0.844281$ (exact `0.8442808985710144`) originated in `pilot_out/R3/ml_a_thresholds.json:L2-L22` as the empirical maximum control score across $N=80$ Sector 14 validation controls under initial ML-A (`weights-9bb8d30a`) for nominal FAR $0.01$ and $0.001$ (also recorded in `reports/paper_inputs/tables_v2/threshold_lineage_v2.csv:L3`), before Protocol v2.2/v2.3 replaced strict $1\%$ FAR with undocumented $0.887625$.

---

## 2. Verification of Protocol Seals

To verify the cryptographic integrity of the pre-specified protocol suite and frozen model weights, execute the following one-line command from the repository root:
```bash
python -c "import hashlib; exp={'protocols/R4_Protocol.md':'1dc2caae803156ede3d938539f3d8f0316c2afc849f4b7640bedbb38c2da4467','protocols/Metrics_Definitions.md':'62a8dc4eb3f730ee45571c06db7c1bfe28996f06f882a11a3eb387076cbde79c','protocols/Statistical_Analysis_Plan.md':'61ad844505cd416452902432f5fd0d19ef5d3ff90167c3c5d679424a2beeae23','artifacts/ml_a/weights-v2-selected/artifact.bin':'2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2','artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin':'efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c'}; print('ALL 5 SEALS MATCH:', all(hashlib.sha256(open(p,'rb').read()).hexdigest()==h for p,h in exp.items()))"
```

---

## 3. System Environment and Dependencies

All confirmatory analyses ran on a Windows 11 build machine (Build 26100, host OS). Internal build working-directory paths appear only in archived raw provenance logs (excluded from Git; included in the Zenodo bundle).

Hardware and software environment configuration:
- **CPU:** Intel Core i7-12650H (10 cores, 16 threads, up to 4.7 GHz)
- **RAM:** 16.0 GB DDR4
- **OS:** Windows 11 Home Single Language (Build 10.0.26100)
- **Python:** 3.12.3 (64-bit)
- **PyTorch:** 2.9.1
- **Astropy:** 8.0.2
- **TransitLeastSquares (TLS):** 2.0.1
- **Lightkurve:** 2.6.0
- **batman:** 2.5.3
- **SciPy:** 1.16.3
- **NumPy:** 2.3.5
- **Pandas:** 2.3.3
- **Build Environment Lock:** Complete 194-package build freeze recorded in `requirements-lock-build.txt`. Core runtime dependencies specified in `requirements.txt`.

---

## 4. Repository Structure

```
transit-benchmark/
├── configs/                   # Frozen detector and benchmark configurations
│   ├── r4/                    # R4 confirmatory evaluation configs
│   ├── ml_a_v2/               # ML-A v2 training and ablation configs (CFG-01 to CFG-12)
│   └── pilot/                 # Exploratory and calibration configs
├── protocols/                 # Frozen protocol documents and cryptographic hashes
│   ├── R4_Protocol.md         # Sealed Protocol v2.3.0
│   └── Protocol_Hash.txt      # SHA-256 seal record
├── src/tb/                    # Core benchmark library
│   ├── detectors/             # BLS, TLS, and ML-A (TransitCNN) implementations
│   ├── injection.py           # Synthetic transit simulation engine using batman package
│   ├── preprocess.py          # SPOC 2-min cleaning and biweight detrending
│   ├── evaluation.py          # Strict/lenient recovery rules and metric scoring
│   └── tracking.py            # Audit logging and ledger tracking
├── scripts/                   # Deterministic execution pipelines
│   ├── paper_inputs/          # Production scripts for manuscript tables and figures
│   ├── r4_acquire_and_qc_cohort.py
│   ├── r4_generate_injections.py
│   └── r4_evaluate_detectors.py
├── reports/                   # Audit trails, execution logs, and paper inputs
│   ├── paper_inputs/          # tables_v2/, posthoc/, figures_v2/
│   ├── b2_calibration_manifest.csv   # B2 calibration controls (N=539)
│   ├── b2_evaluation_manifest.csv    # B2 evaluation controls (N=500)
│   └── r4_evaluation/         # Primary R4 evaluation results and ledgers
├── targets_r3_qc.csv          # Sector 14 R3 QC ledger (850 evaluated; 423 passed, 427 rejected)
├── targets_r3_split.csv       # Sector 14 R3 host split (400 stars: 240 train, 80 val, 80 test)
├── artifacts/ml_a/            # Serialized model weights and training histories
│   ├── weights-v2-selected/   # ML-A v2 production model (CFG-12)
│   ├── m3_candidate_aligned_v1/ # Historical ML-A v1 checkpoint (sealed read-only)
│   └── weights-9bb8d30a/      # Historic R3 weights
├── tests/                     # Automated verification and regression test suite (41 tests; plus 8 tests in viz/tests/)
├── viz/                       # Zero-network presentation dashboard (14 views: V1-V14)
├── LICENSE                    # MIT License
└── CITATION.cff               # Citation metadata
```

---

## 5. Data Availability and Provenance

All target light curves originate from the **NASA TESS SPOC 2-minute cadence PDCSAP flux** pipeline, publicly accessible through the Mikulski Archive for Space Telescopes (MAST; https://archive.stsci.edu/):
- **Quality Bitmask:** `17087` (removes severe anomalies, coarse pointing, desat).
- **Target Selection Lists:** Target manifests are preserved in `targets_r3_qc.csv`, `targets_r3_split.csv`, `reports/b2_calibration_manifest.csv`, `reports/b2_evaluation_manifest.csv`, and `reports/r4_acquisition/r4_target_manifest.csv` (`113,390` B, SHA-256 `395b7dfef6d74c34a14340a6c8126b2c376f9e44e303b1e33a29fdf6224556da`).
- **Pretrained Models and Weights:** Neural network weights (`artifact.bin`), training histories, and candidate feature representations are deposited under `artifacts/ml_a/` and sealed in `protocols/Protocol_Hash.txt`. R3 calibration thresholds (`pilot_out/R3/ml_a_thresholds.json`, `653` B, SHA-256 `5ec7324907bdb87b75265cd0be12da63f3ffc5979ed9a83d07de619e4c226ae6`) and R3 test evaluation CSVs (`pilot_out/R3/ml_a_test_null_results.csv`, `22,522` B, SHA-256 `1f126e887bec4555ed8bf1cabd6e1c4b47b263687538de3aedf67851143601c5`; `pilot_out/R3/ml_a_test_injection_results.csv`, `64,888` B, SHA-256 `0e260b0d270070ba05a52c20bf97e0ee565bfa315233d3df208ea2159d92c622`) are committed directly in Git.
- **Evaluation Outputs:** Machine-generated CSV ledgers for all physical injections (`reports/r4_injection/r4_accepted_injections.csv`, `241,165` B, SHA-256 `4b017967299676ed91f2fba526603d5d81fb88ee9ff122b89ebdb1ee9750251c`), controls, candidate extractions, and statistical inference tables are preserved in `reports/paper_inputs/` and `reports/r4_evaluation/`.
- **Archived Provenance Command Logs (Sanitized Copies Included in Zenodo Bundle):** Raw command logs contain internal Windows build-machine paths/usernames and are excluded from Git. The Zenodo archival bundle carries **SANITIZED** copies (`reports/zenodo_staging_v2p/...`, local paths replaced with `<WORKDIR>`); unmodified originals are kept in a private archive. Both original (private archive) and sanitized (Zenodo bundle) SHA-256 digests are recorded below:
  - `reports/r3_phase_b/command_log.md`: original `606,069` B, SHA-256 `e74a50901d225a9fe97d90e92bf179dc7d8e116441b2aaf6dd79779a9d2e7095` (private archive); sanitized `591,803` B, SHA-256 `db2a8060a3e06c961fdcabebb64dc50250c0a2b6a33fc4b6486236d3559c4678` (Zenodo bundle)
  - `reports/r3_phase_a/command_log.md`: original `50,524` B, SHA-256 `d4c482441cc02a27cbfeadf9d1d79f6eea40c47bf6159c7cebeda89c80c2c43a` (private archive); sanitized `48,054` B, SHA-256 `4fbb9b49cdb53c136607f864cac801c06f85cad7119c06dc724836ca3590ffb8` (Zenodo bundle)
  - `reports/independent_r2_audit/command_log.md`: original `58,156` B, SHA-256 `692d85e9f3502ffac5275ae5d359317bc6dc8714629eeb995f34ec4f92d167a1` (private archive); sanitized `55,976` B, SHA-256 `c31cbada1777dcd9fa5945df188b52954f1e35e4dde1e7c53fc52c6435539f80` (Zenodo bundle)
  - Ledger/README citations of `reports/<x>/command_log.md` refer to the sanitized copies at `reports/zenodo_staging_v2p/reports/<x>/command_log.md` (identical line numbers).
- **Zenodo Archival Bundle:** The complete archival data bundle (`tess-benchmark-tier1-core_v2.3.0.zip`, `tess-benchmark-tier1-lightcurves_v2.3.0.zip`, `tess-benchmark-tier2-b2-controls_v2.3.0.zip`, `README_ZENODO.txt`, and `SHA256SUMS.txt`), built from repository commit `4a2841e48c408b35123b90cd55c15c4878c2efa8` (`4a2841e`), is deposited on Zenodo at DOI [10.5281/zenodo.24898155](https://doi.org/10.5281/zenodo.24898155).
- **Reproducibility Code:** All code for light curve acquisition, injection generation, detector evaluation, and statistical hypothesis testing is available in this repository (`https://github.com/rajeshgupta0/tess-transit-benchmark`).
- **Preprocessing:** Applies 5.0$\sigma$ asymmetric upper clipping, biweight detrending with 0.5-day window (`wotan`), and transit period search over $[0.5, 13.0]$ days.

---

## 6. Execution Pipeline & Reproduction Steps

All steps are deterministic and record audit logs:
```bash
# 1. Run automated test suites separately (tests/: 41 passed; viz/tests/: 8 passed)
pytest -q tests/
pytest -q viz/tests/

# 2. Acquire and QC R4 Cohort (Sector 16)
python scripts/r4_acquire_and_qc_cohort.py

# 3. Generate physical transit injections
python scripts/r4_generate_injections.py

# 4. Execute confirmatory evaluation of detectors
python scripts/r4_evaluate_detectors.py

# 5. Generate benchmark tables and deviation ledger, and run verification
python scripts/paper_inputs/generate_results_v2l.py
python scripts/paper_inputs/generate_results_v2m.py
python scripts/paper_inputs/verify_paper_inputs_v2l.py
```

---

## 7. Limitations

In accordance with open science and rigorous astronomical benchmarking practices, several methodological limitations should be considered:
1. **Single-Sector Evaluation (Sector 16):** The primary confirmatory phase (R4) is conducted on single-sector TESS light curves ($\approx 27.4$-day baseline), restricting the searchable orbital period range to $P \in [0.5, 13.0]$ days with $\ge 2$ transits. Multi-sector transit searches, long-period systems, and multi-year systematics are outside the scope of this benchmark.
2. **Control Cohort Exclusions (TOI-Only):** Quiet control target acquisition excluded only known TESS Objects of Interest (TOIs), without cross-matching against broader non-TOI catalogs (e.g., SIMBAD, ground-based eclipsing binaries, or general variable star catalogs). Residual low-amplitude astrophysical variability may exist in control cohorts.
3. **Limb Darkening Mismatch:** Synthetic transit injections were synthesized with quadratic limb-darkening parameters $(u_1 = 0.40, u_2 = 0.25)$ using `batman` across both cohorts — Sector 14 R3 (`configs/pilot/pilot_r2.yaml:L26`, `configs/pilot/pilot_real.yaml:L26`, `pilot_out/R3/r3_injection_grid.csv`, `pilot_out/R3/validation_injection_grid.csv`) and Sector 16 R4 (`configs/r4/r4_injection.yaml:L33`, `reports/r4_injection/r4_accepted_injections.csv`) — whereas the default TLS detector (`src/tb/detectors/tls.py`, `transitleastsquares.tls_constants.DEFAULT_U`) evaluated quadratic stellar templates with solar limb darkening $(u_1 = 0.4804, u_2 = 0.1867)$.
4. **Control False Alarms:** Both BLS and TLS yielded 4 false alarms each on the 80 un-injected R4 evaluation controls at nominal FAR 0.05 (empirical FAR 5.0%, Clopper-Pearson 95% CI $[1.38\%, 12.31\%]$). These false alarms occurred across 5 TICs (`199667467`, `274280254`, `325901255`, `343661464`, `455693517`; see `reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv`), with light-curve flux RMS spanning $2,077.4$ to $94,501.3$ ppm; specific instrumental or astrophysical causes were not inspected.
5. **No BLS Power/Rank Feature Input to ML-A (Exploratory ML-B Ablation Performed Post Hoc):** The confirmatory ML-A v2 TransitCNN receives only normalized phase-folded flux representations (global and local views) without access to the frontend BLS periodogram power, SDE, transit depth, or proposal rank (observed R4 raw Top-1: 23 promotions, 94 demotions vs BLS frontend). An exploratory post hoc ablation (`ML_B_Preregistration_v2p.md`, `DEV-25` — **post hoc design** finalized after ML-A v2's confirmatory R4 results were known) fusing 8 `TRAIN`-standardized BLS scalar features with TransitCNN (`ML-B1`, R3-val selected seed `303`) raised matched-5% FAR R4 recovery from `ML-A v2` `44/478` (`9.21%`) to `163/478` (`34.10%`, McNemar `p=2.42e-29`), whereas the features-only linear control (`ML-B0`, seed `42`) reached `171/478` (`35.77%`) vs `BLS` `173/478` (`36.19%`; `ML-B1` vs `BLS`: `-2.09` pp, `p=0.2529`; `ML-B1` vs `ML-B0`: `-1.67` pp, `p=0.3891`). Under raw Top-1 re-ranking vs the 4-duration BLS frontend (`262/478`), `ML-B1` achieved `248/478` with `14` promotions and `28` demotions (`net=-14`, `-2.93` pp, exact McNemar `p=0.0436`, uncorrected). In `reports/paper_inputs/tables_v2/ml_b_per_seed_variability_v2p.csv`, `ML-B0` is a deterministic L2 logistic regression, so its 5 seeds are identical (`141/238` R3 val, `265/478` R4 raw Top-1, `171/478` R4 matched-5%) and carry no variance information.

---

## 8. Known Deviations and Execution Record

In accordance with open science standards, the following execution details are transparently documented (see [protocol_deviation_ledger_v2q.csv](reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv) and [checked_no_deviations_v2l.csv](reports/paper_inputs/tables_v2/checked_no_deviations_v2l.csv)):
1. **Period Grid Boundary:** The protocol explicitly specified a search grid of $P \in [0.5, 13.0]$ days (`protocols/archive_v2.1/R4_Protocol.v2.1.md:L234,L239`); the implemented search grid $[0.5, 13.0]$ days adhered to this protocol specification (confirmed not a deviation in `reports/paper_inputs/tables_v2/checked_no_deviations_v2l.csv`).
2. **Config Creation and Freeze Ledger:** `configs/r4/r4_evaluation.yaml` was created after `protocols/Protocol_Hash.txt` sealed the protocol documents and is not listed in `Protocol_Hash.txt` (original pre-git creation timestamp not recorded in `command_log.md`; first committed in `24994adb`).
3. **Repository Working Tree State:** Evaluation scripts and configs were executed from the working tree during Command 366 (`2026-11-12 18:23:31 UTC`, archived evaluation report `r4_confirmatory_evaluation_report.md:L10` — available sanitized in the Zenodo bundle instead of Git; `reports/r3_phase_b/command_log.md:L7165-L7169`) and committed post hoc.
4. **R3 Cohort Accounting & Test Set Opening:** The R3 development cohort evaluated 850 targets in `targets_r3_qc.csv` (423 passed QC, 427 rejected), selecting 400 hosts (240 train, 80 val, 80 test); 951 dev injections were evaluated. The R3 test partition was opened in Command 147 (`2026-10-28 22:02:35 UTC` / `2026-10-29 03:32:35 IST` per `pilot_out/R3/ml_a_test_null_results.csv` mtime; archived `phase_d0_scientific_interpretation_audit.md:L94` — available sanitized in the Zenodo bundle instead of Git — records `2026-10-29 03:25:54` local) for initial ML-A v1 evaluation; BLS and TLS baselines were never executed on the R3 test set. Early planning numbers 737/560 are not reproducible from any ledger.
5. **Title Evolution:** Protocol Section 1.1 title was "*Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves*"; confirmatory R4 detrending ran at `0.5` d unmasked (frozen), plus the post hoc exploratory `v2o` sweep in item 6.
6. **Exploratory Detrending Sweep (`v2o`, Post Hoc):** An exploratory post hoc biweight detrending sweep across 4 unmasked windows (0.3, 0.5, 1.0, 2.0 d) plus 2 oracle-masked settings (0.5 and 1.0 d, half-width `0.6 * T14`) is logged as `DEV-24` in [protocol_deviation_ledger_v2o.csv](reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv) (`disclosed_in_readme=Y` in `v2p`/`v2q`).
7. **Exploratory ML-B Baseline (`v2p`/`v2q`, Post Hoc Design, Not Confirmatory):** The ML-B architecture and experiment were finalized after ML-A v2's confirmatory R4 results were known (**post hoc design**), pre-registered in `protocols/exploratory/ML_B_Preregistration_v2p.md` (commit `d4efd88`, logged as `DEV-25` in [protocol_deviation_ledger_v2q.csv](reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)) prior to ML-B R4 evaluation. Only the pre-registration was committed before the R4 run; the ML-B training and evaluation scripts were committed afterwards (a38949c), tied to the pre-registration by its SHA-256 in stage1_summary_v2p.json and by the assertion in the evaluation script. Five seeds each of `ML-B1` (`TransitCNN` + 8 BLS scalar features) and `ML-B0` (deterministic L2 logistic regression on 8 BLS features only; all 5 seeds identical, carrying no variance information) were trained on R3 train/val only, selected on R3 val (`ML-B1` seed `303`, `ML-B0` seed `42`), calibrated on B2 (`N=539`, `protocol_round`), and evaluated once on R4 (`N=478`, `ml_b_r4_matched_far_v2p.csv`; raw Top-1 `ML-B1` vs 4-dur frontend: `14` promotions / `28` demotions, `p=0.0436` uncorrected). Confirmatory Phase R4 hypotheses (`F-H1..F-H8`) and frozen `artifacts/ml_a/*` remain unchanged.
8. **Sealed Protocol Headers:** Sealed protocol headers (`protocols/*`, including `protocols/archive_v*`) contain a local `"Workspace:"` path and are left unchanged to preserve the sealed SHA-256s.

---

## 9. Citation

If you use this benchmark software, datasets, or methodology, please cite:
```bibtex
@misc{gupta2026exoai_tess,
  title={Controlled Injection-Recovery Benchmark of BLS, TLS and an ML Candidate Re-ranker on TESS Light Curves},
  author={Gupta, Rajesh and Patel, Dheeraj and Mishra, Ashish Kumar},
  year={2026},
  howpublished={\url{https://github.com/rajeshgupta0/tess-transit-benchmark}},
  note={Software and data}
}
```
