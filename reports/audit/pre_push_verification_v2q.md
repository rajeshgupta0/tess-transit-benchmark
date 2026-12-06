# EXOAI-TESS Pre-Push Verification Report (`v2q`)

Generated on `release/clean-v2g` at base commit `2c1e4c71c16d3c41b2a14bb51622716ca847a8bf` prior to committing this report file. Original protocol files, `v2m`/`v2o` ledgers, `artifacts/ml_a/*`, ML-B result CSVs (`ml_b_*_v2p.csv`, `ml_b_r4_trials_v2p.csv`), and original `command_log.md` files were not modified.

---

## 1. Viz Ledger Consistency (`V13` & `viz_offline_v2q.zip`) — PASS

- **Inspection of `V13` (`viz/app.js`):** `V13` only listed `"reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv"` in its `sources` metadata array; `V13` `caption()`, `controls()`, and `render()` did not read `D.deviation_ledger_v2o` or display any deviation ledger rows/counts (it reads `detrending_sweep_recovery_v2o`, `detrending_sweep_raw_v2o`, `detrending_detector_contrasts_v2o`, and `detrending_baseline_parity_v2o`).
- **Action Taken:** Removed `protocol_deviation_ledger_v2o.csv` from `V13.sources` (`viz/app.js`), from `SOURCE_FILES` and `payload["deviation_ledger_v2o"]` (`viz/build_viz_data.py`), and from `viz/tests/test_viz_data.py`. Rebuilt `viz/data.js`, `viz/README.md` (`41` tracked source hashes), and created `viz_offline_v2q.zip`. Kept `reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv` untouched on disk (`sha256=d5c53bc47926d53c66c788c0d6272906980e160a7d393d6968fb886641260584`).

**`viz_offline_v2q.zip` Checksum & Contents:**
- `viz_offline_v2q.zip`: `112745` bytes, `sha256=598af1222b428863a62834c8fd95d9e08c6c04bf1d74175ce504dcd4e9ebbd17`
```text
viz/index.html | 2636 bytes | sha256=7bce4ec3b09869c3bdda766bc916a67155da2187a2c411248ac6219f133d2697
viz/style.css | 8555 bytes | sha256=8ee2762213f9bc0cfc22e3a6b9e0d51d6948c74cb18fc1a69c0c8896f2988602
viz/app.js | 94479 bytes | sha256=be716986ecd85cc2202d1773a64551b47abdb040ab1c06a4a67af93944609bbd
viz/data.js | 853588 bytes | sha256=0ddfd7e3c6a946b44bb5b67dcecc750856f1a1c5d28c9c08c8d14de4334a0eae
viz/README.md | 7267 bytes | sha256=c650a33b9b4f730a8fe549a0ec5d3eb15ede9032bf53870b01ae82a21cffc904
```

**Raw `grep -rn "ledger_v2o" viz/` output:**
```text
exit_code=1
```

**`pytest -q viz/tests`:**
```text
........                                                                 [100%]
8 passed in 0.12s
```

---

## 2. View Count Consistency (`viz/app.js` vs `README.md`) — PASS

- **Exact count of views registered in `viz/app.js`:** **14** (`V1`..`V14`)
```text
V1: V1 Confirmatory Recall — V1: Primary Confirmatory Recall (Nominal FAR <= 0.05) vs Raw Top-1 (N=478)
V2: V2 Matched FAR — V2: B2-Calibrated Matched-FAR Recovery & Quantile Rule Sensitivity
V3: V3 Sensitivity Curve — V3: Sensitivity vs Empirical FAR Curve (0.5% - 20.0% FAR) & Partial AUC
V4: V4 Re-ranking Funnel — V4: Three-Stage Re-ranking Attrition & Promotion/Demotion Dynamics
V5: V5 Noise Strata — V5: Stratified Recovery at Matched 5% FAR (B2 Calibrated) & sigma_r Within S_r
V6: V6 Empirical FAR — V6: Empirical Control False Alarm Rates & F-D1 Calibration Drift
V7: V7 Logit & Holm — V7: Pairwise Clustered Logistic Regression & Holm Family (K=27)
V8: V8 Score Compression — V8: ML-A v2 Score Compression Across Cohorts & Frozen Threshold Mismatch
V9: V9 Detrending — V9: Exploratory Post Hoc Oracle-Masked vs Unmasked Detrending (R4, N=478)
V10: V10 Ungated Strata & SNR — V10: Ungated Top-1 Strata, SNR < 10.7 Threshold & Pont Red-Noise Zeros
V11: V11 Cohort & FAs — V11: R4 Cohort Accounting, R4 Eval Control False-Alarm TICs & Non-Deviations
V12: V12 Deviations & Caveats — V12: Protocol Deviation Ledger (v2q, N=23) & Verbatim Repository Limitations
V13: V13 Detrend Sweep — V13: Exploratory Biweight Detrending Window & Masking Sweep (R4, N=478)
V14: V14 Exploratory ML-B — V14 (EXPLORATORY): ML-B Feature Ablation vs Frozen Baselines on R4 (N=478, Post Hoc)
```
- **`README.md` verification:** Added explicit `viz/` repository tree entry naming `14 views: V1-V14`:
```text
README.md:L108: ├── tests/                     # Automated verification and regression test suite (41 tests; plus 8 tests in viz/tests/)
README.md:L109: ├── viz/                       # Zero-network presentation dashboard (14 views: V1-V14)
README.md:L136: # 1. Run automated test suites separately (tests/: 41 passed; viz/tests/: 8 passed)
README.md:L138: pytest -q viz/tests/
```

---

## 3. Pre-Push Gates (Raw Command Outputs) — PASS

### 3(a) Top 20 Largest Tracked Files (`git ls-files -z | xargs -0 du -b | sort -rn | head -20`)
```text
1519678	pilot_out/b1_detrending/b1_trial_checkpoint.csv
1112490	reports/paper_inputs/tables_v2/zenodo_bundle_manifest_v2p.csv
853588	viz/data.js
680376	reports/b2_control_cohort_manifest_remediated.json
680376	reports/b2_control_cohort_manifest.json
628317	reports/r4_evaluation/r4_bls_candidates.csv
601548	reports/b2_control_cohort_manifest_v1_original.json
591803	reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md
571998	reports/r4_evaluation/r4_mla_candidates.csv
571998	pilot_out/R4/r4_mla_candidates.csv
512785	reports/paper_inputs/figures_v2/fig7_detrending_b1.png
477873	artifacts/ml_a/weights-v2-selected/artifact.bin
477873	artifacts/ml_a/weights-v2-cfg_12/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_11/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_10/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_09/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_08/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_05/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_04/artifact.bin
477745	artifacts/ml_a/weights-v2-cfg_03/artifact.bin
```

### 3(b) Token / Path / Secret Scan Over Tracked Files + 3 Sanitized Logs
```text
PATTERN 'ByteRanger': hits=34
  docs/R2_IMPLEMENTATION_AUDIT.md:4: **Repository:** `transit-benchmark` (`<WORKDIR>`)
  docs/R2_IMPLEMENTATION_AUDIT.md:76: - Documented findings in [`docs/DETRENDING_METHOD_AUDIT.md`](<WORKDIR>/docs/DETRENDING_METHOD_AUDIT.md).
  docs/R2_IMPLEMENTATION_AUDIT.md:86: - Formulated and frozen protocol in [`docs/R2_SCIENTIFIC_PROTOCOL.md`](<WORKDIR>/docs/R2_SCIENTIFIC_PROTOCOL.md).
  protocols/Metrics_Definitions.md:9: **Workspace:** `<WORKDIR>`
  protocols/Protocol_Hash.txt:8: **Workspace:** <WORKDIR>
  protocols/R4_Protocol.md:9: **Workspace:** `<WORKDIR>`
  protocols/Statistical_Analysis_Plan.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v1/Metrics_Definitions.v1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v1/Protocol_Hash.v1.txt:8: **Workspace:** <WORKDIR>
  protocols/archive_v1/R4_Protocol.v1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v1/Statistical_Analysis_Plan.v1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.1/Metrics_Definitions.v2.1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.1/Protocol_Hash.v2.1.txt:8: **Workspace:** <WORKDIR>
  protocols/archive_v2.1/R4_Protocol.v2.1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.1/Statistical_Analysis_Plan.v2.1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.2/Metrics_Definitions.v2.2.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.2/Protocol_Hash.v2.2.txt:8: **Workspace:** <WORKDIR>
  protocols/archive_v2.2/R4_Protocol.v2.2.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.2/Statistical_Analysis_Plan.v2.2.md:9: **Workspace:** `<WORKDIR>`
  protocols/sector15_r4_experimental_protocol.md:7: **Workspace:** `<WORKDIR>`
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:115: f"**Benchmark Workspace:** `<WORKDIR>`  \n"
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:118: f"**Associated Changelog:** [CHANGELOG.md](<WORKDIR>/reports/paper_inputs/CHANGELOG.md)\n")
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:123: "- **Workspace Path:** `<WORKDIR>`\n"
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:305: "1. **Figure 1:** [fig1_sensitivity_vs_far.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig1_sensitivity_vs_far.
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:306: "2. **Figure 2:** [fig2_candidate_attrition_waterfall.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig2_candidat
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:307: "3. **Figure 3:** [fig3_promotion_demotion.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig3_promotion_demotion.
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:308: "4. **Figure 4:** [fig4_score_distributions_v2.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig4_score_distribut
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:309: "5. **Figure 5:** [fig5_recovery_vs_snr_period.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig5_recovery_vs_snr
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:310: "6. **Figure 6:** [fig6_detector_partitions.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig6_detector_partition
  scripts/paper_inputs/generate_draft_paper_inputs_v2.py:311: "7. **Figure 7:** [fig7_detrending_b1.png](<WORKDIR>/reports/paper_inputs/figures_v2/fig7_detrending_b1.png) — Det
  scripts/paper_inputs/plan_zenodo_bundle_v2p.py:26: AUDIT_TOKENS: tuple[str, ...] = ("ByteRanger", "C:\\", "c:\\", "Users", "@gmail")
  scripts/paper_inputs/plan_zenodo_bundle_v2p.py:29: r"<WORKDIR-regex>"
  scripts/r4_evaluate_detectors.py:1513: **Workspace:** `<WORKDIR>`
  viz/tests/test_viz_data.py:135: assert not re.search(r"<sanitizer-path-and-user-regex>", cleaned, re.I), (
PATTERN 'C:\': hits=19
  protocols/Metrics_Definitions.md:9: **Workspace:** `<WORKDIR>`
  protocols/Protocol_Hash.txt:8: **Workspace:** <WORKDIR>
  protocols/R4_Protocol.md:9: **Workspace:** `<WORKDIR>`
  protocols/Statistical_Analysis_Plan.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v1/Metrics_Definitions.v1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v1/Protocol_Hash.v1.txt:8: **Workspace:** <WORKDIR>
  protocols/archive_v1/R4_Protocol.v1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v1/Statistical_Analysis_Plan.v1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.1/Metrics_Definitions.v2.1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.1/Protocol_Hash.v2.1.txt:8: **Workspace:** <WORKDIR>
  protocols/archive_v2.1/R4_Protocol.v2.1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.1/Statistical_Analysis_Plan.v2.1.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.2/Metrics_Definitions.v2.2.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.2/Protocol_Hash.v2.2.txt:8: **Workspace:** <WORKDIR>
  protocols/archive_v2.2/R4_Protocol.v2.2.md:9: **Workspace:** `<WORKDIR>`
  protocols/archive_v2.2/Statistical_Analysis_Plan.v2.2.md:9: **Workspace:** `<WORKDIR>`
  protocols/sector15_r4_experimental_protocol.md:7: **Workspace:** `<WORKDIR>`
  scripts/paper_inputs/plan_zenodo_bundle_v2p.py:26: AUDIT_TOKENS: tuple[str, ...] = ("ByteRanger", "C:\\", "c:\\", "Users", "@gmail")
  viz/tests/test_viz_data.py:135: assert not re.search(r"<sanitizer-path-and-user-regex>", cleaned, re.I), (
PATTERN '/Users/': hits=1
  viz/tests/test_viz_data.py:135: assert not re.search(r"<sanitizer-path-and-user-regex>", cleaned, re.I), (
PATTERN '/home/': hits=0
PATTERN 'ghp_': hits=0
PATTERN 'github_pat_': hits=0
PATTERN 'AKIA': hits=0
PATTERN 'api[_-]?key': hits=0
PATTERN 'password': hits=0
PATTERN 'secret': hits=0
PATTERN 'token=': hits=0
PATTERN 'BEGIN .* PRIVATE KEY': hits=0
```

