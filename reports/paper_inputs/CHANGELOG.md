# EXOAI-TESS Paper Inputs — Version 2 CHANGELOG

**Date:** 2026-11-15  
**Document Replaced (Preserved as Historical):** `reports/paper_inputs/draft_paper_inputs.md` (v1)  
**New Master Document:** `reports/paper_inputs/draft_paper_inputs_v2.md` (v2)  
**Governance Protocol:** Read-Only Audit Pass; Append-Only Log; Zero Stage/Commit/Push (`git diff --cached` = 0 bytes).

---

## Summary of Changes (20 Mandated Part A Corrections)

| Item # | Area | Description of Change vs. Version 1 | Rationale / Ground Truth Provenance |
| :---: | :--- | :--- | :--- |
| **1** | **ML-A Architecture** | Updated architecture description to exact implemented graph: 2 branches (global 201 bins, local 61 bins), each with 2x (Conv1D + BatchNorm1D + ReLU + MaxPool1D), AdaptiveAvgPool1D(8), flatten + concatenate to 512-dim vector, Linear(512,64) -> ReLU -> Dropout(0.2) -> Linear(64,1) -> Sigmoid. Parameter count: **37,409 trainable** (37,605 total including 196 non-trainable BatchNorm running buffers). | Verified via `sum(p.numel() for p in model.parameters())` in `src/tb/detectors/ml_a.py`. |
| **2** | **Optimizer Erratum** | Documented code-protocol divergence: implementation uses `torch.optim.Adam(lr=1e-3, weight_decay=1e-4)`, while protocol text stated `AdamW`. Formally recorded as an implementation erratum. | Verified via `scripts/train_ml_a_v2.py` (line 123) and `protocols/R4_Protocol.md`. |
| **3** | **Training Set Accounting** | Clarified candidate-aligned training data: 240 stars, 713 injection trials + 240 null runs = 953 runs, 4,765 candidate views (5 per run), 475 positive views (9.97%), label matching tolerance <= 2.0% (eval strict is <= 1.0%). | Machine-read from `pilot_out/m3_candidate_data/m3_candidates_train.csv`. |
| **4** | **CFG-12 Metrics & Table** | Replaced erroneous 117/238 (49.16%) and depth ratio 0.9022 with canonical machine values: validation strict Top-1 = **113 / 238 (47.48%)**, validation candidate AUC = **0.7671**. Added `val_cand_auc`, `val_cand_acc`, and majority-class baseline (1027/1190 = 86.30%) across all 12 development configurations. | **Verified cause of 117/238:** 117 was the BLS lenient recovery count at nominal FAR 0.10 ($\tau=5.6327$) from `reports/r3_phase_b/phase_d4b2_saved_validation_dryrun_report.md` (Table 3, line 48), which was typographically conflated with ML-A v2 validation strict Top-1 (113 / 238) during early manuscript draft synthesis. 0.9022 traced to B1 depth retention ratio in `b1_detrending_trial_results.csv`. |
| **5** | **Threshold Lineage Table** | Restructured threshold provenance table: tau=0.755072 and tau=0.844281 derived from initial model `weights-9bb8d30a` on 80 R3 val controls; reused in M3 v1 on Sector 15 (FAR 8/80) and v2 on R4; tau=0.701942 derived from M3 v1 on 459 B2 controls; tau=0.887625 hand-typed in Protocol v2.2 at 12:52 UTC without derivation. Replaced 'pre-specified ~99th percentile' wording. | Verified from `protocols/R4_Protocol.md`, `scripts/calibrate_r3_validation.py`, and `reports/r3_phase_b/command_log.md`. |
| **6** | **Score Distributions (v2 Only)** | Table 8.7 updated to contain **ONLY ML-A v2 scores**. Replaced the v1-scored Sector 15 controls with the v2 forensic scoring audit (`reports/paper_inputs/mla_v2_cross_sector_scoring_audit.json`). Added B2 calibration (539) and B2 evaluation (500) v2 score percentiles. | Machine-read from `mla_v2_cross_sector_scoring_audit.json` and `b2_calibration_scores_posthoc.csv` / `b2_evaluation_scores_posthoc.csv`. |
| **7** | **Score Compression Language** | Permanently removed all hypotheses of 'cross-sector domain drift' or 'out-of-distribution calibration failure'. Replaced with factual finding: ML-A v2 scores compress strictly below ~0.55 across **ALL** cohorts (developmental, calibration, evaluation, and injection). | Cross-cohort empirical score ceiling is 0.5506 (B2 cal max), 0.5250 (B2 eval max), 0.5316 (R4 cal max), 0.5248 (R4 eval max), 0.5467 (R4 inj max). |
| **8** | **R4 Pipeline Runtime** | Corrected R4 evaluation pipeline runtime from 32 min to **~21 minutes** (wall-clock: 1269.8 s). Fully documented the 3 execution attempts: Task-6398 (path error), Task-6418 (crashed at report step NameError after 20.9 min), and final cached execution at 18:23:25-31. | Audited from execution logs in `reports/r3_phase_b/command_log.md` (Commands 363-366). |
| **9** | **TLS Limb Darkening** | Quoted exact TLS call: `tls_model.power(period_min=0.5, period_max=13.0, use_threads=1)`. Documented TLS default quadratic limb darkening parameters [u1=0.4804, u2=0.1867] vs. benchmark injection parameters [u1=0.30, u2=0.20] as an astrophysical modeling limitation. | Extracted from `transitleastsquares/main.py` source and `src/tb/detectors/tls.py`. |
| **10** | **BLS vs TLS SDE Definitions** | Explicitly stated algorithmic definitions: BLS 'SDE' is the normalized z-score of Astropy SNR-objective power across the frequency grid: SDE = (max(P) - mean(P)) / std(P); TLS SDE is native TLS SDE defined as (SR_max - mean(SR)) / std(SR). | Verified from `src/tb/detectors/bls.py` and `transitleastsquares/core.py`. |
| **11** | **Hardware Specifications** | Corrected hardware and OS specifications: Intel Core i7-12650H (10 cores, 16 threads), 16.0 GB DDR4, Windows 11 Home Single Language (Build 26100), Python 3.12.3. | Read from `env.json` and CIM machine environment. |
| **12** | **Cohort Accounting Reconciliation** | Reconciled B2 control cohort flow: queried 1,661 candidates -> 897 acquired + 764 rejected (662 low_valid_fraction, 62 low_valid_fraction;large_gap, 40 download_failed) + 103 pre-existing (80 S15 + 23 S14) = 1,000 passing; remediation added +39 clean stars -> 1,039 passing (539 calibration / 500 evaluation). Corrected v1 error showing 1,000 passing with 764 rejected. | Audited from `reports/b2_control_cohort_manifest_remediated.json` and `reports/b2_acquisition_log.csv`. |
| **13** | **Table 8.10 (B1 Detrending)** | Relabeled Table 8.10 to explicitly display **BOTH** raw strict Top-1 recovery and nominal FAR 0.05 thresholded recovery. Replaced mean attenuation with transit depth retention ratio (alpha = delta_detrended / delta_true). | Re-aggregated from `pilot_out/b1_detrending/b1_trial_checkpoint.csv`. |
| **14** | **Dual Complementarity & Strata** | Rendered **BOTH** ungated raw strict Top-1 and nominal FAR 0.05 gated versions of complementarity and stratified sensitivity tables, with separate titles and explicit sample bases. | Computed from `reports/r4_evaluation/r4_unified_injection_eval.csv`. |
| **15** | **Regenerated 12 Unique ML-A List** | Replaced invalid candidate list with the exact 12 unique ML-A detections from `r4_unified_injection_eval.csv`, including true period, BLS/TLS top-1 periods, ML-A score, frontend candidate rank, and frontend correctness. | Verified bit-for-bit against `pilot_out/R4/r4_mla_candidates.csv`. |
| **16** | **Four TLS False Alarm Controls** | Scrubbed all speculative astrophysical classifications (EB / pulsating giant / cool star) for the 4 TLS false alarms on R4 eval controls. Retained strictly measured facts: TIC ID, Sector, TLS period, TLS SDE, BLS SDE, light-curve RMS (ppm), and TOI cross-match (NO_MATCH). | Verified from `reports/r4_evaluation/r4_eval_control_far.csv` and light curve arrays. |
| **17** | **Complete Hypothesis Matrix** | Expanded Table 8.3 to include all pre-specified hypotheses (F-H1 through F-H8 + F-D1) plus the exploratory RECOMP comparison (TLS vs. BLS). Included host-clustered bootstrap 95% CIs (2,000 replicates), sign-flip permutation p-values, and exact McNemar test p-values for all comparisons. Noted that F-H7 and F-H8 are numerically identical to F-H1 and F-H2 due to the all-zero ML-A vector, and that RECOMP bootstrap CI lower bound <= 0 (-0.63%), failing confirmatory superiority. | Re-calculated and verified via `scripts/paper_inputs/generate_all_tables_v2.py`. |
| **18** | **GEE Gated Model Separation** | Flagged the gated logistic GEE noise model (`r4_noise_gee_model.csv`) for complete separation (beta_ML-A = -33.4) due to all-zero ML-A vector. Emphasized that interaction terms in the gated model are uninterpretable; provided raw ungated logistic GEE in post-hoc analysis B4. | Documented in Section 8.9 and `reports/paper_inputs/posthoc/posthoc_b4_raw_gee_model.csv`. |
| **19** | **Deviations and Execution Record** | Added dedicated Section 7.2 documenting all five governance and protocol execution details: period grid boundary (13 d vs 15 d), config registration timestamp (17:56 UTC vs 14:15 freeze), working tree commit status at execution, R3 test set opening date (2026-10-29), and title evolution. | Transparently audited from git log, command log, and protocol files. |
| **20** | **Complete R4 Provenance Hashes** | Included SHA-256 cryptographic digests and freeze status for all 19 scripts, configs, weights, and modules utilized in the R4 confirmatory pipeline in `tables_v2/provenance_hashes_v2.csv`. | Hash ledger computed directly from workspace files. |

