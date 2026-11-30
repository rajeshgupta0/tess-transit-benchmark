# EXOAI-TESS Offline Presentation Dashboard (`viz/`)

Zero-network, standalone HTML/JS/SVG presentation dashboard for the EXOAI-TESS benchmark confirmatory and post hoc ledgers.

## Opening the Dashboard

Open `viz/index.html` directly in any Chromium, Firefox, or Edge browser via `file://` (zero web server, zero CDN, zero external network requests required).

### Keyboard & Presentation Controls
- `Left` / `Right`: Navigate views V1-V14
- `O`: Toggle 14-view Overview Grid
- `G`: Open/close Protocol Glossary drawer (verbatim excerpts from `protocols/*.md`)
- `F`: Toggle fullscreen presentation mode
- `P`: Open multi-page Print layout
- **SVG / PNG buttons**: Export the active view chart locally

## Rebuilding `viz/data.js` & Running Tests

```bash
python viz/build_viz_data.py
pytest -q viz/tests/test_viz_data.py
```

## Source Ledger Provenance (SHA-256)

| Tracked Source File | SHA-256 (Full 64-char) | Short (12) |
| :--- | :--- | :--- |
| `reports/r4_evaluation/r4_unified_injection_eval.csv` | `95f9cbf259ddd5dcb671c6f18786c4fd3f3dff2da4c85390a56aa6e1dff57c2e` | `95f9cbf259dd` |
| `reports/r4_evaluation/r4_detector_comparison.csv` | `d5abe3b2f08db17657ad25a7a827593851f82dc338730015aecbc89f2fdf67f2` | `d5abe3b2f08d` |
| `reports/r4_evaluation/r4_eval_control_far.csv` | `4bb5554d86c9762883a7320c4f93e3da7249adb6bbe20e3dd2eecefc56383ccd` | `4bb5554d86c9` |
| `reports/r4_evaluation/r4_cal_control_diagnostic.csv` | `306b902adcf20b513fde446d5f744cf4e88464fbbcbd755d3ffd5c76c2bdd4c3` | `306b902adcf2` |
| `reports/paper_inputs/tables_v2/core_results_v2l.csv` | `2f0a487f18a2166a22dd4d2cacd2ceb0cc75ebad6e1b294ed3ccba20ed7537e4` | `2f0a487f18a2` |
| `reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2l.csv` | `2769ca489c730791aadd58460b67c2496db1a90aa32b4abdd28aeb5b775b69c8` | `2769ca489c73` |
| `reports/paper_inputs/tables_v2/matched_far_paired_quantile_v2l.csv` | `a55a00ba52e0188521393d9e3e4b8bc25f678c6ed3f761292dd5e0c951bf7272` | `a55a00ba52e0` |
| `reports/paper_inputs/tables_v2/sensitivity_curve_v2h.csv` | `8905a49f501d646ec55094bbb85bd9b7b3013c1623130852645581ecaee269b6` | `8905a49f501d` |
| `reports/paper_inputs/tables_v2/strata_matched5_v2k.csv` | `19543323b92df9a763cd5452cbb49eb7d2a5758e6a40937cb08a59b0806f7621` | `19543323b92d` |
| `reports/paper_inputs/tables_v2/strata_sigmar_within_sr_v2j.csv` | `8ab9b6d0dab3cda9e9b9441c26419eedab0b32879dcbf98adae45c9d31046c2e` | `8ab9b6d0dab3` |
| `reports/paper_inputs/tables_v2/strata_ungated_v2.csv` | `8b2661a6867cb419e230f562ae23f55176c1758078d9521bba42810ca3866c8b` | `8b2661a6867c` |
| `reports/paper_inputs/tables_v2/reranking_vs_frontend_v2i.csv` | `7cfded27babb9dd050c3290671f4459ae7f46a17367bb54a8ca7f7d7ded13ba0` | `7cfded27babb` |
| `reports/paper_inputs/tables_v2/logit_pairwise_v2l.csv` | `ebb84f6fa43be5aba421fc8df2fffd11f20aa43d0a6c4066f06e865b056030be` | `ebb84f6fa43b` |
| `reports/paper_inputs/tables_v2/holm_family_v2l.csv` | `a96b154fa1cd64217d53c1b812c03c158f823e678ecbdfbb1b2bd0f71c549d70` | `a96b154fa1cd` |
| `reports/paper_inputs/tables_v2/f_d1_drift_v2l.csv` | `3e1b7f2905553183e2a1d36302334816503c270871489e96b60ab66f092d3278` | `3e1b7f290555` |
| `reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv` | `487ff53fed9ccbddc4923756a1e107211f74bf0e597080312c986b704faede0a` | `487ff53fed9c` |
| `reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv` | `8220702852f96d731d63abf199084a066a9db8b3d9c81fc861fb8f3872677adc` | `8220702852f9` |
| `reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv` | `a8739868a7c20704ec3cfcba1569cf3624f3bfa3841f765bb587734f52f9b3fc` | `a8739868a7c2` |
| `reports/paper_inputs/tables_v2/checked_no_deviations_v2l.csv` | `3c89e137f359e669e965fe16008172fe991a9dc8ae0e9c5ac6ce01d6b31cf4e4` | `3c89e137f359` |
| `reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv` | `ee63b82c6171cbea0904dd1f17073698258e0caff7b4b2fc37f94f99390366aa` | `ee63b82c6171` |
| `reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv` | `4c737954f47898f2c97db1bb6b209a6151f49c16f5ad9262b2741f04dea604d9` | `4c737954f478` |
| `reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv` | `f11186d6dbeef36e7a28cda983690a5925fe8a4e2fe87755d23a58d0ce19fa31` | `f11186d6dbee` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_b2matched_v2l.csv` | `aea6b4916bd36388d1c121c0bc4c08f3dc34ec1fcfc3a543d771098d8a249932` | `aea6b4916bd3` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_nominal_v2l.csv` | `42562eaeabb31169f1aee44e3d628c0df5f86dc2fd08dc2f79ea36b96f2cb748` | `42562eaeabb3` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2l.csv` | `208a43f65ec3a09f27449bc2f1733674b9cd79d7b94007e8422a623305544d4d` | `208a43f65ec3` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_summary_v2l.json` | `fe9ea338516d77373d0f17fae260769adce30c53a875cd3423843a8aea81f4ed` | `fe9ea338516d` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_baseline_parity_v2o.csv` | `55dd34a3a73adeb61d1c83ae292e380e24208a33caf9a135b947b4f858079ad4` | `55dd34a3a73a` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv` | `cea4c79f9fde6aaa4a781d38e90eaaf8fe7ad03c94350bbfc3eb625230f31381` | `cea4c79f9fde` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_raw_v2o.csv` | `c8d6588d8a1ce884f3550a19c4433b2ee7784e7fda07b8842b3e7072efdadea8` | `c8d6588d8a1c` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_detector_contrasts_v2o.csv` | `2ce3f91dec1800aeb9f23a889d306b397976cc8b75259863d9de2731dd9cb95f` | `2ce3f91dec18` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2o.csv` | `0ad182ba1ef976165cdb29f1184869e7f0e5d87af21d2b2386b952561e670ee5` | `0ad182ba1ef9` |
| `reports/r4_evaluation/exploratory_detrending/r4_detrending_control_far_v2o.csv` | `320535f2edf5b19edee1ef490cec3c5cedd91f1f74a9f720d9e9f48f17be4d98` | `320535f2edf5` |
| `reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv` | `d5c53bc47926d53c66c788c0d6272906980e160a7d393d6968fb886641260584` | `d5c53bc47926` |
| `reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv` | `1e41617abf1ff0fccd8a81de183578bce19c44f57b29eb53ccac322c2bd2fa25` | `1e41617abf1f` |
| `reports/paper_inputs/tables_v2/ml_b_r4_contrasts_v2p.csv` | `bb05ce255f702a77ad98b38b5b65c21e5d99ba78dbc309c326fb2a4a47db14b1` | `bb05ce255f70` |
| `reports/paper_inputs/tables_v2/ml_b_reranking_vs_frontend_v2p.csv` | `24809808c2017d6202e49227141bb3dae38b9dd8a1ed6d4ed2f914da47414ab0` | `24809808c201` |
| `reports/paper_inputs/tables_v2/ml_b_per_seed_variability_v2p.csv` | `0a5adbaaa8505210038f7af480057e777f657249579f4f2af9f0f74426604991` | `0a5adbaaa850` |
| `reports/paper_inputs/tables_v2/ml_b_r4_control_far_v2p.csv` | `bf6690779f1f93121cfa21465e824929c4aac2ddff64f73330d92eedb37b7d1d` | `bf6690779f1f` |
| `reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv` | `635ba9ba004f7b5c300c23f4c02ab378b94aecced50a9b54bb3dc2a0908b8c2f` | `635ba9ba004f` |
| `protocols/R4_Protocol.md` | `1dc2caae803156ede3d938539f3d8f0316c2afc849f4b7640bedbb38c2da4467` | `1dc2caae8031` |
| `protocols/Metrics_Definitions.md` | `62a8dc4eb3f730ee45571c06db7c1bfe28996f06f882a11a3eb387076cbde79c` | `62a8dc4eb3f7` |
| `protocols/Statistical_Analysis_Plan.md` | `61ad844505cd416452902432f5fd0d19ef5d3ff90167c3c5d679424a2beeae23` | `61ad844505cd` |
| `README.md` | `75d8e9211b5f3e9c3ceb463b55105a69394af546da1a1070e94e3e806aefa522` | `75d8e9211b5f` |