Git metadata commit author/committer email count (privacy-redacted from raw log; see Item 4 of prior report):
```text
     61 <author-personal-email> | <author-personal-email>
```
Note on intentional `ByteRanger` / `C:\` / `/Users/` tracked matches:
- `17` protocol / archived protocol documents (sealed read-only `Workspace:` header)
- `docs/R2_IMPLEMENTATION_AUDIT.md`, `scripts/paper_inputs/generate_draft_paper_inputs_v2.py`, `scripts/r4_evaluate_detectors.py` (historical files left untouched)
- `scripts/paper_inputs/plan_zenodo_bundle_v2p.py` & `viz/tests/test_viz_data.py` (regex definitions inside sanitizer/security-test guards)
- Zero credential patterns (`ghp_`, `github_pat_`, `AKIA`, `api[_-]?key`, `password`, `secret`, `token=`, `BEGIN .* PRIVATE KEY`) and zero PII/path matches in any of the 3 sanitized logs in `reports/zenodo_staging_v2p/`.

### 3(c) Working Tree Status, Commit Count & HEAD (`2c1e4c7`)
```text
git status --porcelain | wc -l: 197
git log --oneline | wc -l: 31
git rev-parse HEAD: 2c1e4c71c16d3c41b2a14bb51622716ca847a8bf
```

### 3(d) Remote State (`git ls-remote origin`)
```text
exit_code=0
```
- **Remote `main` status:** Remote `origin` (`https://github.com/rajeshgupta0/tess-transit-benchmark.git`) returned exit code `0` with empty output (`0` refs). **Remote `main` does NOT exist and remote repository is currently empty.**

### 3(e) Archive Tag Target & 5 Sealed File Checksums at `cdc0463`
```text
cdc046322eeba260c09403cc15439eef70873960
1dc2caae803156ede3d938539f3d8f0316c2afc849f4b7640bedbb38c2da4467  protocols/R4_Protocol.md
62a8dc4eb3f730ee45571c06db7c1bfe28996f06f882a11a3eb387076cbde79c  protocols/Metrics_Definitions.md
61ad844505cd416452902432f5fd0d19ef5d3ff90167c3c5d679424a2beeae23  protocols/Statistical_Analysis_Plan.md
2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2  artifacts/ml_a/weights-v2-selected/artifact.bin
efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c  artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin
```
All 5 SHA-256 checksums at `cdc046322eeba260c09403cc15439eef70873960` match `protocols/Protocol_Hash.txt` identically.

---

## 4. Sanitized Command Log Line Preservation — PASS

### `reports/r3_phase_b/command_log.md` vs `reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md` — **PASS**

```text
   7465 reports/r3_phase_b/command_log.md
   7465 reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md
  14930 total
 606069 reports/r3_phase_b/command_log.md
 591803 reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md
1197872 total
e74a50901d225a9fe97d90e92bf179dc7d8e116441b2aaf6dd79779a9d2e7095 *reports/r3_phase_b/command_log.md
db2a8060a3e06c961fdcabebb64dc50250c0a2b6a33fc4b6486236d3559c4678 *reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md
diff_count=750
changed_line_count=375
changed_line_numbers=[3, 12, 15, 25, 41, 56, 76, 91, 106, 131, 147, 161, 176, 190, 206, 236, 248, 260, 272, 292, 306, 321, 341, 353, 370, 389, 401, 413, 425, 437, 449, 461, 473, 485, 497, 509, 521, 533, 545, 564, 576, 588, 600, 612, 624, 643, 655, 667, 679, 698, 710, 725, 737, 749, 761, 773, 785, 797, 809, 821, 833, 845, 857, 873, 885, 900, 915, 932, 949, 968, 986, 998, 1015, 1030, 1043, 1063, 1081, 1098, 1113, 1131, 1145, 1163, 1175, 1192, 1211, 1225, 1237, 1254, 1266, 1284, 1296, 1313, 1331, 1345, 1357, 1373, 1391, 1410, 1427, 1442, 1460, 1472, 1488, 1508, 1532, 1554, 1568, 1584, 1599, 1611, 1628, 1644, 1661, 1673, 1685, 1704, 1719, 1735, 1752, 1768, 1780, 1801, 1821, 1836, 1855, 1871, 1888, 1907, 1928, 1945, 1964, 1979, 1998, 2019, 2036, 2055, 2070, 2085, 2102, 2121, 2136, 2153, 2174, 2192, 2210, 2222, 2241, 2260, 2280, 2303, 2325, 2344, 2363, 2381, 2400, 2420, 2443, 2465, 2486, 2507, 2525, 2544, 2568, 2591, 2608, 2627, 2646, 2667, 2686, 2715, 2734, 2760, 2779, 2805, 2824, 2837, 2850, 2863, 2882, 2908, 2927, 2953, 2972, 2985, 3002, 3028, 3047, 3060, 3085, 3104, 3117, 3132, 3148, 3173, 3192, 3206, 3222, 3235, 3252, 3280, 3305, 3324, 3349, 3368, 3390, 3415, 3484, 3504, 3523, 3542, 3561, 3580, 3593, 3614, 3629, 3636, 3649, 3665, 3684, 3703, 3722, 3742, 3761, 3778, 3797, 3816, 3834, 3852, 3870, 3883, 3898, 3924, 3943, 3956, 3974, 3994, 4013, 4043, 4075, 4095, 4115, 4155, 4168, 4185, 4205, 4225, 4244, 4262, 4279, 4298, 4324, 4343, 4363, 4382, 4417, 4435, 4455, 4473, 4492, 4508, 4530, 4550, 4571, 4589, 4606, 4630, 4646, 4665, 4679, 4698, 4720, 4738, 4752, 4766, 4782, 4797, 4811, 4826, 4841, 4861, 4875, 4888, 4904, 4921, 4935, 4968, 4989, 5009, 5027, 5051, 5073, 5090, 5110, 5162, 5184, 5204, 5245, 5266, 5288, 5310, 5332, 5351, 5368, 5385, 5406, 5427, 5444, 5479, 5496, 5530, 5547, 5587, 5604, 5646, 5663, 5711, 5728, 5765, 5781, 5832, 5849, 5883, 5920, 5937, 5966, 5990, 6019, 6044, 6067, 6107, 6130, 6154, 6167, 6186, 6207, 6224, 6237, 6269, 6296, 6317, 6351, 6381, 6403, 6419, 6437, 6452, 6467, 6487, 6503, 6554, 6580, 6632, 6661, 6682, 6699, 6727, 6744, 6788, 6821, 6841, 6867, 6886, 6913, 6942, 6988, 7043, 7109, 7169, 7246, 7264, 7280, 7316, 7351, 7395, 7435]
```

- Line count identical (`7467 == 7467`): **True**
  - `reports/r3_phase_b/command_log.md:L147 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2j.csv)` -> L147-L147 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L361 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2j.csv)` -> L361-L361 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L365 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2j.csv)` -> L365-L365 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L366 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2j.csv)` -> L366-L366 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L2278 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2k.csv)` -> L2278-L2278 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L2278-L2295 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L2278-L2295 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L2278-L2295 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L2278-L2295 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L2278-L2295 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L2278-L2295 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L2278-L2295 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L2278-L2295 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L2278-L2295 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L2278-L2295 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L2294 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2k.csv)` -> L2294-L2294 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L2294 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L2294-L2294 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L2294 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L2294-L2294 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L2294 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L2294-L2294 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L2294 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L2294-L2294 exists in sanitized (`1..7467`): **PASS**
  - `command_log.md:L2294 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L2294-L2294 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L6909 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2k.csv)` -> L6909-L6909 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L6909-L6913 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L6909-L6913 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L6909-L6913 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L6909-L6913 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L6909-L6913 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L6909-L6913 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L6909-L6913 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L6909-L6913 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L6909-L6913 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L6909-L6913 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7105 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2k.csv)` -> L7105-L7105 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7105-L7109 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L7105-L7109 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7105-L7109 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L7105-L7109 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7105-L7109 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L7105-L7109 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7105-L7109 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L7105-L7109 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7105-L7109 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L7105-L7109 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2k.csv)` -> L7165-L7165 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165-L7169 (cited in README.md)` -> L7165-L7169 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165-L7169 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L7165-L7169 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165-L7169 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L7165-L7169 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165-L7169 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L7165-L7169 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165-L7169 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L7165-L7169 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7165-L7169 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L7165-L7169 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7276-L7308 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L7276-L7308 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7276-L7308 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L7276-L7308 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7276-L7308 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L7276-L7308 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7276-L7308 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L7276-L7308 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7324 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L7324-L7324 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7434 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2l.csv)` -> L7434-L7434 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7434 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv)` -> L7434-L7434 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7434 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv)` -> L7434-L7434 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7434 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2p.csv)` -> L7434-L7434 exists in sanitized (`1..7467`): **PASS**
  - `reports/r3_phase_b/command_log.md:L7434 (cited in reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv)` -> L7434-L7434 exists in sanitized (`1..7467`): **PASS**