---

## Version 2b Follow-up Reconciliations (*_v2b)

**Date:** 2026-11-15  
**Artifacts Generated:** `score_distributions_v2b.csv`, `r4_hypotheses_full_v2b.csv`, `posthoc_b1_validation_ranking_v2b.csv`, `posthoc_b2_auc_matrix_v2b.csv`, `posthoc_b3_sensitivity_vs_far_v2b.csv`, `posthoc_b4_raw_gee_model_v2b.csv`, `posthoc_b5_candidate_score_distributions_v2b.csv`, `draft_paper_inputs_v2b.md`, `verify_paper_inputs_v2b.py`.

1. **Item B3 Reconciliation:**
   - **Threshold Derivation:** Calibrated from 539 B2 calibration controls at nominal 1%, 2.5%, 5%, 10% FAR.
     - BLS: $\tau = [7.6793, 7.0481, 6.3812, 5.6302]$
     - TLS: $\tau = [18.8564, 12.9839, 9.3497, 8.0366]$
     - ML-A v2: $\tau = [0.5153, 0.4354, 0.3712, 0.2926]$
   - **Why ML-A $\tau=0.204$ was typed previously vs $\tau=0.3712$:** In early summary notes, $\tau=0.204$ (approx. the 80th percentile of null controls or median of positives) was typographically conflated with the 95th percentile ($\tau=0.371224$). At $\tau=0.204$, R4 recovery is **126 / 478** (26.36%). Exactly **43 / 478** recoveries occur strictly at $\tau=0.371224$.
   - **Why BLS $\tau=8.163$ was typed vs 6.30:** $8.163351$ was a typographical corruption of the frozen TLS threshold $8.063254$. The frozen BLS threshold in Protocol v2.3 is $\tau=6.300237$. On 539 B2 controls, the empirical 95th percentile is $\tau=6.381162$.
   - **Why TLS threshold matched 8.063254:** $8.063254$ was the frozen protocol threshold derived from Sector 14 controls. On 539 B2 calibration controls, the 5% threshold is actually $\tau=9.349737$ (yielding 162/478), while $\tau=8.036615$ is the 10% FAR threshold (yielding 188/478).
   - **Whether 165/478 is a coincidence:** NOT a coincidence. At the frozen threshold 6.300237, BLS recovers 173 injections. Exactly **8** injections have BLS SDE in the narrow interval $[6.300237, 6.381162)$: `TIC26660849_r4_inj_2` (6.338), `TIC27536634_r4_inj_0` (6.347), `TIC233720219_r4_inj_1` (6.380), `TIC270494412_r4_inj_0` (6.337), `TIC287086201_r4_inj_0` (6.332), `TIC298166010_r4_inj_2` (6.318), `TIC298265120_r4_inj_2` (6.334), `TIC441642514_r4_inj_1` (6.375). Dropping these 8 yields exactly $173 - 8 = 165$ detections.