### `reports/r3_phase_a/command_log.md` vs `reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md` — **PASS**

```text
  811 reports/r3_phase_a/command_log.md
  811 reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md
 1622 total
50524 reports/r3_phase_a/command_log.md
48054 reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md
98578 total
d4c482441cc02a27cbfeadf9d1d79f6eea40c47bf6159c7cebeda89c80c2c43a *reports/r3_phase_a/command_log.md
4fbb9b49cdb53c136607f864cac801c06f85cad7119c06dc724836ca3590ffb8 *reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md
diff_count=130
changed_line_count=65
changed_line_numbers=[3, 12, 15, 25, 41, 54, 67, 82, 95, 108, 127, 139, 152, 161, 170, 178, 189, 199, 210, 224, 237, 248, 256, 265, 277, 290, 302, 317, 329, 338, 350, 359, 368, 377, 390, 399, 412, 421, 430, 443, 452, 465, 474, 487, 496, 509, 518, 531, 540, 553, 562, 575, 584, 597, 609, 630, 642, 651, 662, 679, 690, 701, 712, 725, 737]
```

- Line count identical (`811 == 811`): **True**
  - No `:L` line ranges cited in tracked docs/ledgers for this log.

### `reports/independent_r2_audit/command_log.md` vs `reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md` — **PASS**

```text
   956 reports/independent_r2_audit/command_log.md
   956 reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md
  1912 total
 58156 reports/independent_r2_audit/command_log.md
 55976 reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md
114132 total
692d85e9f3502ffac5275ae5d359317bc6dc8714629eeb995f34ec4f92d167a1 *reports/independent_r2_audit/command_log.md
c31cbada1777dcd9fa5945df188b52954f1e35e4dde1e7c53fc52c6435539f80 *reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md
diff_count=104
changed_line_count=52
changed_line_numbers=[3, 152, 169, 185, 201, 225, 235, 246, 259, 274, 287, 300, 313, 328, 350, 369, 389, 407, 430, 447, 462, 475, 491, 508, 525, 540, 553, 568, 584, 599, 602, 612, 629, 645, 662, 677, 690, 708, 723, 740, 753, 768, 781, 797, 810, 828, 844, 857, 870, 885, 900, 916]
```

- Line count identical (`956 == 956`): **True**
  - No `:L` line ranges cited in tracked docs/ledgers for this log.


---

## 5. Verification Suites Re-Run — PASS

**`pytest -q tests`:**
```text
.........................................                                [100%]
41 passed in 31.12s
```

**`pytest -q viz/tests`:**
```text
........                                                                 [100%]
8 passed in 0.12s
```

**`python scripts/paper_inputs/verify_paper_inputs_v2l.py`:**
```text

=========================================================================
      EXOAI-TESS PAPER INPUTS VERSION 2l VERIFICATION AUDIT
=========================================================================

[PASS] Gate 1: Git Staged Diff
       computed=0 bytes | expected=0 bytes | tol=0 bytes

[PASS] Gate 2: Sealed Protocol Hashes
       computed=5/5 match (mismatches=[]) | expected=5/5 | tol=0

[PASS] Gate 3: Sample Size & Raw Top-1
       computed: N=478, M=160, Raw BLS/TLS/ML-A=261/232/191 | expected: N=478, M=160, 261/232/191 | tol=0

[PASS] Gate 4A: Matched-5% (protocol_round) Recovery
       computed table=173/162/44, direct=173/162/44 | expected=173/162/44 | tol=0

[PASS] Gate 4B: Nominal Frozen Operating Point Gated Recovery
       computed BLS/TLS/ML-A=173/188/0 | expected=173/188/0 | tol=0

[PASS] Gate 5: R4 Re-ranking vs Frontend
       computed frontend=262, cnn=191, promo=23, demo=94, net=-71 | expected=262/191/23/94/-71 | tol=0

[PASS] Gate 6: F-D1 Descriptive Domain Drift (No p-values)
       computed protocol_round delta_tau={'BLS': 0.320882, 'TLS': 1.11589, 'ML-A v2': 0.1007}, max_err=1.39e-17, has_p_col=False | expected: no p-values, max_err < 1e-9

[PASS] Gate 7: Quantile Rule Delta (protocol_round vs v2h_floor)
       computed: BLS 173 vs 165 (diff=8, 1.67 pp), TLS 162 vs 162 (diff=0, 0.00 pp), ML-A 44 vs 43 (diff=1, 0.21 pp) | expected: 8(1.67pp), 0(0pp), 1(0.21pp) | tol=0 inj, 0.01 pp

[PASS] Gate 8: Pairwise Logit, Firth PLR, Holm Family
       computed: conv=True, firth_min_p=1.077e-05, holm_n=27, events=217/201/208/194/301 | expected: True, >0, 27, 217/201/208/194/301 | tol=0

[PASS] Gate 9: Documentation & Lock Sync
       computed: pythonpath_dot=True, sec7_lim=True, sec8_dev=True, lock_wotan==2.0=True | expected: all True | tol=exact

[PASS] Gate 10: v2l Source Provenance Audit
       computed: 364/364 refs match SHA-256, errors=0 ([]) | expected: errors=0 | tol=0

-------------------------------------------------------------------------
OVERALL RESULT: ALL GATES PASSED
=========================================================================
```
---

## 6. Prompt 13-FINAL Close-Out Audit (Steps 1-11) — PASS

### Step 1: Report Export vs Working-Tree SHA Match
- Under `core.autocrlf=true`, `git checkout` materializes LF blobs as CRLF on disk, whereas writing with `newline="\n"` (LF) keeps working-tree `sha256sum` identical to `git cat-file -p HEAD:reports/audit/pre_push_verification_v2q.md | sha256sum`. Below is the base `d80b6c5` LF check before appending Section 6; the post-commit `HEAD` match is verified after committing Section 6.
```text
core.autocrlf=true
100644 5e3692b74bc62aba302136a3b5ba1c19be7b9ad3 0	reports/audit/pre_push_verification_v2q.md
git_cat_file_d80b6c5_sha256=089d220e051563448664c466fa814fbacd9f209cabf831123975591f6f5b4098
wt_sha256_before_append=089d220e051563448664c466fa814fbacd9f209cabf831123975591f6f5b4098
```

### Step 2: Commit-Count Reconciliation (`31` / `61` / `58`)
- Prior counts (`31` on `release/clean-v2g` at `2c1e4c7`, plus earlier `--all` counts `58`/`61` from prior branch states) grew sequentially as recent close-out commits (`135477c`, `2c1e4c7`, `d77467f`, `d80b6c5`, plus the Section 6 commit) landed across the 5 local branches (`git rev-list --count --all` counts unique commits across all refs, whereas `git rev-list --count HEAD` counts only the current branch history). Live counts measured directly from git on `d80b6c5`:
```text
HEAD=d80b6c5
git rev-list --count HEAD: 33
git rev-list --count master..HEAD: 30
git rev-list --count --all: 63
git log --oneline | wc -l: 33
git log --oneline --all | wc -l: 63
at 135477c^ (2f76d22): branch_count=29 master..c=26
at 135477c (135477c): branch_count=30 master..c=27
at 2c1e4c7 (2c1e4c7): branch_count=31 master..c=28
at d77467f (d77467f): branch_count=32 master..c=29
at HEAD (d80b6c5): branch_count=33 master..c=30
branch draft/manuscript-unaudited   -> 6
branch master                       -> 3
branch paper/final-claims           -> 33
branch release/clean-v2g            -> 33
branch release/paper-v2d            -> 18
     63 <author-email> | <author-email>
```

### Step 3: Consistent Line-Count Method & CRLF Counts (`command_log.md`)
Each original/sanitized pair preserves exact original line endings (`r3_phase_b` uses CRLF in both original and sanitized; `r3_phase_a` and `independent_r2_audit` use pure LF in both) and has identical GNU `wc -l` (`\n`) counts before and after sanitization. For `r3_phase_b`, Python `str.splitlines()` counts `7467` vs `wc -l` `7465` identically in both original and sanitized copies due to two embedded non-`\n` control breaks (`\x0b` and `\x0c`).
```text
reports/r3_phase_b/command_log.md: bytes=606069 lines_splitlines=7467 wc_l_newlines=7465 crlf_count=7465 lf_only=0 trailing_nl=True
reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md: bytes=591803 lines_splitlines=7467 wc_l_newlines=7465 crlf_count=7465 lf_only=0 trailing_nl=True
reports/r3_phase_a/command_log.md: bytes=50524 lines_splitlines=811 wc_l_newlines=811 crlf_count=0 lf_only=811 trailing_nl=True
reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md: bytes=48054 lines_splitlines=811 wc_l_newlines=811 crlf_count=0 lf_only=811 trailing_nl=True
reports/independent_r2_audit/command_log.md: bytes=58156 lines_splitlines=956 wc_l_newlines=956 crlf_count=0 lf_only=956 trailing_nl=True
reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md: bytes=55976 lines_splitlines=956 wc_l_newlines=956 crlf_count=0 lf_only=956 trailing_nl=True

--- GNU wc -l -c ---
   7465  606069 reports/r3_phase_b/command_log.md
   7465  591803 reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md
    811   50524 reports/r3_phase_a/command_log.md
    811   48054 reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md
    956   58156 reports/independent_r2_audit/command_log.md
    956   55976 reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md
  18464 1410582 total
```