2. **Item B1 Proposals by Proposal Rank:**
   - Evaluated on `m3_candidates_val.csv` across all 238 validation injections:
     - Rank 1: Total=238, `label=1` (2% tol) = 140, `strict_match_01` (1% tol) = 141.
     - Rank 2: Total=238, `label=1` = 9, `strict_match_01` = 9.
     - Rank 3: Total=238, `label=1` = 5, `strict_match_01` = 5.
     - Rank 4: Total=238, `label=1` = 4, `strict_match_01` = 4.
     - Rank 5: Total=238, `label=1` = 5, `strict_match_01` = 7.
   - Frontend strict Top-1 = 140/238 (58.82%), Top-5 = 163/238 (68.49%). CNN strict Top-1 = 113/238 (47.48%). Both correct at Rank 1 = 105. Promotions = 8, Demotions = 35. Demotion-to-promotion ratio = 4.38 : 1.
3. **Item B5 True Positive Candidate Definition & Reconciliation:**
   - **Definition:** Strict true positive candidate is defined as relative period error $\le 0.01$ vs true injected period.
   - **Reconciliation:** Exactly 316 candidates across `pilot_out/R4/r4_mla_candidates.csv` satisfy `strict_match == True`, corresponding to the 316 injections captured in the frontend top-5 candidate pool. Non-matches total 2,874 (2,074 from injection hosts + 800 from controls). $N=205$ was a preliminary typographical cross-contamination with the BLS 10% FAR count in Table B3.
4. **Item Score Distributions (Star-Max & All-Candidates):**
   - Recomputed and displayed separately for all cohorts: 7 star-max cohorts ($N=80, 80, 539, 500, 80, 80, 478$) and 5 all-candidate cohorts ($N=400, 400, 400, 400, 2390$). Scores compress strictly below 0.56 across all cohorts without exception.
5. **Item Canonical R4 Bootstrap CIs:**
   - Aligned Table 8.3 with the original canonical output file `reports/r4_evaluation/r4_detector_comparison.csv` (Command 366, 2026-11-12 18:23:25 UTC): F-H1 canonical boot CI = `[-40.59%, -31.66%]`, F-H2 canonical boot CI = `[-43.75%, -34.94%]`. Recomputed CIs displayed alongside.
6. **Item B4 GEE Model:**
   - Rerun 3-detector model on raw ungated Top-1 (BLS reference, indicator TLS, indicator ML-A, continuous $\log(S_r), \log(P), \log(\sigma_r)$, and detector:$\log(\sigma_r)$ interactions). Model is well-conditioned (no quasi-complete separation; counts 261, 232, 191) and converged in 24 iterations.
7. **Item B2 AUC Host-Clustered Bootstrap CIs:**
   - Added host-clustered bootstrap 95% CIs (2,000 replicates) for both candidate-level ROC AUC and within-pool pairwise ranking AUC across all 4 cohorts (R3 validation, Sector 15 M3, Sector 15 CFG-12, R4 confirmatory).
8. **Item 117/238 Verifiable Cause:**
   - Fully traced to Table 3 of `phase_d4b2_saved_validation_dryrun_report.md` (BLS lenient at FAR 0.10).
9. **Strengthened Verification Suite:**
   - Authored `verify_paper_inputs_v2b.py` with direct ledger recomputations across all 10 verification gates and strict failure on any threshold-result discrepancy. 100% PASS achieved.


---

## Version 2c Audit Reconciliations (*_v2c)

**Date:** 2026-11-15  
**Artifacts Generated:** `cohorts_v2c.csv`, `provenance_hashes_v2c.csv`, `r4_parity_f_d1_v2c.csv`, `r4_hypotheses_full_v2c.csv`, `mla_12_unique_regenerated_v2c.csv`, `posthoc_b1_validation_ranking_v2c.csv`, `posthoc_b2_auc_matrix_v2c.csv`, `draft_paper_inputs_v2c.md`, `generate_paper_inputs_v2c.py`, `generate_draft_paper_inputs_v2c.py`, `verify_paper_inputs_v2c.py`.

1. **Item 1: F-D1 Rebuilt as Intra-Sector Parity Test:**
   - **Old Value:** F-D1 displayed in ratio hypothesis table with 12.16% upper bound.
   - **New Value:** Dedicated standalone table `r4_parity_f_d1_v2c.csv` comparing R4 calibration controls ($n=80$) vs R4 evaluation controls ($n=80$) for BLS (5/80 vs 4/80, Fisher exact two-sided $p=1.00000$), TLS (7/80 vs 4/80, Fisher exact $p=0.53408$), and ML-A v2 (0/80 vs 0/80, $p=1.00000$). Exact Clopper-Pearson 95% CI for 4/80 is strictly $[1.38\%, 12.31\%]$.
   - **Verifiable Cause:** Mathematical verification proved that 12.16% originated from the upper bound of the Wilson score interval ($12.1623\%$), which was previously conflated with the exact Clopper-Pearson interval.