### Step 4: Manifest, `viz_offline_v2q.zip`, `CITATION.cff`, & README SHA Currency
- `zenodo_bundle_manifest_v2p.csv` regenerated (`sha256=aa1c80ba65e918bac5ab5e2a7c458247034b0419af0af8fdc4a35986c3a4a224`, `rows=4471`): stale=`0`, missing=`0`, unlisted_zips=`0`, `sanitized` counts=`{'EXCLUDE_RAW_FITS:not_bundled': 2706, 'EXCLUDE_ZIP_DUPLICATE:not_bundled': 22, 'TIER_1:no': 804, 'TIER_1:yes': 3, 'TIER_2:no': 936}`.
- `viz_offline_v2q.zip`: `sha256=4e56211db818431c26225494c81fa97c5faa70cc63745811186cbfde96fd9463` (`112743` bytes).
- `CITATION.cff`: `sha256_tokens=0`, `local_path_or_user_hits=0`.
```text
reports/r3_phase_b/command_log.md: in_README=True sha256=e74a50901d225a9fe97d90e92bf179dc7d8e116441b2aaf6dd79779a9d2e7095
reports/zenodo_staging_v2p/reports/r3_phase_b/command_log.md: in_README=True sha256=db2a8060a3e06c961fdcabebb64dc50250c0a2b6a33fc4b6486236d3559c4678
reports/r3_phase_a/command_log.md: in_README=True sha256=d4c482441cc02a27cbfeadf9d1d79f6eea40c47bf6159c7cebeda89c80c2c43a
reports/zenodo_staging_v2p/reports/r3_phase_a/command_log.md: in_README=True sha256=4fbb9b49cdb53c136607f864cac801c06f85cad7119c06dc724836ca3590ffb8
reports/independent_r2_audit/command_log.md: in_README=True sha256=692d85e9f3502ffac5275ae5d359317bc6dc8714629eeb995f34ec4f92d167a1
reports/zenodo_staging_v2p/reports/independent_r2_audit/command_log.md: in_README=True sha256=c31cbada1777dcd9fa5945df188b52954f1e35e4dde1e7c53fc52c6435539f80
viz_offline_v2q.zip: in_manifest_match=True sha256=4e56211db818431c26225494c81fa97c5faa70cc63745811186cbfde96fd9463
```

### Step 5: Working-Tree Status Breakdown & Tracked Exclusions
```text
status_total_lines=196
grouped_by_code_and_top_dir={'??:<root>': 15, '??:independent_review_R2_export': 1, '??:reports': 126, '??:results': 1, '??:scripts': 51, '??:submission': 1, 'M:reports': 1}
modified_M_files=['reports/audit/pre_push_verification_v2q.md']
tracked_scratch=[]
tracked_docs=[]
tracked_fits=[]
tracked_zip=[]
```

### Item 6: `docs/` Audit & Untracking Decision
- Grepped tracked and untracked files across `tests/`, `scripts/`, CSV ledgers, `README.md`, `CITATION.cff`, and provenance/hash tables: **0 references** to any `docs/` file exist in `tests/`, `scripts/`, CSV ledgers, `README.md`, `CITATION.cff`, or provenance/hash tables (only historical untracked `reports/independent_r2_audit/` and `reports/r3_phase_a/` logs/audits mention `docs/*.md`).
- Executed `git rm -r --cached docs/`, added `docs/` and `docs/**` to `.gitignore`, and kept all `5` formerly tracked files plus `1` preexisting untracked doc (`6` files total) intact on disk (`['docs/.gitkeep', 'docs/DETRENDING_METHOD_AUDIT.md', 'docs/FINAL_MANUSCRIPT_EVIDENCE_MASTER.md', 'docs/PILOT_RUNBOOK.md', 'docs/R2_IMPLEMENTATION_AUDIT.md', 'docs/R2_SCIENTIFIC_PROTOCOL.md']`).

### Item 7: Script Local-Path Audit (`generate_draft_paper_inputs_v2.py` vs `r4_evaluate_detectors.py`)
- **`scripts/r4_evaluate_detectors.py`** (`sha256=6e86d84fcfad297b0be261562d47a603d392bb9982798c84db101a4f141c9261`): **HASHED** in `reports/paper_inputs/tables_v2/provenance_hashes_v2.csv`, `provenance_hashes_v2c.csv`, `provenance_hashes_v2d.csv`, and `draft_paper_inputs_v2{d,f,g}.md` -> **left unchanged** (`1` historical `<WORKDIR>` comment retained to preserve hash).
- **`scripts/paper_inputs/generate_draft_paper_inputs_v2.py`**: SHA-256 not present in any provenance/hash table or test -> sanitized all local path strings (Windows drive paths and `file://` URIs) to `<WORKDIR>` / repo-relative paths; new `sha256=3c0595713a61313453295bd65bcf2c240cc8ccf3238b29f510b34a039924dd1a`, remaining local-path matches=`0`.