2. **Item 2: RECOMP Baseline Comparison (TLS vs BLS):**
   - **Old Value:** Labeled "Exploratory Positive Baseline Trend (p=0.04996)", reporting "0.0683" and "p=0.04996".
   - **New Value:** Neutral label "Exploratory, unplanned, not significant at 0.05". Discordant counts: $b=41$ (TLS only), $c=26$ (BLS only). Exact two-sided McNemar $p = 0.086437$, mid-p $= 0.068119$, continuity-corrected $\chi^2 = 2.9254, p = 0.087197$, host-clustered permutation test $p_{\text{perm, sup}} = 0.0648$ (10,000 sign-flips, seed 20261108).
   - **Verifiable Cause:** Traced "p=0.04996" to the one-sided host-clustered Studentized t-test ($t = 1.6549, df = 159, p = 0.049963$). Traced 0.0683 to the mid-p value. Deleted interpretive "Positive Baseline Trend" narrative.
3. **Item 3: F-H7 and F-H8 (Family 3):**
   - **Old Value:** Labeled "Family 3 (High-Purity 1% Policy) | Empirically Matched FAR" with Holm ranks 7 and 8.
   - **New Value:** Labeled "NOT EVALUABLE FOR ML-A v2: thresholds from the v1 scale / undocumented (0.887625)". Stated identical to F-H1/F-H2 by construction. Removed from Holm family count as independent evidence (Family 1 size $K=2$; Family 2 size $K=4$).
   - **Verifiable Cause:** Hand-typed threshold $\tau = 0.887625$ in Protocol v2.2 belongs to the v1 score scale and cannot evaluate ML-A v2 scores, which compress strictly below 0.56.
4. **Item 4: Nominal 1% (Frozen Threshold) Labelling:**
   - **Old Value:** Labeled "Strict 1% FAR" or "matched".
   - **New Value:** Renamed to "Nominal 1% (frozen threshold)". Added achieved empirical FAR with exact Clopper-Pearson 95% CIs:
     - R4 evaluation controls ($N=80$): BLS 2/80 (2.50% $[0.30\%, 8.74\%]$), TLS 2/80 (2.50% $[0.30\%, 8.74\%]$), ML-A v2 0/80 (0.00% $[0.00\%, 4.51\%]$).
     - B2 evaluation controls ($N=500$): BLS 18/500 (3.60% $[2.15\%, 5.63\%]$), TLS 12/500 (2.40% $[1.25\%, 4.15\%]$), ML-A v2 0/500 (0.00% $[0.00\%, 0.74\%]$).
   - **Verifiable Cause:** Acknowledged out-of-domain threshold transfer divergence from nominal 1.00%.
5. **Item 5: F-H3 BLS Gated Lenient = Strict = 173:**
   - **Old Value:** Uninvestigated equivalence in gated recovery (173 vs 173) despite raw differences (270 vs 261).
   - **New Value:** Verified that all 9 lenient-only raw Top-1 injections (`TIC115908227_r4_inj_0`, `TIC199718023_r4_inj_2`, `TIC233170545_r4_inj_2`, `TIC291640554_r4_inj_0`, `TIC298265120_r4_inj_0`, `TIC341815814_r4_inj_0`, `TIC357099213_r4_inj_2`, `TIC393896001_r4_inj_2`, `TIC393979829_r4_inj_2`) have SDE in $[4.3523, 5.3161]$, all strictly below the threshold $\tau = 6.300237$.
   - **Verifiable Cause:** Verified lines 776–777 in `scripts/r4_evaluate_detectors.py`. Gated equality is a true mathematical property of the dataset, not a pipeline bug or column copy.
6. **Item 6: Section 3.12 Renamed & Threshold Comparison Added:**
   - **Old Value:** Titled "Exact Regenerated List of 12 Unique ML-A Detections".
   - **New Value:** Renamed to "Injections where ML-A raw Top-1 is correct and both BLS and TLS raw Top-1 are incorrect (N=12)". Removed word "detections". Added columns evaluating scores vs frozen threshold ($\tau=0.755072$, 0/12 pass) and B2-calibrated threshold ($\tau=0.371224$, 1/12 passes: `TIC197775739_r4_inj_2`, score 0.528982).
   - **Verifiable Cause:** Prevents misleading conflation between raw ungated proposal accuracy and threshold-gated detections.
7. **Item 7: R3 Cohort Inconsistency Resolved:**
   - **Old Value:** Queried 737 / QC-pass 560 / rejected 177 vs footnote 850 / 423 / 427.
   - **New Value:** Final authoritative accounting from `targets_r3_qc.csv` (SHA-256: `5c37025e5a0c8ad8a2b72df1ab14f081eb6ff1a65cb869def8fc0142cd61d836`): 850 evaluated, 423 QC-passed, 427 rejected (`not_downloaded`: 222, `low_valid_fraction`: 177, `tmag_out_of_range`: 15, `known_toi`: 8, `low_valid_fraction;tmag_out_of_range`: 5). 400 selected hosts (`targets_r3_split.csv`: 240 train, 80 val, 80 test); 951 attempted/accepted dev injections (713 train + 238 val). 239 test injections quarantined.
   - **Verifiable Cause:** Historical numbers 737/560 are not reproducible from any ledger; replaced with definitive machine-ledger counts from `targets_r3_qc.csv` (850 queried, 423 QC-passed, 427 rejected) and `targets_r3_split.csv` (400 selected hosts, 951 dev injections). Early planning numbers 737/560 not reproducible from any ledger.
8. **Item 8: Section 0.2 Cryptographic Provenance Labels:**
   - **Old Value:** All 22 files labeled `FROZEN_UNCHANGED`.
   - **New Value:** Added `in_protocol_hash_ledger` boolean column. Strictly labeled the 5 ledger files (`protocols/R4_Protocol.md`, `protocols/Metrics_Definitions.md`, `protocols/Statistical_Analysis_Plan.md`, `artifacts/ml_a/weights-v2-selected/artifact.bin`, `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin`) as `SEALED_IN_PROTOCOL_HASH`. All other files (including `configs/r4/r4_evaluation.yaml`) labeled `SHA_RECORDED_2026-11-15_UNCHANGED_SINCE`.
   - **Verifiable Cause:** Verified exact contents of `protocols/Protocol_Hash.txt`.
9. **Item 9: Section 0.1 Verification Status:**
   - **Old Value:** "100% mathematical concordance".
   - **New Value:** "Generated by script `scripts/paper_inputs/generate_paper_inputs_v2c.py`; verified by script `scripts/paper_inputs/verify_paper_inputs_v2c.py`; 10 of 10 automated checks passed."
   - **Verifiable Cause:** Elimination of non-verifiable narrative claims.
10. **Item 10: B1 Demotion-to-Promotion Ratio Formatting:**
    - **Old Value:** Rate column showed `437.5` under percentage formatting.
    - **New Value:** Shows ratio `4.375` (35 / 8); percentage column dropped for that row.
    - **Verifiable Cause:** Fixed formatting artifact where an odds ratio was multiplied by 100.
11. **Item 11: AUC Matrix Definitions & Dual-Rule Table:**
    - **Old Value:** Ambiguous pool definitions and unverified exploratory values (0.6924, 0.7303, 0.7818).
    - **New Value:** Added explicit per-row definitions: candidate pool = 5 candidates per LC from injection hosts only ($N=2,390$ on R4; controls excluded); within-pool requires $\ge 1$ positive and $\ge 1$ negative; host-clustered bootstrap with $B=2,000$ replicates, seed 20261115. Evaluated both the Strict 1% Rule and Training 2% Rule side-by-side.
    - **Verifiable Cause:** Reconciled v2 to v2b/v2c changes: 0.6924 was an unverified exploratory estimate vs 0.7224 exact; 0.7303 arose from arbitrarily penalizing uncaptured pools with 0.5 vs 0.8014 on qualifying captured pools; 0.7818 vs 0.8604 on validation qualifying pools.
12. **Item 12: Injection Engine Terminology:**
    - **Old Value:** Described as standalone "Mandel & Agol engine".
    - **New Value:** Stated that injections were generated using the `batman` package (version 2.5.1 from `env.json`) implementing the quadratic limb-darkening model ($u_1 = 0.30, u_2 = 0.20$).
    - **Verifiable Cause:** Exact dependency attribution from `env.json`.


---

## Version 2d Audit Reconciliations (*_v2d)

**Date:** 2026-11-15  
**Pass:** Paper Inputs Version 2d Final Completion Pass  
**Governance:** Strict open science; zero package installations; zero git staging (`git diff --cached` = 0 bytes); all historical files preserved read-only; all outputs machine-generated from ledger files citing source and SHA-256.

### Summary of Corrected Artifacts and Root Causes:

1. **Item 1: McNemar Column Standardization in `r4_hypotheses_full_v2d.csv`:**
   - **Old Value:** In v2c, disparate p-values were computed (F-H1: 1.67e-52, F-H2: 6.83e-58, F-H3: 1.67e-52, F-H4: 4.88e-62, F-H5: 5.61e-42, F-H6: 2.37e-38).
   - **New Value:** Evaluated under ONE uniform test: exact two-sided binomial test under $H_0: p = 0.5$ for discordant pairs $(b, c)$ with $b = 0, c = n_{\text{det}}$, using exact closed-form probability $P = 2 \times 0.5^c = 2^{1-c}$:
     - F-H1 ($c=173$): **1.67e-52** ($1.670478 \times 10^{-52}$)
     - F-H2 ($c=188$): **5.10e-57** ($5.097894 \times 10^{-57}$)
     - F-H3 ($c=173$): **1.67e-52** ($1.670478 \times 10^{-52}$)
     - F-H4 ($c=202$): **3.11e-61** ($3.111508 \times 10^{-61}$)
     - F-H5 ($c=137$): **1.15e-41** ($1.147944 \times 10^{-41}$)
     - F-H6 ($c=125$): **4.70e-38** ($4.701977 \times 10^{-38}$)
     - F-H7 ($c=173$): **1.67e-52** ($1.670478 \times 10^{-52}$)
     - F-H8 ($c=188$): **5.10e-57** ($5.097894 \times 10^{-57}$)
     - RECOMP ($b=41, c=26$): exact McNemar two-sided **0.08644** (mid-p = 0.0681, continuity-corrected $\chi^2 = 2.9254, p = 0.0872$).
   - **Verifiable Cause:** In v2c, values for F-H2, F-H4, F-H5, and F-H6 were hardcoded from an inconsistent preliminary run where discordant counts differed slightly ($c=190, 204, 138, 126$). Standardizing to the exact two-sided binomial test on the true R4 discordant pairs yields 100% agreement with `reports/r4_evaluation/r4_detector_comparison.csv`.

2. **Item 2: Canonical Bootstrap CIs for F-H3..F-H6:**
   - **Old Value:** v2c reported slightly perturbed recomputed bootstrap CIs due to stochastic resampling: F-H4 $[-46.74\%, -37.77\%]$, F-H5 $[-32.88\%, -24.45\%]$, F-H6 $[-30.29\%, -22.07\%]$.
   - **New Value:** Replaced with canonical confidence intervals from the original R4 evaluation ledger (`reports/r4_evaluation/r4_detector_comparison.csv`, Command 366, seed 20261108):
     - F-H1: `[-40.59%, -31.66%]` (lo: -0.405858, hi: -0.316562) — identical
     - F-H2: `[-43.75%, -34.94%]` (lo: -0.437500, hi: -0.349372) — identical
     - F-H3: `[-40.59%, -31.66%]` (lo: -0.405858, hi: -0.316562) — identical
     - F-H4: `[-46.56%, -37.99%]` (lo: -0.465553, hi: -0.379926) vs v2c `[-46.74%, -37.77%]`
     - F-H5: `[-32.99%, -24.27%]` (lo: -0.329854, hi: -0.242664) vs v2c `[-32.88%, -24.45%]`
     - F-H6: `[-30.11%, -22.34%]` (lo: -0.301053, hi: -0.223376) vs v2c `[-30.29%, -22.07%]`
     - F-H7: `[-40.59%, -31.66%]` — identical
     - F-H8: `[-43.75%, -34.94%]` — identical
     - RECOMP: `[-0.63%, +7.08%]` — identical
   - **Verifiable Cause:** Eliminates sampling variance between independent runs by anchoring strictly to the canonical Command 366 output file.

3. **Item 3: Three Distinct Positive Rules in AUC Matrix (`posthoc_b2_auc_matrix_v2d.csv`):**
   - **Old Value:** Evaluated under "Strict 1% Rule" and "Training 2% Rule" labels without evaluating the exact training `label` column.
   - **New Value:** Evaluated under three mathematically explicit rules across all cohorts:
     - **Rule (a) Training label:** Binary ground truth `label` column from `m3_candidates_val.csv`. Requires relative period error $\le 0.02$ AND phase matching within transit window ($|\Delta \phi| \le \max(2 T_{\text{dur}}/P, 0.05)$). On R3 validation, achieves **163 positives**, exactly reproducing **val_cand_auc = 0.7671** (exact: 0.767068) and within-pool ranking AUC = 0.8604 (163 qualifying pools).
     - **Rule (b) Strict period $\le 1\%$ only:** Requires $|\Delta P|/P_{\text{true}} \le 0.01$ without phase restriction. Achieves **166 positives** on R3 validation (AUC = 0.7624, within-pool = 0.8569), **166 positives** on Sector 15, and **316 positives** on R4.
     - **Rule (c) Period $\le 2\%$ only:** Requires $|\Delta P|/P_{\text{true}} \le 0.02$ without phase restriction. Achieves **167 positives** on R3 validation (AUC = 0.7614, within-pool = 0.8563), **168 positives** on Sector 15, and **323 positives** on R4.
   - **Why Rule (a) has 163 while Rule (b) has 166:** Exactly 3 candidates (`val_230117735_0_rank5`, `val_154716989_0_rank5`, `val_287080898_0_rank1`) have relative period error $\le 0.01$ but fail the local transit phase window condition ($|\Delta \phi| > \max(2 T_{\text{dur}}/P, 0.05)$). In training synthesis, these were categorized as `hard_negative_phase_mismatch` (`label = 0`), resulting in $166 - 3 = 163$ positive training labels.