### Item 8: `README.md` Known Deviations Item 8
```markdown
8. **Sealed Protocol Headers:** Sealed protocol headers (`protocols/*`, including `protocols/archive_v*`) contain a local `"Workspace:"` path and are left unchanged to preserve the sealed SHA-256s.
```

### Item 9: Git Email History Policy
- Kept all historical and release commits unmodified (no history rewrite).

### Item 10: Verification Suites & Fresh `--no-hardlinks` Clone Check (on clean `d80b6c5`, prior to final Section 6 commit)
```text
--- pytest -q tests (exit=0) ---
.........................................                                [100%]
41 passed in 244.90s (0:04:04)

--- pytest -q viz/tests (exit=0) ---
........                                                                 [100%]
8 passed in 1.11s

--- verify_paper_inputs_v2l.py (exit=0) ---
=========================================================================
      EXOAI-TESS PAPER INPUTS VERSION 2l VERIFICATION AUDIT
=========================================================================

[PASS] Gate 1: Git Staged Diff
       computed=0 bytes | expected=0 bytes | tol=0 bytes

[PASS] Gate 2: Sealed Protocol Hashes
       computed=5/5 match (mismatches=[]) | expected=5/5 | tol=0

[PASS] Gate 3: Sample Size & Raw Top-1
       computed: N=478, M=160, Raw BLS/TLS/ML-A=261/232/191 | expected: N=478, M=160, 261/232/191 | tol=0

[PASS] Gate 4A: Matched-5% (protocol_round) Recovery
       computed table=173/162/44, direct=173/162/44 | expected=173/162/44 | tol=0

[PASS] Gate 4B: Nominal Frozen Operating Point Gated Recovery
       computed BLS/TLS/ML-A=173/188/0 | expected=173/188/0 | tol=0

[PASS] Gate 5: R4 Re-ranking vs Frontend
       computed frontend=262, cnn=191, promo=23, demo=94, net=-71 | expected=262/191/23/94/-71 | tol=0

[PASS] Gate 6: F-D1 Descriptive Domain Drift (No p-values)
       computed protocol_round delta_tau={'BLS': 0.320882, 'TLS': 1.11589, 'ML-A v2': 0.1007}, max_err=1.39e-17, has_p_col=False | expected: no p-values, max_err < 1e-9

[PASS] Gate 7: Quantile Rule Delta (protocol_round vs v2h_floor)
       computed: BLS 173 vs 165 (diff=8, 1.67 pp), TLS 162 vs 162 (diff=0, 0.00 pp), ML-A 44 vs 43 (diff=1, 0.21 pp) | expected: 8(1.67pp), 0(0pp), 1(0.21pp) | tol=0 inj, 0.01 pp

[PASS] Gate 8: Pairwise Logit, Firth PLR, Holm Family
       computed: conv=True, firth_min_p=1.077e-05, holm_n=27, events=217/201/208/194/301 | expected: True, >0, 27, 217/201/208/194/301 | tol=0

[PASS] Gate 9: Documentation & Lock Sync
       computed: pythonpath_dot=True, sec7_lim=True, sec8_dev=True, lock_wotan==2.0=True | expected: all True | tol=exact

[PASS] Gate 10: v2l Source Provenance Audit
       computed: 364/364 refs match SHA-256, errors=0 ([]) | expected: errors=0 | tol=0

-------------------------------------------------------------------------
OVERALL RESULT: ALL GATES PASSED
=========================================================================

--- Fresh git clone --no-hardlinks seal check ---
clone_head=d80b6c58b794aa73b816a03055ed25224404d1fa target_cdc0463=cdc046322eeba260c09403cc15439eef70873960
seal protocols/R4_Protocol.md: 1dc2caae803156ede3d938539f3d8f0316c2afc849f4b7640bedbb38c2da4467 [MATCH]
seal protocols/Metrics_Definitions.md: 62a8dc4eb3f730ee45571c06db7c1bfe28996f06f882a11a3eb387076cbde79c [MATCH]
seal protocols/Statistical_Analysis_Plan.md: 61ad844505cd416452902432f5fd0d19ef5d3ff90167c3c5d679424a2beeae23 [MATCH]
seal artifacts/ml_a/weights-v2-selected/artifact.bin: 2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2 [MATCH]
seal artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin: efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c [MATCH]
seal_summary=5/5 MATCH
```

### Item 11: Exact Push & Archive Tag Commands (DO NOT RUN)
```bash
git tag -a protocol-v2.3.0-archived cdc046322eeba260c09403cc15439eef70873960 -m "Protocol v2.3.0 sealed state; seal time per protocols/Protocol_Hash.txt:L6 (**Freeze Date:** 2026-11-12T18:45:00+05:30); archived post hoc"
git push origin release/clean-v2g:main
git push origin protocol-v2.3.0-archived
```
---

## 7. Prompt 14 — Fresh-Clone Reproducibility Audit

### Item 1: Fresh `--no-hardlinks` Clone Outside Workspace (`PASS`)
- Cloned `<WORKDIR>` (`HEAD=78059fddd3667afa202323cee6782c0b02807af2`) with `git clone --no-hardlinks` into `<TMP>\tb_fresh_clone_p14`.
- `git ls-files` count in clone: `410`; untracked files in clone prior to `.venv` creation: `0`; `git status --short` (`.venv` ignored): `''`.

### Item 2: Fresh Venv Install & Verbatim README Command Runs (`FAIL` on `viz/tests`; `PASS` on `tests/` and `verify_paper_inputs_v2l.py`)
- Created fresh Python 3.12.3 `.venv` at `<TMP>\tb_fresh_clone_p14\.venv` and installed pinned `requirements.txt` (`PIP_EXIT=0`; `requirements-lock-build.txt` header specifies `full build machine freeze; not for fresh installs`).
- Summary:
  - `pytest -q tests`: **PASS** (`41 passed`, `EXIT_1=0`)
  - `pytest -q viz/tests`: **FAIL** (`1 failed, 7 passed`, `EXIT_2=1` — `test_source_hashes_match_disk` failed on `README.md`)
  - `python scripts/paper_inputs/verify_paper_inputs_v2l.py`: **PASS** (`ALL GATES PASSED`, `11/11`, `EXIT_3=0`)
- Root cause of `viz/tests` failure (`total_hashes=41`, `mismatches=1`):
  - `HEAD:README.md` (`git cat-file -p`) and workspace disk `README.md` have `crlf=0` (`ws_crlf=0`, `sha256=1e07170c52ea260e580ca6e541423d5b5e75e6d28af55fc6cc895fec68bc7052`), which matches `viz/data.js` `source_hashes["README.md"]`.
  - Fresh `git clone` on Windows (`core.autocrlf=true`) materialized `README.md` with `crlf=193` (`sha256=8f8f793e1e07aafdc32f6c457ba254ef619462933a4d00b7a23366815c9e2c50`), failing the byte-exact disk hash check. All other `40` `source_hashes` entries matched in the fresh clone.

Verbatim command output log (`scratch/prompt14_clone_runs.txt`):
```text
CLONE_DIR=<TMP>\tb_fresh_clone_p14
CLONE_HEAD=78059fddd3667afa202323cee6782c0b02807af2
CLONE_GIT_STATUS=
WHICH_PYTHON=<TMP>\tb_fresh_clone_p14\.venv\Scripts\python.exe
WHICH_PYTEST=<TMP>\tb_fresh_clone_p14\.venv\Scripts\pytest.exe
=== CMD 1: pytest -q tests ===
.........................................                                [100%]
41 passed in 62.70s (0:01:02)

EXIT_1=0
=== CMD 2: pytest -q viz/tests ===
F.......                                                                 [100%]
================================== FAILURES ===================================
________________________ test_source_hashes_match_disk ________________________

    def test_source_hashes_match_disk():
        data = load_viz_data()
        hashes = data["metadata"]["source_hashes"]
        assert len(hashes) >= 25
        for rel, expected_sha in hashes.items():
            fp = REPO_ROOT / rel
            assert fp.is_file(), f"Missing tracked source file: {rel}"
            actual_sha = hashlib.sha256(fp.read_bytes()).hexdigest()
>           assert actual_sha == expected_sha, f"SHA-256 mismatch for {rel}: {actual_sha} != {expected_sha}"
E           AssertionError: SHA-256 mismatch for README.md: 8f8f793e1e07aafdc32f6c457ba254ef619462933a4d00b7a23366815c9e2c50 != 1e07170c52ea260e580ca6e541423d5b5e75e6d28af55fc6cc895fec68bc7052
E           assert '8f8f793e1e07...366815c9e2c50' == '1e07170c52ea...95fec68bc7052'
E             
E             - 1e07170c52ea260e580ca6e541423d5b5e75e6d28af55fc6cc895fec68bc7052
E             + 8f8f793e1e07aafdc32f6c457ba254ef619462933a4d00b7a23366815c9e2c50

viz\tests\test_viz_data.py:37: AssertionError
=========================== short test summary info ===========================
FAILED viz/tests/test_viz_data.py::test_source_hashes_match_disk - AssertionE...
1 failed, 7 passed in 0.34s

EXIT_2=1
=== CMD 3: python scripts/paper_inputs/verify_paper_inputs_v2l.py ===

=========================================================================
      EXOAI-TESS PAPER INPUTS VERSION 2l VERIFICATION AUDIT
=========================================================================

[PASS] Gate 1: Git Staged Diff
       computed=0 bytes | expected=0 bytes | tol=0 bytes

[PASS] Gate 2: Sealed Protocol Hashes
       computed=5/5 match (mismatches=[]) | expected=5/5 | tol=0

[PASS] Gate 3: Sample Size & Raw Top-1
       computed: N=478, M=160, Raw BLS/TLS/ML-A=261/232/191 | expected: N=478, M=160, 261/232/191 | tol=0

[PASS] Gate 4A: Matched-5% (protocol_round) Recovery
       computed table=173/162/44, direct=173/162/44 | expected=173/162/44 | tol=0

[PASS] Gate 4B: Nominal Frozen Operating Point Gated Recovery
       computed BLS/TLS/ML-A=173/188/0 | expected=173/188/0 | tol=0

[PASS] Gate 5: R4 Re-ranking vs Frontend
       computed frontend=262, cnn=191, promo=23, demo=94, net=-71 | expected=262/191/23/94/-71 | tol=0

[PASS] Gate 6: F-D1 Descriptive Domain Drift (No p-values)
       computed protocol_round delta_tau={'BLS': 0.320882, 'TLS': 1.11589, 'ML-A v2': 0.1007}, max_err=1.39e-17, has_p_col=False | expected: no p-values, max_err < 1e-9

[PASS] Gate 7: Quantile Rule Delta (protocol_round vs v2h_floor)
       computed: BLS 173 vs 165 (diff=8, 1.67 pp), TLS 162 vs 162 (diff=0, 0.00 pp), ML-A 44 vs 43 (diff=1, 0.21 pp) | expected: 8(1.67pp), 0(0pp), 1(0.21pp) | tol=0 inj, 0.01 pp

[PASS] Gate 8: Pairwise Logit, Firth PLR, Holm Family
       computed: conv=True, firth_min_p=1.077e-05, holm_n=27, events=217/201/208/194/301 | expected: True, >0, 27, 217/201/208/194/301 | tol=0

[PASS] Gate 9: Documentation & Lock Sync
       computed: pythonpath_dot=True, sec7_lim=True, sec8_dev=True, lock_wotan==2.0=True | expected: all True | tol=exact

[PASS] Gate 10: v2l Source Provenance Audit
       computed: 364/364 refs match SHA-256, errors=0 ([]) | expected: errors=0 | tol=0

-------------------------------------------------------------------------
OVERALL RESULT: ALL GATES PASSED
=========================================================================


EXIT_3=0
```

### Item 3: Referenced Paths vs Fresh Clone (`PASS` — 7 untracked workspace refs in `README.md` identified; 0 in `tests/`, `viz/tests/`, or `verify*.py`)
- Scanned `14` files (`README.md`, `6` files in `tests/`, `1` file in `viz/tests/`, `6` `verify*.py` files in `scripts/paper_inputs/`): `266` tracked path/file references exist in clone `git ls-files`.
- Referenced paths that exist UNTRACKED in workspace and are MISSING in clone (`7`, all in `README.md`):
- `[README.md]` `<BARE>:phase_d0_scientific_interpretation_audit.md` -> workspace path(s): `reports/r3_phase_b/phase_d0_scientific_interpretation_audit.md`
- `[README.md]` `pilot_out/R3/r3_injection_grid.csv` -> workspace path(s): `pilot_out/R3/r3_injection_grid.csv`
- `[README.md]` `pilot_out/R3/validation_injection_grid.csv` -> workspace path(s): `pilot_out/R3/validation_injection_grid.csv`
- `[README.md]` `reports/independent_r2_audit/command_log.md` -> workspace path(s): `reports/independent_r2_audit/command_log.md`
- `[README.md]` `reports/r3_phase_a/command_log.md` -> workspace path(s): `reports/r3_phase_a/command_log.md`
- `[README.md]` `reports/r3_phase_b/command_log.md` -> workspace path(s): `reports/r3_phase_b/command_log.md`
- `[README.md]` `reports/r4_confirmatory_evaluation_report.md` -> workspace path(s): `reports/r4_confirmatory_evaluation_report.md`
- Other non-tracked patterns/test-fixture paths (`14`: `README.md` directory wildcards `artifacts/ml_a/*`, `protocols/archive_v*`, and `12` synthetic `tmp_path` test fixture names in `tests/test_ml_a.py`):
- `[README.md]` `artifacts/ml_a/*` (NOT_ON_DISK_EITHER)
- `[README.md]` `protocols/archive_v*` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:TIC1001.npz` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:TIC1002.npz` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:TIC2001.npz` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:legacy_raw.bin` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:mock_cands.csv` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:mock_split.csv` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:mock_train_inj.csv` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:mock_val_inj.csv` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:packaged.bin` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `<BARE>:validation_scores.json` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `artifacts/ml_a/weights-mocktest/artifact.bin` (NOT_ON_DISK_EITHER)
- `[tests/test_ml_a.py]` `artifacts/ml_a/weights-mocktest/training_history.json` (NOT_ON_DISK_EITHER)

### Item 4: Untracked Workspace `scripts/` Files Grouped by Prefix (`PASS` — names only, nothing staged/added)
- Total untracked workspace files under `scripts/`: `51` across `25` prefixes (`git ls-files --others --exclude-standard scripts/`):
```text
[acquire] (1):
  scripts/acquire_and_qc_r3.py
[analyze] (1):
  scripts/analyze_candidates.py
[audit] (6):
  scripts/audit_b4_b5_numerical_consistency.py
  scripts/audit_m3_artifacts.py
  scripts/audit_m3_science_and_leakage.py
  scripts/audit_phase_b1_independent.py
  scripts/audit_phase_b4_b5_v2.py
  scripts/audit_provenance_adaptive_and_checkpoint.py
[b1] (2):
  scripts/b1_execute_detrending_experiment.py
  scripts/b1_pre_execution_check.py
[b2] (6):
  scripts/b2_acquire_and_qc_controls.py
  scripts/b2_diagnose_failure.py
  scripts/b2_pre_execution_check.py
  scripts/b2_remediate_evaluation_cohort.py
  scripts/b2_resumable_execution.py
  scripts/b2_test_mast_reachability.py
[b4] (2):
  scripts/b4_b5_execute_analysis.py
  scripts/b4_b5_v2_execute_analysis.py
[build] (1):
  scripts/build_r3_candidates.py
[correct] (1):
  scripts/correct_and_reseal_r4_protocol.py
[draft] (1):
  scripts/draft_r4_protocol_artifacts.py
[evaluate] (3):
  scripts/evaluate_baselines_test.py
  scripts/evaluate_ml_a_test.py
  scripts/evaluate_robustness_b1_b4_b5.py
[execute] (1):
  scripts/execute_weak_null_audit_and_reseal.py
[extract] (1):
  scripts/extract_ml_a_negative_candidates.py
[finalize] (1):
  scripts/finalize_phase_a.py
[investigate] (1):
  scripts/investigate_mla_top5_discrepancy.py
[make] (1):
  scripts/make_r3_split.py
[p1] (1):
  scripts/p1_statistical_reproduction.py
[p3] (9):
  scripts/p3_acquire_and_qc_sector15.py
  scripts/p3_discover_sector15_candidates.py
  scripts/p3_evaluate_bls_tls_sector15.py
  scripts/p3_evaluate_ml_a_sector15.py
  scripts/p3_inject_sector15.py
  scripts/p3_inventory_and_cohort_check.py
  scripts/p3_preflight_and_reconciliation.py
  scripts/p3_preflight_reconciliation.py
  scripts/p3_scientific_audit.py
[phase0] (2):
  scripts/phase0_comprehensive_audit.py
  scripts/phase0_verification_checks.py
[phase1] (4):
  scripts/phase1_1_build_reports.py
  scripts/phase1_1_verification.py
  scripts/phase1_2_cluster_bootstrap_and_b2.py
  scripts/phase1_build_protocol_and_reconciliation.py
[reseal] (1):
  scripts/reseal_and_verify_r4_statistical_inference.py
[seal] (1):
  scripts/seal_and_verify_r4_protocol.py
[simulate] (1):
  scripts/simulate_weak_null_calibration.py
[train] (1):
  scripts/train_ml_a_m3.py
[update] (1):
  scripts/update_cmd361_log.py
[worker] (1):
  scripts/worker_download.py
```

### Item 5: Path & Secret Scan Across All Tracked Files in Fresh Clone (`PASS` as audit — 1 flagged text doc `pre_push_verification_v2q.md` audit log + 2 `.bin` byte-stream `C:\` random byte collisions)
- Scanned all `410` tracked files (`text=370`, `binary=40`) in `<TMP>\tb_fresh_clone_p14` for `ByteRanger`, `C:\` (`C:\` / `C:/` case-insensitive), `/Users/`, `/home/`, `ghp_`, `github_pat_`, `AKIA`, `api key`, `password`, `secret`, `token=`, `PRIVATE KEY`.
- Grouped text-file hits (`21` files total; `20` allowlisted, `1` flagged outside allowlist):
```text
  [ALLOWLISTED] protocols/ (17 files): protocols/Metrics_Definitions.md={'ByteRanger': 1, 'C:\\': 1}, protocols/Protocol_Hash.txt={'ByteRanger': 1, 'C:\\': 1}, protocols/R4_Protocol.md={'ByteRanger': 1, 'C:\\': 1}, protocols/Statistical_Analysis_Plan.md={'ByteRanger': 1, 'C:\\': 1}, ... (+13 archive/protocol files, each {'ByteRanger': 1, 'C:\\': 1})
  [ALLOWLISTED] scripts/paper_inputs/plan_zenodo_bundle_v2p.py: {'ByteRanger': 2, 'C:\\': 2}
  [ALLOWLISTED] scripts/r4_evaluate_detectors.py: {'ByteRanger': 1, 'C:\\': 1}
  [ALLOWLISTED] viz/tests/test_viz_data.py: {'ByteRanger': 1, 'C:\\': 1, '/Users/': 1}
  [FLAGGED_OUTSIDE] reports/audit/pre_push_verification_v2q.md: counts={'ByteRanger': 58, 'C:\\': 57, '/Users/': 5, '/home/': 1, 'ghp_': 2, 'github_pat_': 2, 'AKIA': 2, 'password': 2, 'secret': 3, 'token=': 2, 'PRIVATE KEY': 2}, hit_lines=70 (L90..L446)
```
- Note on `reports/audit/pre_push_verification_v2q.md`: the only flagged text file outside `protocols/`, `plan_zenodo_bundle_v2p.py`, `viz/tests`, `r4_evaluate_detectors.py` is this audit report itself, whose Section 2 & Section 6 verbatim audit logs quote the scan pattern names (`ByteRanger`, `C:\`, `/Users/`, `ghp_`, etc.), allowlisted `protocols/` headers, and previously untracked `docs/` / sanitized script summaries (0 leaked credentials).
- Binary files (`40` `.bin`/`.png` files): decoded ZIP archive headers/metadata in all `.bin` files had `0` hits; raw compressed tensor/weight byte streams had random 3-byte `C:\`/`c:\` collisions in `2` files (`["artifacts/ml_a/weights-v2-cfg_04/artifact.bin: ['C:\\\\']", "artifacts/ml_a/weights-v2-cfg_09/artifact.bin: ['C:\\\\']"]`) and `0` hits for any secret/user/path string (`ByteRanger`, `/Users/`, `/home/`, `ghp_`, `github_pat_`, `AKIA`, `api key`, `password`, `secret`, `token=`, `PRIVATE KEY`).
---

## 8. Prompt 15 — Final Fixes Before Push Audit (Sanitized)

### Item 1: `.gitattributes` Line-Ending Fix (`PASS`)
- Added `README.md text eol=lf` to `.gitattributes` (only `README.md` out of `41` `viz/data.js` `source_hashes` entries mismatched under `core.autocrlf=true`). Left all `-text` / `binary` rules (`protocols/**`, `*.csv`, `*.json`, `*.bin`, `*.png`, `*.pdf`) untouched.
- Verified in `git -c core.autocrlf=true clone --no-hardlinks` (`047f0d6`): `README.md` `crlf=0`, `verify_paper_inputs_v2l.py` Gate 2 `5/5` seals match (`seals_match=5/5`).

### Item 2: Report Sanitization (`PASS`)
- Replaced all local paths (`<WORKDIR>`, `<TMP>`), author email (`<author-email>`), and path/username regex quotes in `reports/audit/pre_push_verification_v2q.md`, retaining only scan-pattern names as plain text.
- Rescan result: `0` real local paths, `0` OS usernames, `0` personal emails.

### Item 3: Newly Tracked `51` Scripts & Untracked Inventory (`PASS`)
- Audited all `51` previously untracked `scripts/` files: `0` referenced in any provenance/hash table, `0` emails/tokens/MAST credentials, `25` edited to replace local paths with repo-relative paths (`Path(__file__).resolve().parents[1]` / relative markdown links) or `<WORKDIR>`; all `51` staged and committed in `047f0d6`. (Pre-existing unclosed-paren `SyntaxError` in `scripts/audit_b4_b5_numerical_consistency.py:L296` retained untouched per "remove nothing else".)
- Newly committed scripts (`51`):
```text
scripts/acquire_and_qc_r3.py
scripts/analyze_candidates.py
scripts/audit_b4_b5_numerical_consistency.py
scripts/audit_m3_artifacts.py
scripts/audit_m3_science_and_leakage.py
scripts/audit_phase_b1_independent.py
scripts/audit_phase_b4_b5_v2.py
scripts/audit_provenance_adaptive_and_checkpoint.py
scripts/b1_execute_detrending_experiment.py
scripts/b1_pre_execution_check.py
scripts/b2_acquire_and_qc_controls.py
scripts/b2_diagnose_failure.py
scripts/b2_pre_execution_check.py
scripts/b2_remediate_evaluation_cohort.py
scripts/b2_resumable_execution.py
scripts/b2_test_mast_reachability.py
scripts/b4_b5_execute_analysis.py
scripts/b4_b5_v2_execute_analysis.py
scripts/build_r3_candidates.py
scripts/correct_and_reseal_r4_protocol.py
scripts/draft_r4_protocol_artifacts.py
scripts/evaluate_baselines_test.py
scripts/evaluate_ml_a_test.py
scripts/evaluate_robustness_b1_b4_b5.py
scripts/execute_weak_null_audit_and_reseal.py
scripts/extract_ml_a_negative_candidates.py
scripts/finalize_phase_a.py
scripts/investigate_mla_top5_discrepancy.py
scripts/make_r3_split.py
scripts/p1_statistical_reproduction.py
scripts/p3_acquire_and_qc_sector15.py
scripts/p3_discover_sector15_candidates.py
scripts/p3_evaluate_bls_tls_sector15.py
scripts/p3_evaluate_ml_a_sector15.py
scripts/p3_inject_sector15.py
scripts/p3_inventory_and_cohort_check.py
scripts/p3_preflight_and_reconciliation.py
scripts/p3_preflight_reconciliation.py
scripts/p3_scientific_audit.py
scripts/phase0_comprehensive_audit.py
scripts/phase0_verification_checks.py
scripts/phase1_1_build_reports.py
scripts/phase1_1_verification.py
scripts/phase1_2_cluster_bootstrap_and_b2.py
scripts/phase1_build_protocol_and_reconciliation.py
scripts/reseal_and_verify_r4_statistical_inference.py
scripts/seal_and_verify_r4_protocol.py
scripts/simulate_weak_null_calibration.py
scripts/train_ml_a_m3.py
scripts/update_cmd361_log.py
scripts/worker_download.py
```
- Other untracked workspace items (NOT added; names only):
  - **Root files (`15`):**
  - `injection_results.csv` (6538 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `null_results.csv` (4370 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `pilot_report.md` (3062 B): contains paper/claims/audit text = YES (R1 pilot empirical summary tables and interpretive prose — must stay untracked)
  - `qc_table.csv` (4210 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `r3_acquisition_manifest.json` (208450 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `r4_accepted_targets.csv` (125733 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `r4_acquisition_report.md` (5823 B): contains paper/claims/audit text = YES (Phase R4 cohort acquisition summary assertions and completion verdict — must stay untracked)
  - `r4_candidate_discovery.csv` (379095 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `r4_cohort_overlap_audit.md` (4097 B): contains paper/claims/audit text = YES (Phase R4 cross-match disjointness assertions and audit verdict — must stay untracked)
  - `r4_download_manifest.csv` (163148 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `r4_qc_report.md` (5437 B): contains paper/claims/audit text = YES (Phase R4 quality-control summary assertions and pass verdict — must stay untracked)
  - `r4_rejected_targets.csv` (5620 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `targets_r3_candidates.csv` (66286 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `targets_r3_candidates.provenance.json` (406 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - `targets_r3_selected.csv` (59103 B): contains paper/claims/audit text = NO (raw tabular CSV / acquisition JSON metadata — kept untracked)
  - **Other top-level untracked directories (`17`):** `independent_review_R2_export/, pilot_out/P3_independent_cohort/, pilot_out/R1/, pilot_out/R2/, pilot_out/R2_ORACLE/, pilot_out/R2_SMOKE/, pilot_out/R3/baselines_eval/, pilot_out/R3/val_dryrun_d4b/, pilot_out/R4/fits/, pilot_out/R4/injections/, pilot_out/R4/lc/, pilot_out/b2_controls/, pilot_out/lc/, protocols/_temp_v1/, results/diagnostics/, results/runs/, submission/` (`results/diagnostics/`, `results/runs/` inside `results/`)
  - **Remaining untracked entries under `reports/` (`126`):**
```text
reports/EXOAI_TESS_FAST_TRACK_FINAL_REPORT.md
reports/SOURCE_AUDIT_BUNDLE/
reports/UPLOAD_BATCH_1/
reports/UPLOAD_BATCH_2/
reports/UPLOAD_FILE_INDEX.csv
reports/b1_configuration_summary.csv
reports/b1_depth_attenuation_summary.csv
reports/b1_detector_recovery_comparison.csv
reports/b1_detrending_experiment_report.md
reports/b1_detrending_trial_results.csv
reports/b1_failure_accounting.csv
reports/b1_independent_scientific_integrity_audit.md
reports/b1_integrity_and_reproducibility_audit.md
reports/b1_paired_statistical_comparison.csv
reports/b1_snr_retention_summary.csv
reports/b2_acquisition_log.csv
reports/b2_acquisition_report.md
reports/b2_integrity_and_overlap_audit.md
reports/b2_qc_results.csv
reports/figures/
reports/final_research_evidence/
reports/independent_r2_audit/
reports/methodology_documentation_correction_report.md
reports/ml_a_phase_m1_readiness_audit.md
reports/ml_a_phase_m2_pipeline_hardening_report.md
reports/ml_a_phase_m3_candidate_data_report.md
reports/ml_a_phase_p1_attrition_analysis.csv
reports/ml_a_phase_p1_bootstrap_reproduction.json
reports/ml_a_phase_p1_claim_evidence_audit.md
reports/ml_a_phase_p1_far_confidence_intervals.csv
reports/ml_a_phase_p1_mcnemar_results.csv
reports/ml_a_phase_p1_statistical_reproduction_report.md
reports/ml_a_phase_p2_manuscript_alignment_report.md
reports/ml_a_phase_p3_artifact_integrity_manifest.json
reports/ml_a_phase_p3_cohort_overlap_audit.csv
reports/ml_a_phase_p3_evaluation_protocol.md
reports/ml_a_phase_p3_execution_readiness_checklist.md
reports/ml_a_phase_p3_independent_cohort_readiness_report.md
reports/ml_a_phase_p3_readiness_decision.md
reports/ml_a_phase_p3_scientific_correction_addendum.md
reports/ml_a_phase_p3_sector15_acquisition_manifest.csv
reports/ml_a_phase_p3_sector15_acquisition_preflight.md
reports/ml_a_phase_p3_sector15_acquisition_summary.md
reports/ml_a_phase_p3_sector15_bls_report.md
reports/ml_a_phase_p3_sector15_bls_tls_comparison.md
reports/ml_a_phase_p3_sector15_candidate_manifest.json
reports/ml_a_phase_p3_sector15_candidate_pool.csv
reports/ml_a_phase_p3_sector15_comparison_report.md
reports/ml_a_phase_p3_sector15_discovery_report.md
reports/ml_a_phase_p3_sector15_download_log.csv
reports/ml_a_phase_p3_sector15_evaluation_report.md
reports/ml_a_phase_p3_sector15_final_cohort_manifest.json
reports/ml_a_phase_p3_sector15_injection_log.csv
reports/ml_a_phase_p3_sector15_injection_manifest.json
reports/ml_a_phase_p3_sector15_injection_qc.csv
reports/ml_a_phase_p3_sector15_injection_report.md
reports/ml_a_phase_p3_sector15_injection_summary.md
reports/ml_a_phase_p3_sector15_overlap_report.md
reports/ml_a_phase_p3_sector15_preflight_report.md
reports/ml_a_phase_p3_sector15_qc_report.md
reports/ml_a_phase_p3_sector15_qc_results.csv
reports/ml_a_phase_p3_sector15_rejection_reconciliation.md
reports/ml_a_phase_p3_sector15_tls_report.md
reports/ml_a_phase_p3_sector_metadata_audit.csv
reports/ml_a_phase_p3_tic_overlap_verification.csv
reports/ml_a_phase_p4_complementarity_table.csv
reports/ml_a_phase_p4_robustness_metrics.json
reports/ml_a_phase_p4_snr_period_breakdown.csv
reports/paper_inputs/figures_index.md
reports/phase0_depth_verification.md
reports/phase0_m3_integrity.csv
reports/phase0_qc_accounting.csv
reports/phase0_raw_artifact_inventory.csv
reports/phase0_scientific_discrepancies.md
reports/phase0_sector15_depth_comparison.csv
reports/phase0_tic_overlap.csv
reports/phase0_tic_overlap_verification.md
reports/phase0_verification_report.md
reports/phase1_1_b2_control_accounting.md
reports/phase1_1_deliverable_integrity.md
reports/phase1_1_r4_separation_audit.md
reports/phase1_1_readiness_decision.md
reports/phase1_1_statistical_readiness.md
reports/phase1_2_b2_execution_readiness.md
reports/phase1_2_cluster_bootstrap_results.json
reports/phase1_2_paired_comparison.csv
reports/phase1_2_sector15_cluster_bootstrap.md
reports/phase1_blockers.md
reports/phase1_claim_evidence_matrix.csv
reports/phase1_experimental_design.md
reports/phase1_threshold_reconciliation.md
reports/phase_b2_control_cohort_remediation_report.md
reports/phase_b4/
reports/phase_b4_b5_final_execution_report.md
reports/phase_b4_b5_numerical_consistency_audit.md
reports/phase_b4_b5_v2/
reports/phase_b5/
reports/provenance/
reports/r3_phase_a/
reports/r3_phase_b/
reports/r4_acquisition/MANIFEST.json
reports/r4_acquisition/r4_accepted_targets.csv
reports/r4_acquisition/r4_acquisition_report.md
reports/r4_acquisition/r4_candidate_discovery.csv
reports/r4_acquisition/r4_cohort_overlap_audit.md
reports/r4_acquisition/r4_download_manifest.csv
reports/r4_acquisition/r4_qc_report.md
reports/r4_acquisition/r4_rejected_targets.csv
reports/r4_acquisition_report.md
reports/r4_cohort_overlap_audit.md
reports/r4_confirmatory_evaluation_report.md
reports/r4_final_statistical_inference_audit.md
reports/r4_injection/MANIFEST.json
reports/r4_injection/r4_artifact_mapping.csv
reports/r4_injection/r4_host_accounting.csv
reports/r4_injection/r4_injection_config.yaml
reports/r4_injection/r4_injection_metadata.csv
reports/r4_injection/r4_injection_report.md
reports/r4_injection/r4_injection_validation_report.md
reports/r4_injection/r4_rejected_injections.csv
reports/r4_injection_report.md
reports/r4_injection_validation_report.md
reports/r4_qc_report.md
reports/r4_weak_null_calibration_results.json
reports/r4_weak_null_calibration_study.md
reports/r4_weak_null_statistical_inference_audit.md
```

### Item 4: README Broken References (`PASS`)
- Scanned & sized all `4` non-log README references:
  - `pilot_out/R3/r3_injection_grid.csv`: `305,800` B (`<1 MB`), `0` path/secret hits -> force-added & committed in `047f0d6`.
  - `pilot_out/R3/validation_injection_grid.csv`: `60,972` B (`<1 MB`), `0` path/secret hits -> force-added & committed in `047f0d6`.
  - `reports/r4_confirmatory_evaluation_report.md`: `4,539` B (`<1 MB`), `1` `<WORKDIR>` hit (`L4`) -> left untracked; sanitized copy staged in `reports/zenodo_staging_v2p/reports/r4_confirmatory_evaluation_report.md` (`sha256=8db15f26bce6bbd0d057b0d107507c7b5fe23439592dd74aca7e18d5691d3a41`); `README.md` reworded to note Zenodo bundle availability.
  - `reports/r3_phase_b/phase_d0_scientific_interpretation_audit.md`: `30,203` B (`<1 MB`), `27` `<WORKDIR>` link hits -> left untracked; sanitized copy staged in `reports/zenodo_staging_v2p/reports/r3_phase_b/phase_d0_scientific_interpretation_audit.md` (`sha256=fd9b91ee4218c3a77f8612a19b4af57e0bb54d09a5ff28899f288d720c65fb2e`); `README.md` reworded to note Zenodo bundle availability.
- Kept the `3` original `command_log.md` files untracked and added sentence in `README.md`: ledger/README citations of `reports/<x>/command_log.md` refer to the sanitized copies at `reports/zenodo_staging_v2p/reports/<x>/command_log.md` (identical line numbers).

### Item 5: Rebuild & Workspace Verification (`PASS`)
- `README.md`: `sha256=90eed2c34ed8132342e618bb95306e61966c9ca26de59659665caf7d986d46a5` (LF)
- `viz/data.js`: `sha256=bb0e5d55c35acb704dd76f63afcce6653a418444e467251480f9337deaebbb6d`
- `viz/README.md`: `sha256=fea1413500fd36a558732181da26db81cbaf2fd00a5b5c3d605c749db56ed4ce`
- `viz_offline_v2r.zip`: `112744` bytes, `sha256=9608b880deb2f680dbaf79a29342da5d34ed9c0c497903ad0a2917cf530bdfc7` (`0` secrets, `0` PII/emails, `0` local paths, `0` usernames, `0` external URLs; `qa_viz_chrome.py`: `14` views, `0` console errors, `0` overflow)
- `reports/paper_inputs/tables_v2/zenodo_bundle_manifest_v2p.csv`: `rows=4573`, `sha256=69a862935e6078fe7d8c0a6bb2b75c09fa0efad1d3eb6ea5f2870fc4be14e4ba` (`TIER_1=908` incl. `95` tracked scripts & `5` sanitized reports/command logs, `TIER_2=936`, `EXCLUDE_RAW_FITS=2706`, `EXCLUDE_ZIP_DUPLICATE=23`)
- Workspace verification on commit `047f0d6`: `viz/tests` `8 passed`, `verify_paper_inputs_v2l.py` `ALL GATES PASSED (11/11)` (`tests/` `41 passed in 24.68s` immediately prior to commit with identical code/tests, and re-verified on both fresh clones below).

### Item 6: Dual Fresh-Clone Verification & Path/Secret Rescan on `047f0d6` (`PASS`)
- Clone `(a)` `git -c core.autocrlf=true clone --no-hardlinks` (`<TMP>/tb_clone_p15_autocrlf_true`, `HEAD=047f0d69f1d079f258f056a9612b6a8b32e2bfb3`):
  - `readme_crlf=0`, `seals=5/5`, `cdc0463=cdc046322eeba260c09403cc15439eef70873960`
  - `pytest -q tests` (`exit=0`): `41 passed in 25.33s`
  - `pytest -q viz/tests` (`exit=0`): `8 passed in 0.58s`
  - `verify_paper_inputs_v2l.py` (`exit=0`): `OVERALL RESULT: ALL GATES PASSED`
- Clone `(b)` `git -c core.autocrlf=false clone --no-hardlinks` (`<TMP>/tb_clone_p15_autocrlf_false`, `HEAD=047f0d69f1d079f258f056a9612b6a8b32e2bfb3`):
  - `readme_crlf=0`, `seals=5/5`, `cdc0463=cdc046322eeba260c09403cc15439eef70873960`
  - `pytest -q tests` (`exit=0`): `41 passed in 19.61s`
  - `pytest -q viz/tests` (`exit=0`): `8 passed in 0.51s`
  - `verify_paper_inputs_v2l.py` (`exit=0`): `OVERALL RESULT: ALL GATES PASSED`
- Tracked-file secret/path rescan in clone (`tracked=465`, `text=425`, `binary=40`):
  - Allowlisted text files (`20`: `protocols/` (`17`), `scripts/paper_inputs/plan_zenodo_bundle_v2p.py`, `scripts/r4_evaluate_detectors.py`, `viz/tests/test_viz_data.py`): pattern counts recorded; `0` outside real leaks.
  - Outside allowlist text files: `reports/audit/pre_push_verification_v2q.md` only (`outside_real_path_or_email_hits=[]`; pattern-name text only).
  - Binary files: `zip_metadata_hits=[]`, raw weight stream 3-byte `C:\` collisions in `2` `.bin` files (`artifacts/ml_a/weights-v2-cfg_04/artifact.bin`, `artifacts/ml_a/weights-v2-cfg_09/artifact.bin`).
---

## 9. Prompt 16 — Final Pre-Push Verification (Last Check)

### Item 1: Committed Manifest Export (`HEAD` vs Working Tree) (`PASS`)
- Exported `HEAD:reports/paper_inputs/tables_v2/zenodo_bundle_manifest_v2p.csv` to `scratch/manifest_head_export.csv` (`rows=4573`).
- `HEAD` raw: `bytes=1130665`, `crlf=4574`, `sha256=69a862935e6078fe7d8c0a6bb2b75c09fa0efad1d3eb6ea5f2870fc4be14e4ba`
- `HEAD` LF-normalized: `bytes=1126091`, `sha256=5fb7bb00b5882b58b21fa8d734e598ed5a6140ed226978d7e3d1a04474d715a2`
- Working tree raw: `bytes=1130665`, `crlf=4574`, `sha256=69a862935e6078fe7d8c0a6bb2b75c09fa0efad1d3eb6ea5f2870fc4be14e4ba`
- Working tree LF-normalized: `bytes=1126091`, `sha256=5fb7bb00b5882b58b21fa8d734e598ed5a6140ed226978d7e3d1a04474d715a2`
- Byte-for-byte identity: `raw_identical=True`, `lf_identical=True`
- `tier_counts`: `{'EXCLUDE_RAW_FITS': 2706, 'EXCLUDE_ZIP_DUPLICATE': 23, 'TIER_1': 908, 'TIER_2': 936}`
- `sanitized_counts`: `{'EXCLUDE_RAW_FITS:not_bundled': 2706, 'EXCLUDE_ZIP_DUPLICATE:not_bundled': 23, 'TIER_1:no': 903, 'TIER_1:yes': 5, 'TIER_2:no': 936}`

### Item 2: Historical Script `py_compile` Record (`PASS`)
- `scripts/audit_b4_b5_numerical_consistency.py` is retained unchanged as a historical audit helper with a pre-existing `SyntaxError` at L296 and is not part of the reproducing commands.
- `README.md` was not modified (`viz/` hashes unchanged).
```text
--- python -m py_compile scripts/audit_b4_b5_numerical_consistency.py (exit=1) ---
File "scripts/audit_b4_b5_numerical_consistency.py", line 296
    audit_lines.extend([
                      ^
SyntaxError: '(' was never closed
```

### Item 3: Tracked Status, Dry-Run Push & Remote Tags (`PASS`)
```text
pre_section9_tracked_status=''
base_HEAD=2d5585c17f62794b716974877526b001b9ff1257

--- git push --dry-run origin release/clean-v2g:main (exit=0) ---
To https://github.com/rajeshgupta0/tess-transit-benchmark.git
 * [new branch]      release/clean-v2g -> main

--- git ls-remote --tags origin (exit=0) ---
<empty: 0 remote tags>
```
---

## 10. Prompt 21 — Zenodo DOI Metadata & Post-DOI Verification

### Item 1 & Item 2: DOI Metadata (`README.md`, `CITATION.cff`) (`PASS`)
- Target Zenodo DOI: `10.5281/zenodo.24898155` (`https://doi.org/10.5281/zenodo.24898155`), corresponding to the Zenodo replication bundle built from repository commit `4a2841e48c408b35123b90cd55c15c4878c2efa8` (`4a2841e`).
- `README.md` (Section 5 Data Availability): added one bullet sentence referencing the Zenodo DOI link and commit `4a2841e`; all other lines unchanged (`sha256=67a7db0f442be727f85e8bc969b57e29260074093d46fd8b5cfc94838bf23d1f`, `bytes=22217`, `crlf=0`).
- `CITATION.cff`: added `identifiers:` DOI entry (`type: doi`, `value: "10.5281/zenodo.24898155"`, `description: "Zenodo replication bundle (protocol v2.3.0)"`), preserving `cff-version` and all existing fields with no invented paper DOI (`HEAD` blob / LF `sha256=d7b30334dc51850a14330338fcc63992153b87511ad2a8d74c551ab2080d105a`, `bytes=1527`, `crlf=0`).
- Prior published bundle files in `<TMP>/zenodo_upload_v2q` verified untouched (`zenodo_published_untouched=True`).

### Item 3: Rebuild `viz/`, Offline Archive & Manifest (`PASS`)
- `viz/data.js`:
  - `HEAD` git blob / LF (`bytes=834648`, `crlf=0`): `sha256=b4b0e80c2c8e71d72d357924aa717b3884d3091b375a77e63c81bfcaa8f1a6d9`
  - Working tree / offline zip copy (`bytes=853588`, `crlf=18940`): `sha256=6af1016bc2bf062acc8d29f9e706ffa196200131b967d19fdb482a99c16322a5`
- `viz/README.md` (`41` hashed entries):
  - `HEAD` git blob / LF (`bytes=7199`, `crlf=0`): `sha256=687a9b7efcb7b707ce34cf7ab7de0beac72b6299b35e67f05f019d41e74cbf60`
  - Working tree / offline zip copy (`bytes=7267`, `crlf=68`): `sha256=2fa226c0fb1253095b4c4a3125d7bfbd5473a477afa7b2a56225cf92aaf7484e`
- `viz_offline_v2s.zip` (untracked archive, `bytes=112744`): `sha256=083579a8080ac4c50ba6a2f33f54a524b14ad20bc453d6a8110032dab25172c9`; offline content security scan `0` hits; Chrome QA (`qa_viz_chrome.py`): `views=14`, `glossary_items=8`, `overflow_issues=0`, `console_errors=0`, `network_fails=0`, `non_file_reqs=0`.
- `reports/paper_inputs/tables_v2/zenodo_bundle_manifest_v2p.csv` (`rows=4574`):
  - `HEAD` / working tree raw (`bytes=1130847`, `crlf=4575`): `sha256=d710ef59ef712a0880250a44754c71d85c37cfb90f845e9f02a0d4b14fd53cee`
  - LF-normalized: `sha256=9090f5f5b893b5f3d5a0f94a0ef46046d1a77da27ebeb91ed6621174a59dffc4`
  - `tier_counts`: `TIER_1=908`, `TIER_2=936`, `EXCLUDE_RAW_FITS=2706`, `EXCLUDE_ZIP_DUPLICATE=24`
  - `sanitized_counts`: `TIER_1:no=903`, `TIER_1:yes=5`, `TIER_2:no=936`, `EXCLUDE_RAW_FITS:not_bundled=2706`, `EXCLUDE_ZIP_DUPLICATE:not_bundled=24`
- Historical audit sections (`1`-`9`) remain labeled under their historical commits (`047f0d6`, `2d5585c`); no non-historical file carries stale `README.md`, `CITATION.cff`, or `viz/` hashes.

### Item 4: Workspace, Dual Fresh-Clone & Path/Secret Verification on `696746f7bf0a769d258be72741161b53378dbfc3` (`PASS`)
- Workspace verification (`<WORKDIR>`, `seals=5/5`):
  - `pytest -q tests` (`exit=0`): `41 passed in 75.38s (0:01:15)`
  - `pytest -q viz/tests` (`exit=0`): `8 passed in 0.12s`
  - `python scripts/paper_inputs/verify_paper_inputs_v2l.py` (`exit=0`): `OVERALL RESULT: ALL GATES PASSED` (`11/11` gates)
- Fresh clone `(a)` `git -c core.autocrlf=true clone --no-hardlinks` (`<TMP>/tb_clone_p21_autocrlf_true`):
  - `clone_head=696746f7bf0a769d258be72741161b53378dbfc3`, `protocol-v2.3.0-archived^{commit}=cdc046322eeba260c09403cc15439eef70873960`, `seals=5/5`
  - `readme_crlf=0` (`sha256=67a7db0f442be727f85e8bc969b57e29260074093d46fd8b5cfc94838bf23d1f`), `citation_crlf=34` (`sha256=9f30fb702ca2f47c91e3b296fdd4663c74a5a4e16fc29d6d994befac6c4f156b` on checkout; LF git blob `sha256=d7b30334dc51850a14330338fcc63992153b87511ad2a8d74c551ab2080d105a`)
  - `pytest -q tests` (`exit=0`): `41 passed in 44.05s`
  - `pytest -q viz/tests` (`exit=0`): `8 passed in 0.75s`
  - `python scripts/paper_inputs/verify_paper_inputs_v2l.py` (`exit=0`): `OVERALL RESULT: ALL GATES PASSED`
- Fresh clone `(b)` `git -c core.autocrlf=false clone --no-hardlinks` (`<TMP>/tb_clone_p21_autocrlf_false`):
  - `clone_head=696746f7bf0a769d258be72741161b53378dbfc3`, `protocol-v2.3.0-archived^{commit}=cdc046322eeba260c09403cc15439eef70873960`, `seals=5/5`
  - `readme_crlf=0` (`sha256=67a7db0f442be727f85e8bc969b57e29260074093d46fd8b5cfc94838bf23d1f`), `citation_crlf=0` (`sha256=d7b30334dc51850a14330338fcc63992153b87511ad2a8d74c551ab2080d105a`)
  - `pytest -q tests` (`exit=0`): `41 passed in 39.21s`
  - `pytest -q viz/tests` (`exit=0`): `8 passed in 0.73s`
  - `python scripts/paper_inputs/verify_paper_inputs_v2l.py` (`exit=0`): `OVERALL RESULT: ALL GATES PASSED`
- Tracked-file secret/path rescan across `465` tracked files (`425` text, `40` binary, `20` allowlisted):
  - `outside_real_hits=[]`, `zip_meta_hits=[]`
  - Only outside text file matched by pattern words: `reports/audit/pre_push_verification_v2q.md` (sanitized pattern-name mentions only).
  - Binary raw weight-stream 3-byte drive-prefix pattern collisions unchanged (`2` files: `artifacts/ml_a/weights-v2-cfg_04/artifact.bin`, `artifacts/ml_a/weights-v2-cfg_09/artifact.bin`).