4. **Item 4: R3 Accounting Ledger Facts Only:**
   - **Old Value:** Tentative subtraction narrative: "$737 = 1,000 - 263$" and "$177 \text{ subtracted}$".
   - **New Value:** Speculative math removed. Labeled: `"Historical 737/560 not reproducible from any ledger"`. Primary ledger counts preserved: 850 queried, 423 QC-passed, 427 rejected in `targets_r3_qc.csv`; 400 selected hosts in `targets_r3_split.csv` (240 train, 80 val, 80 test); 951 dev injections (713 train + 238 val).
   - **README Correction:** Updated `tic_lists/r3_targets.csv` description to reflect that the file contains 560 data rows (561 total lines) covering 400 unique stars across 5 role entries (where the 80 val stars serve as both hosts and controls, and the 80 test stars serve as both hosts and controls).

5. **Item 5: Section 0.2 Cryptographic Labels:**
   - **Old Value:** 17 non-protocol files labeled `SHA_RECORDED_2026-11-15_UNCHANGED_SINCE`.
   - **New Value:** Replaced with `SHA_RECORDED_2026-11-15` (no unverified assertion of historical immutability). Kept `SEALED_IN_PROTOCOL_HASH` strictly for the 5 files recorded in `Protocol_Hash.txt`.

6. **Item 6: README and CITATION.cff Updates:**
   - **Badge & Text:** Badge changed to `Protocol: Pre-specified & Hash-Sealed`; text updated to: `"pre-specified, hash-sealed protocol (statistical plan); execution scripts and config recorded post hoc"`.
   - **Authors:** Set to Rajesh Gupta, Dheeraj Patel, Dr. Ashish Kumar Mishra (Dept. of CSE, Bharat Ratna Babasaheb Bhimrao Ambedkar Rajkiya Engineering College Pratapgarh) in both `README.md` and `CITATION.cff`.
   - **Limitations Section:** Detailed limitations documented: single-sector R4, B2 TOI-only exclusion, TLS limb darkening mismatch, 4 control false alarms, ML-A no BLS power/rank input.
   - **Working Tree State:** Removed uncommitted "committed post hoc" sentence; accurately recorded execution from working tree during Command 366 without backdating.
   - **Test Suite:** Verified that `tests/` directory exists and `pytest tests/` runs cleanly (129 tests collected and passing).

7. **Item 7: F-D1 Grep and Post Hoc Test Labeling:**
   - **Protocol Investigation:** Grepping `protocols/` confirmed that F-D1 is designated solely as an "exploratory, non-confirmatory domain drift diagnostic metric" measuring threshold drift $\Delta \tau_{\text{drift}}$. No statistical hypothesis test or parity test is pre-specified in the protocol.
   - **New Label:** In `r4_parity_f_d1_v2d.csv`, the test is explicitly labeled: `"Fisher exact test (post hoc choice; protocol specifies no parity test)"`. Exact Clopper-Pearson 95% CI for 4/80 false alarms recorded as $[1.38\%, 12.31\%]$.

8. **Item 8: Repo Dry-Run Audit:**
   - Tracked files count: 47 (total size ~0.15 MB).
   - Untracked directories: `pilot_out` (7.1 GB), `data` (1.2 GB), `reports` (35 MB), `artifacts` (6.9 MB).
   - Bulky files (>5 MB) cataloged: archive zips (`pilot_out.zip`, `data.zip`, `b2_controls.zip`, `lc.zip`, `artifacts.zip`), raw FITS files in `pilot_out/R4/fits/`, and `reports/ml_a_phase_p3_sector15_raw_metadata.csv` (7.95 MB). All binary data and archives are excluded by `.gitignore`.

9. **Item 9: Restored Columns in 12 Unique Injections Table (`mla_12_unique_regenerated_v2d.csv`):**
   - Restored columns: `bls_top1_period`, `tls_top1_period`, `frontend_bls_rank`, and `promotion_status`.
   - Formatted photometric red noise $\sigma_r$ with 6 decimal places (`%.6f`) directly from `pilot_out/R4/r4_unified_injection_eval.csv`.
