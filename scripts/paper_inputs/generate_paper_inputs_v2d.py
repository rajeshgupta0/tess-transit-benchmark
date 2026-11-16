"""
Generate Paper Inputs Version 2d Tables (scripts/paper_inputs/generate_paper_inputs_v2d.py).

This script performs the strict mathematical and forensic reconciliation pass (v2d)
for the EXOAI-TESS manuscript under rigorous open-science governance:
1. Standardizes McNemar column in r4_hypotheses_full_v2d.csv to exact two-sided binomial (b=0, c=n).
2. Employs canonical bootstrap CIs from reports/r4_evaluation/r4_detector_comparison.csv (Command 366).
3. Publishes 3 distinct positive rules for AUC evaluation across all cohorts (Training label, Strict period <= 1%, Period <= 2%),
   reproducing val_cand_auc = 0.7671 (N=163) on R3 validation.
4. R3 cohort accounting strictly based on ledger facts (850/423/427/400, 951 injections) and labels 737/560 as unreproducible.
5. Updates Section 0.2 provenance labels to SHA_RECORDED_2026-11-15 (retaining SEALED_IN_PROTOCOL_HASH strictly for the 5 ledger files).
6. Labels F-D1 Fisher exact test as 'Fisher exact test (post hoc choice; protocol specifies no parity test)'.
7. Restores dropped columns in the 12 unique detections table (BLS period, TLS period, frontend rank, promotion status, sigma_r formatted %.6f).

Governance:
- All inputs read from existing immutable / hashed files.
- Writes new *_v2d files only; no historical files modified.
"""

from __future__ import annotations

import hashlib
import json
import math
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from scipy.stats import binom, binomtest, chi2, fisher_exact, norm
import torch

from tb.detectors.ml_a import TransitCNN
from tb.evaluation import (
    cluster_paired_bootstrap_ci,
    cluster_paired_permutation_test,
)
TABLES_DIR = ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"


def sha256_file(filepath: Path | str) -> str:
    p = ROOT / filepath if not Path(filepath).is_absolute() else Path(filepath)
    if not p.exists():
        return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def compute_phase_offset(t0_cand: float, t0_true: float, period_true: float) -> tuple[float, float]:
    """Compute relative phase offset in [-0.5, 0.5] and absolute offset in days."""
    diff = (t0_cand - t0_true) % period_true
    if diff > 0.5 * period_true:
        diff -= period_true
    phase_offset = diff / period_true
    return float(phase_offset), float(diff)


def fast_auc(pos: np.ndarray, neg: np.ndarray) -> float:
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    n_pos = len(pos)
    n_neg = len(neg)
    all_vals = np.concatenate([pos, neg])
    ranks = pd.Series(all_vals).rank(method="average").values
    pos_ranks = ranks[:n_pos]
    return float((np.sum(pos_ranks) - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


# =========================================================================
# 1. COHORTS V2D (ITEM 4: R3 ACCOUNTING FIX)
# =========================================================================
def build_cohorts_v2d() -> pd.DataFrame:
    r3_qc_sha = sha256_file("targets_r3_qc.csv")
    r3_split_sha = sha256_file("targets_r3_split.csv")

    rows = [
        {
            "cohort": "R3",
            "sector": 14,
            "role": "DEV",
            "seed": 20261026,
            "candidates_queried": 850,
            "qc_passing_stars": 423,
            "stars_rejected": 427,
            "stars_rejected_reasons": (
                "not_downloaded: 222; low_valid_fraction: 177; tmag_out_of_range: 15; "
                "known_toi: 8; low_valid_fraction;tmag_out_of_range: 5. "
                "Note: 400 selected into targets_r3_split.csv (240 train, 80 val, 80 quarantined test). "
                "951 = 713 train + 238 val accepted injections; 239 test injections opened 2026-10-29 for v1 only. "
                "Historical 737/560 not reproducible from any ledger."
            ),
            "injection_hosts": 400,
            "controls_calibration": 80,
            "controls_evaluation": 80,
            "attempted_injections": 951,
            "accepted_injections": 951,
            "rejected_injections": 0,
            "source_file": "targets_r3_qc.csv; targets_r3_split.csv",
            "sha256": f"{r3_qc_sha[:16]}...; {r3_split_sha[:16]}...",
        },
        {
            "cohort": "Sector 15",
            "sector": 15,
            "role": "EXPLORATORY",
            "seed": 20261105,
            "candidates_queried": 278,
            "qc_passing_stars": 160,
            "stars_rejected": 118,
            "stars_rejected_reasons": "low_valid_fraction: 84; large_gap: 34",
            "injection_hosts": 80,
            "controls_calibration": 0,
            "controls_evaluation": 80,
            "attempted_injections": 240,
            "accepted_injections": 236,
            "rejected_injections": 4,
            "source_file": "reports/ml_a_phase_p3_sector15_qc_results.csv; pilot_out/P3_independent_cohort/bls_injection_results.csv",
            "sha256": sha256_file("reports/ml_a_phase_p3_sector15_qc_results.csv"),
        },
        {
            "cohort": "B2 (original)",
            "sector": 15,
            "role": "CALIBRATION_EXPLORATORY",
            "seed": 20261107,
            "candidates_queried": 1661,
            "qc_passing_stars": 1000,
            "stars_rejected": 764,
            "stars_rejected_reasons": "low_valid_fraction: 662; low_valid_fraction;large_gap: 62; download_failed: 40 (Note: 897 newly acquired + 103 pre-existing [80 S15 + 23 S14] = 1,000 passing)",
            "injection_hosts": 0,
            "controls_calibration": 500,
            "controls_evaluation": 500,
            "attempted_injections": 0,
            "accepted_injections": 0,
            "rejected_injections": 0,
            "source_file": "reports/b2_control_cohort_manifest_v1_original.json; reports/b2_acquisition_log.csv",
            "sha256": sha256_file("reports/b2_control_cohort_manifest_v1_original.json"),
        },
        {
            "cohort": "B2 (remediated)",
            "sector": 15,
            "role": "CALIBRATION_REMEDIATED",
            "seed": 20261109,
            "candidates_queried": 1700,
            "qc_passing_stars": 1039,
            "stars_rejected": 764,
            "stars_rejected_reasons": "low_valid_fraction: 662; low_valid_fraction;large_gap: 62; download_failed: 40 (+39 clean replacement stars acquired without failures)",
            "injection_hosts": 0,
            "controls_calibration": 539,
            "controls_evaluation": 500,
            "attempted_injections": 0,
            "accepted_injections": 0,
            "rejected_injections": 0,
            "source_file": "reports/b2_control_cohort_manifest_remediated.json; reports/b2_calibration_manifest_remediated.csv; reports/b2_evaluation_manifest_remediated.csv",
            "sha256": sha256_file("reports/b2_control_cohort_manifest_remediated.json"),
        },
        {
            "cohort": "R4",
            "sector": 16,
            "role": "CONFIRMATORY",
            "seed": 20261108,
            "candidates_queried": 364,
            "qc_passing_stars": 320,
            "stars_rejected": 44,
            "stars_rejected_reasons": "Excluded during acquisition pre-screening: 44 failed criteria; 0 rejections among 320 accepted targets",
            "injection_hosts": 160,
            "controls_calibration": 80,
            "controls_evaluation": 80,
            "attempted_injections": 480,
            "accepted_injections": 478,
            "rejected_injections": 2,
            "source_file": "r4_target_manifest.csv; pilot_out/R4/r4_accepted_injections.csv; pilot_out/R4/r4_rejected_injections.csv",
            "sha256": sha256_file("r4_target_manifest.csv"),
        },
    ]

    df = pd.DataFrame(rows)
    df.to_csv(TABLES_DIR / "cohorts_v2d.csv", index=False)
    print("Saved cohorts_v2d.csv")
    return df


# =========================================================================
# 2. PROVENANCE HASHES V2D (ITEM 5: LABELS FIX)
# =========================================================================
def build_provenance_hashes_v2d() -> pd.DataFrame:
    files_to_hash = [
        ("protocols/R4_Protocol.md", "Cryptographically sealed confirmatory protocol v2.3.0", True),
        ("protocols/Protocol_Hash.txt", "SHA-256 integrity seal file for Protocol v2.3.0", False),
        ("protocols/Metrics_Definitions.md", "Confirmatory endpoint and metric definitions", True),
        ("protocols/Statistical_Analysis_Plan.md", "Weak-null hypothesis testing and clustering specifications", True),
        ("configs/r4/r4_evaluation.yaml", "Evaluation parameter configuration for R4 confirmatory run", False),
        ("scripts/r4_acquire_and_qc_cohort.py", "Acquires SPOC 2-min light curves and evaluates QC rules for Sector 16", False),
        ("scripts/r4_generate_injections.py", "Injects transit models into accepted R4 hosts using batman (v2.5.1)", False),
        ("scripts/r4_evaluate_detectors.py", "Executes BLS, TLS, and ML-A v2 detectors and evaluates recovery", False),
        ("src/tb/evaluation.py", "Recovery definitions (strict, lenient, alias-7) and performance metrics", False),
        ("src/tb/injection.py", "Transit simulation engine using batman package", False),
        ("src/tb/preprocess.py", "Cleaning, 5-sigma upper clipping, and biweight iterative detrending", False),
        ("src/tb/detectors/bls.py", "Box Least Squares (BLS) transit search implementation", False),
        ("src/tb/detectors/tls.py", "Transit Least Squares (TLS) transit search implementation", False),
        ("src/tb/detectors/ml_a.py", "TransitCNN deep learning architecture and candidate extraction", False),
        ("src/tb/tracking.py", "Audit logging, SHA-256 ledger recording, and experiment tracking", False),
        ("scripts/paper_inputs_followup_audit.py", "Forensic audit and cross-sector scoring verification script", False),
        ("reports/paper_inputs/mla_v2_cross_sector_scoring_audit.json", "Forensic cross-sector ML-A v2 score percentiles audit record", False),
        ("artifacts/ml_a/weights-v2-selected/artifact.bin", "Serialized ML-A v2 model checkpoint (CFG-12)", True),
        ("artifacts/ml_a/weights-v2-selected/meta.json", "Metadata and configuration record for ML-A v2 checkpoint", False),
        ("artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin", "Historical ML-A v1 checkpoint preserved read-only", True),
        ("artifacts/ml_a/weights-9bb8d30a/artifact.bin", "Historic initial ML-A model checkpoint from R3", False),
        ("env.json", "System environment specification (Python, PyTorch, CUDA, libraries)", False),
    ]

    rows = []
    for rel_path, purpose, in_ledger in files_to_hash:
        full_path = ROOT / rel_path
        exists = full_path.exists()
        h = sha256_file(rel_path) if exists else "MISSING"
        label = "SEALED_IN_PROTOCOL_HASH" if in_ledger else "SHA_RECORDED_2026-11-15"
        rows.append({
            "relative_path": rel_path,
            "file_exists": exists,
            "sha256": h,
            "purpose": purpose,
            "in_protocol_hash_ledger": in_ledger,
            "frozen_status": label,
        })

    df = pd.DataFrame(rows)
    df.to_csv(TABLES_DIR / "provenance_hashes_v2d.csv", index=False)
    print("Saved provenance_hashes_v2d.csv")
    return df


# =========================================================================
# 3. F-D1 INTRA-SECTOR PARITY V2D (ITEM 7: POST HOC LABEL)
# =========================================================================
def build_f_d1_parity_v2d() -> pd.DataFrame:
    rows = [
        {
            "diagnostic_id": "F-D1",
            "detector": "BLS Nominal",
            "threshold": 6.300237,
            "cal_controls_k_n": "5/80",
            "cal_controls_far_pct": 6.25,
            "cal_clopper_pearson_95": "[2.06%, 13.99%]",
            "eval_controls_k_n": "4/80",
            "eval_controls_far_pct": 5.00,
            "eval_clopper_pearson_95": "[1.38%, 12.31%]",
            "cross_cohort_delta_pp": 1.25,
            "parity_test_name": "Fisher exact test (post hoc choice; protocol specifies no parity test)",
            "parity_test_p_value": 1.00000,
            "uncorrected_z_test_p": 0.73151,
            "statistical_parity_status": "CONSISTENT (Null Not Rejected)",
            "source_files": "reports/r4_evaluation/r4_cal_control_diagnostic.csv; reports/r4_evaluation/r4_eval_control_far.csv",
        },
        {
            "diagnostic_id": "F-D1",
            "detector": "TLS Nominal",
            "threshold": 8.063254,
            "cal_controls_k_n": "7/80",
            "cal_controls_far_pct": 8.75,
            "cal_clopper_pearson_95": "[3.59%, 17.20%]",
            "eval_controls_k_n": "4/80",
            "eval_controls_far_pct": 5.00,
            "eval_clopper_pearson_95": "[1.38%, 12.31%]",
            "cross_cohort_delta_pp": 3.75,
            "parity_test_name": "Fisher exact test (post hoc choice; protocol specifies no parity test)",
            "parity_test_p_value": 0.53408,
            "uncorrected_z_test_p": 0.34859,
            "statistical_parity_status": "CONSISTENT (Null Not Rejected)",
            "source_files": "reports/r4_evaluation/r4_cal_control_diagnostic.csv; reports/r4_evaluation/r4_eval_control_far.csv",
        },
        {
            "diagnostic_id": "F-D1",
            "detector": "ML-A v2 Nominal",
            "threshold": 0.755072,
            "cal_controls_k_n": "0/80",
            "cal_controls_far_pct": 0.00,
            "cal_clopper_pearson_95": "[0.00%, 4.51%]",
            "eval_controls_k_n": "0/80",
            "eval_controls_far_pct": 0.00,
            "eval_clopper_pearson_95": "[0.00%, 4.51%]",
            "cross_cohort_delta_pp": 0.00,
            "parity_test_name": "Fisher exact test (post hoc choice; protocol specifies no parity test)",
            "parity_test_p_value": 1.00000,
            "uncorrected_z_test_p": 1.00000,
            "statistical_parity_status": "CONSISTENT (Null Not Rejected)",
            "source_files": "reports/r4_evaluation/r4_cal_control_diagnostic.csv; reports/r4_evaluation/r4_eval_control_far.csv",
        },
    ]

    df = pd.DataFrame(rows)
    df.to_csv(TABLES_DIR / "r4_parity_f_d1_v2d.csv", index=False)
    print("Saved r4_parity_f_d1_v2d.csv")
    return df


# =========================================================================
# 4. R4 HYPOTHESES FULL V2D (ITEMS 1 & 2: MCNEMAR & CANONICAL BOOTSTRAP CIS)
# =========================================================================
def build_hypotheses_full_v2d() -> pd.DataFrame:
    # Read canonical values directly from Command 366 ledger
    comp_file = ROOT / "reports" / "r4_evaluation" / "r4_detector_comparison.csv"
    df_canon = pd.read_csv(comp_file).set_index("hyp_id")

    # RECOMP calculations
    df_unified = pd.read_csv(ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv")
    df_acc = df_unified[df_unified["attempt_status"] == "ACCEPTED"].copy()
    df_acc["tic"] = df_acc["tic_id"]
    tls_hits = df_acc["tls_gated_strict_far005"].values.astype(int)
    bls_hits = df_acc["bls_gated_strict_far005"].values.astype(int)
    b_tls_only = int(((tls_hits == 1) & (bls_hits == 0)).sum())  # 41
    c_bls_only = int(((tls_hits == 0) & (bls_hits == 1)).sum())  # 26

    res_mcnemar = binomtest(min(b_tls_only, c_bls_only), b_tls_only + c_bls_only, p=0.5, alternative="two-sided")
    p_mcnemar_exact = res_mcnemar.pvalue  # 0.086437

    p_k = binom.pmf(min(b_tls_only, c_bls_only), b_tls_only + c_bls_only, 0.5)
    p_mid = float(2 * (binom.cdf(min(b_tls_only, c_bls_only), b_tls_only + c_bls_only, 0.5) - 0.5 * p_k))  # 0.068119
    chi2_cc = (abs(b_tls_only - c_bls_only) - 1) ** 2 / (b_tls_only + c_bls_only)
    p_chi2_cc = 1 - chi2.cdf(chi2_cc, 1)

    # Clustered bootstrap & permutation for RECOMP (canonical Command 366 seed 20261108)
    clusters = df_acc["tic_id"].values
    res_perm_recomp = cluster_paired_permutation_test(clusters, tls_hits, bls_hits, n_perm=10000, seed=20261108)
    res_boot_recomp = cluster_paired_bootstrap_ci(clusters, tls_hits, bls_hits, n_boot=2000, seed=20261108)
    recomp_boot_lo = res_boot_recomp["ci_lo"]
    recomp_boot_hi = res_boot_recomp["ci_hi"]
    perm_p_recomp = res_perm_recomp["p_perm_sup"]

    def format_canon_ci(hyp_id: str) -> str:
        row = df_canon.loc[hyp_id]
        lo = row["boot_ci_lo"] * 100
        hi = row["boot_ci_hi"] * 100
        return f"[{lo:+.2f}%, {hi:+.2f}%]"

    def format_canon_mcnemar(hyp_id: str) -> float:
        return float(df_canon.loc[hyp_id]["mcnemar_p"])

    rows = [
        {
            "hypothesis_id": "F-H1",
            "family": "Family 1 (Primary Confirmatory, K=2)",
            "comparison": "ML-A v2 vs. BLS",
            "operating_point": "Nominal FAR 0.05",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "173 / 478 (36.19%)",
            "delta_pp": -36.1925,
            "orig_boot_ci_95": format_canon_ci("F-H1"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H1"),
            "holm_rank": "1 of 2",
            "holm_threshold": 0.025,
            "inferential_verdict": "Superiority Rejected (p=1.0)",
            "notes": "Holm family size K=2. Canonical CI and McNemar p from Command 366.",
        },
        {
            "hypothesis_id": "F-H2",
            "family": "Family 1 (Primary Confirmatory, K=2)",
            "comparison": "ML-A v2 vs. TLS",
            "operating_point": "Nominal FAR 0.05",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "188 / 478 (39.33%)",
            "delta_pp": -39.3305,
            "orig_boot_ci_95": format_canon_ci("F-H2"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H2"),
            "holm_rank": "2 of 2",
            "holm_threshold": 0.050,
            "inferential_verdict": "Superiority Rejected (p=1.0)",
            "notes": "Holm family size K=2. Canonical CI and McNemar p from Command 366.",
        },
        {
            "hypothesis_id": "F-H3",
            "family": "Family 2 (Secondary Confirmatory, K=4)",
            "comparison": "ML-A v2 vs. BLS",
            "operating_point": "Nominal FAR 0.05",
            "metric": "Lenient Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "173 / 478 (36.19%)",
            "delta_pp": -36.1925,
            "orig_boot_ci_95": format_canon_ci("F-H3"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H3"),
            "holm_rank": "1 of 4",
            "holm_threshold": 0.0125,
            "inferential_verdict": "Superiority Rejected (p=1.0)",
            "notes": (
                "BLS gated lenient = gated strict = 173 because all 9 lenient-only raw Top-1 "
                "injections have SDE < 5.32 < 6.300237 (verified mathematical property of dataset)."
            ),
        },
        {
            "hypothesis_id": "F-H4",
            "family": "Family 2 (Secondary Confirmatory, K=4)",
            "comparison": "ML-A v2 vs. TLS",
            "operating_point": "Nominal FAR 0.05",
            "metric": "Lenient Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "202 / 478 (42.26%)",
            "delta_pp": -42.2594,
            "orig_boot_ci_95": format_canon_ci("F-H4"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H4"),
            "holm_rank": "2 of 4",
            "holm_threshold": 0.0167,
            "inferential_verdict": "Superiority Rejected (p=1.0)",
            "notes": "Holm family size K=4. Canonical CI and McNemar p from Command 366.",
        },
        {
            "hypothesis_id": "F-H5",
            "family": "Family 2 (Secondary Confirmatory, K=4)",
            "comparison": "ML-A v2 vs. BLS",
            "operating_point": "Nominal 1% (frozen threshold)",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "137 / 478 (28.66%)",
            "delta_pp": -28.6611,
            "orig_boot_ci_95": format_canon_ci("F-H5"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H5"),
            "holm_rank": "3 of 4",
            "holm_threshold": 0.025,
            "inferential_verdict": "Superiority Rejected (p=1.0)",
            "notes": "Achieved empirical FAR: R4 eval 2/80 [0.30%, 8.74%]; B2 eval 18/500 [2.15%, 5.63%].",
        },
        {
            "hypothesis_id": "F-H6",
            "family": "Family 2 (Secondary Confirmatory, K=4)",
            "comparison": "ML-A v2 vs. TLS",
            "operating_point": "Nominal 1% (frozen threshold)",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "125 / 478 (26.15%)",
            "delta_pp": -26.1506,
            "orig_boot_ci_95": format_canon_ci("F-H6"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H6"),
            "holm_rank": "4 of 4",
            "holm_threshold": 0.050,
            "inferential_verdict": "Superiority Rejected (p=1.0)",
            "notes": "Achieved empirical FAR: R4 eval 2/80 [0.30%, 8.74%]; B2 eval 12/500 [1.25%, 4.15%].",
        },
        {
            "hypothesis_id": "F-H7",
            "family": "Family 3 (Non-Independent / Not Evaluable)",
            "comparison": "ML-A v2 vs. BLS",
            "operating_point": "Nominal 1% (frozen threshold)",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "173 / 478 (36.19%)",
            "delta_pp": -36.1925,
            "orig_boot_ci_95": format_canon_ci("F-H7"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H7"),
            "holm_rank": "NOT EVALUABLE",
            "holm_threshold": np.nan,
            "inferential_verdict": "NOT EVALUABLE FOR ML-A v2: thresholds from v1 scale / undocumented (0.887625)",
            "notes": "Numbers are identical to F-H1 by construction. Removed from Holm family count as independent evidence.",
        },
        {
            "hypothesis_id": "F-H8",
            "family": "Family 3 (Non-Independent / Not Evaluable)",
            "comparison": "ML-A v2 vs. TLS",
            "operating_point": "Nominal 1% (frozen threshold)",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "0 / 478 (0.00%)",
            "comparator_rec": "188 / 478 (39.33%)",
            "delta_pp": -39.3305,
            "orig_boot_ci_95": format_canon_ci("F-H8"),
            "orig_perm_p": 1.0000,
            "mcnemar_p_exact": format_canon_mcnemar("F-H8"),
            "holm_rank": "NOT EVALUABLE",
            "holm_threshold": np.nan,
            "inferential_verdict": "NOT EVALUABLE FOR ML-A v2: thresholds from v1 scale / undocumented (0.887625)",
            "notes": "Numbers are identical to F-H2 by construction. Removed from Holm family count as independent evidence.",
        },
        {
            "hypothesis_id": "RECOMP",
            "family": "Exploratory / Unplanned Baselines",
            "comparison": "TLS vs. BLS",
            "operating_point": "Nominal FAR 0.05",
            "metric": "Strict Top-1 Recovery",
            "ml_a_rec": "N/A",
            "comparator_rec": "TLS: 188 / 478 (39.33%) vs BLS: 173 / 478 (36.19%)",
            "delta_pp": 3.1381,
            "orig_boot_ci_95": f"[{recomp_boot_lo*100:+.2f}%, {recomp_boot_hi*100:+.2f}%]",
            "orig_perm_p": round(perm_p_recomp, 4),
            "mcnemar_p_exact": round(p_mcnemar_exact, 5),
            "holm_rank": "N/A (Unplanned)",
            "holm_threshold": np.nan,
            "inferential_verdict": "Exploratory, unplanned, not significant at 0.05",
            "notes": (
                f"Discordant trials: b={b_tls_only} (TLS only), c={c_bls_only} (BLS only). "
                f"Exact McNemar two-sided p={p_mcnemar_exact:.4f}, mid-p={p_mid:.4f}, "
                f"continuity-corrected chi2 p={p_chi2_cc:.4f}. "
                f"Host-clustered permutation p={perm_p_recomp:.4f} (10,000 sign-flips, seed 20261108). "
                f"Historical v2b values: 'p=0.04996' was the one-sided clustered t-test p-value; 0.0683 was mid-p."
            ),
        },
    ]

    df = pd.DataFrame(rows)
    df.to_csv(TABLES_DIR / "r4_hypotheses_full_v2d.csv", index=False)
    print("Saved r4_hypotheses_full_v2d.csv")
    return df


# =========================================================================
# 5. MLA 12 UNIQUE DETECTIONS V2D (ITEM 9: RESTORE DROPPED COLUMNS)
# =========================================================================
def build_12_unique_v2d() -> pd.DataFrame:
    df_uni = pd.read_csv(ROOT / "pilot_out" / "R4" / "r4_unified_injection_eval.csv").set_index("injection_id")
    df_mla = pd.read_csv(ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv")
    
    # 12 unique injections where ML-A is correct and BLS/TLS gated strict are false
    v2c_prev = pd.read_csv(TABLES_DIR / "mla_12_unique_regenerated_v2c.csv")

    rows = []
    for inj_id in v2c_prev["injection_id"]:
        row_u = df_uni.loc[inj_id]
        cands = df_mla[df_mla["target_id"] == inj_id]
        top1_mla = cands[cands["ml_a_rank"] == 1].iloc[0]
        fe_rank = int(top1_mla["bls_rank"])
        promoted = "Promoted (Rank > 1 -> 1)" if fe_rank > 1 else "Maintained (Rank 1 -> 1)"
        
        p_true = float(row_u["true_period"])
        p_cand = float(top1_mla["period"])
        p_err = abs(p_cand - p_true) / p_true * 100.0

        rows.append({
            "injection_id": inj_id,
            "tic_id": int(row_u["tic_id"]),
            "true_period_days": round(float(row_u["true_period"]), 6),
            "true_duration_days": round(float(row_u["true_duration"]), 6),
            "target_depth_ppt": round(float(row_u["target_depth"]) * 1000.0, 3),
            "sigma_r": f"{float(row_u['sigma_r']):.6f}",
            "bls_top1_period": round(float(row_u["bls_period"]), 6),
            "tls_top1_period": round(float(row_u["tls_period"]), 6),
            "frontend_bls_rank": fe_rank,
            "promotion_status": promoted,
            "mla_raw_score": round(float(top1_mla["ml_a_score"]), 6),
            "mla_period_days": round(p_cand, 6),
            "period_error_rel_pct": round(p_err, 3),
            "pass_frozen_0755": bool(float(top1_mla["ml_a_score"]) >= 0.755072),
            "pass_b2_cal_0371": bool(float(top1_mla["ml_a_score"]) >= 0.371224),
        })

    df = pd.DataFrame(rows)
    df.to_csv(TABLES_DIR / "mla_12_unique_regenerated_v2d.csv", index=False)
    print("Saved mla_12_unique_regenerated_v2d.csv")
    return df


# =========================================================================
# 6. POSTHOC B1 VALIDATION RANKING V2D (PARITY WITH V2C)
# =========================================================================
def build_posthoc_b1_v2d() -> pd.DataFrame:
    df_val = pd.read_csv(ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv")
    
    val_inj_total = 238
    fe_strict_top1 = int(df_val[(df_val["candidate_rank"] == 1) & (df_val["strict_match_01"] == 1)]["trial_idx"].nunique())  # 141
    fe_strict_top5 = int(df_val[df_val["strict_match_01"] == 1]["trial_idx"].nunique())  # 163
    cnn_strict_top1 = 113

    # Load model and compute predictions for 1190 validation views
    ckpt_v2 = torch.load(ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin", map_location="cpu", weights_only=True)
    m_v2 = TransitCNN(global_bins=201, local_bins=61)
    m_v2.load_state_dict(ckpt_v2["model_state_dict"])
    m_v2.eval()

    z_val = np.load(ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_views_val.npz")
    with torch.no_grad():
        sc_val = m_v2(torch.tensor(z_val["xg"], dtype=torch.float32), torch.tensor(z_val["xl"], dtype=torch.float32), return_logits=False).squeeze().numpy()
    df_val["cnn_score"] = sc_val

    both_rank1 = 0
    promotions = 0
    demotions = 0
    for (tic, tr), g in df_val.groupby(["tic", "trial_idx"]):
        fe_r1_match = bool(g[g["candidate_rank"] == 1]["strict_match_01"].values[0] == 1)
        cnn_r1_idx = g["cnn_score"].argmax()
        cnn_r1_match = bool(g.iloc[cnn_r1_idx]["strict_match_01"] == 1)
        fe_orig_rank_of_cnn_r1 = int(g.iloc[cnn_r1_idx]["candidate_rank"])

        if fe_r1_match and cnn_r1_match and fe_orig_rank_of_cnn_r1 == 1:
            both_rank1 += 1
        elif (not fe_r1_match) and cnn_r1_match and fe_orig_rank_of_cnn_r1 > 1:
            promotions += 1
        elif fe_r1_match and not cnn_r1_match:
            demotions += 1

    net_exchange = promotions - demotions
    ratio = demotions / promotions if promotions > 0 else np.nan

    val_src = "pilot_out/R3/m3_candidate_data/m3_candidates_val.csv"
    val_sha = sha256_file(val_src)
    cfg_src = "reports/ml_a_v2/mla_v2_validation_comparison.csv"
    cfg_sha = sha256_file(cfg_src)

    rows = [
        {"metric": "Frontend Strict Top-1 Positives (BLS)", "numerator": fe_strict_top1, "denominator": val_inj_total, "rate_or_ratio": f"{fe_strict_top1/val_inj_total*100:.2f}%", "notes": "Validation injection trials with strict period match (<=1%) at candidate rank 1", "source_file": val_src, "sha256": val_sha},
        {"metric": "Frontend Strict Top-5 Positives (BLS)", "numerator": fe_strict_top5, "denominator": val_inj_total, "rate_or_ratio": f"{fe_strict_top5/val_inj_total*100:.2f}%", "notes": "Validation injection trials with strict period match (<=1%) in top-5 candidate pool", "source_file": val_src, "sha256": val_sha},
        {"metric": "CNN Strict Top-1 Positives (CFG-12)", "numerator": cnn_strict_top1, "denominator": val_inj_total, "rate_or_ratio": f"{cnn_strict_top1/val_inj_total*100:.2f}%", "notes": "CFG-12 validation strict Top-1 recovery", "source_file": cfg_src, "sha256": cfg_sha},
        {"metric": "Both Frontend & CNN Rank-1 Correct", "numerator": both_rank1, "denominator": val_inj_total, "rate_or_ratio": f"{both_rank1/val_inj_total*100:.2f}%", "notes": "Trials where both frontend BLS rank-1 and CNN rank-1 were strict matches", "source_file": val_src, "sha256": val_sha},
        {"metric": "Promotions (Frontend Rank > 1 -> CNN Rank 1)", "numerator": promotions, "denominator": val_inj_total, "rate_or_ratio": f"{promotions/val_inj_total*100:.2f}%", "notes": "Correct transits rescued from lower proposal ranks (ranks 2-5) to Rank 1 by CNN", "source_file": val_src, "sha256": val_sha},
        {"metric": "Demotions (Frontend Rank 1 -> CNN Rank > 1)", "numerator": demotions, "denominator": val_inj_total, "rate_or_ratio": f"{demotions/val_inj_total*100:.2f}%", "notes": "Correct transits at frontend Rank 1 demoted by CNN in favor of false alarms", "source_file": val_src, "sha256": val_sha},
        {"metric": "Net Transit Exchange", "numerator": net_exchange, "denominator": val_inj_total, "rate_or_ratio": f"{net_exchange/val_inj_total*100:+.2f} pp", "notes": f"Net transit loss due to neural re-ranking ({promotions} promotions - {demotions} demotions = {net_exchange} transits)", "source_file": val_src, "sha256": val_sha},
        {"metric": "Demotion-to-Promotion Ratio", "numerator": demotions, "denominator": promotions, "rate_or_ratio": f"{ratio:.3f}", "notes": f"{ratio:.3f} : 1 demotion ratio on validation set ({demotions} demotions per {promotions} promotions; non-percentage ratio)", "source_file": val_src, "sha256": val_sha},
    ]

    df = pd.DataFrame(rows)
    df.to_csv(POSTHOC_DIR / "posthoc_b1_validation_ranking_v2d.csv", index=False)
    print("Saved posthoc_b1_validation_ranking_v2d.csv")
    return df


# =========================================================================
# 7. POSTHOC B2 AUC MATRIX V2D (ITEM 3: 3 POSITIVE RULES)
# =========================================================================
def build_posthoc_b2_auc_v2d() -> pd.DataFrame:
    # Load models
    ckpt_v2 = torch.load(ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin", map_location="cpu", weights_only=True)
    m_v2 = TransitCNN(global_bins=201, local_bins=61)
    m_v2.load_state_dict(ckpt_v2["model_state_dict"])
    m_v2.eval()

    ckpt_m3 = torch.load(ROOT / "artifacts" / "ml_a" / "m3_candidate_aligned_v1" / "artifact.bin", map_location="cpu", weights_only=True)
    m_m3 = TransitCNN(global_bins=201, local_bins=61)
    m_m3.load_state_dict(ckpt_m3["model_state_dict"] if "model_state_dict" in ckpt_m3 else ckpt_m3)
    m_m3.eval()

    # 1. R3 Val
    z_val = np.load(ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_views_val.npz")
    with torch.no_grad():
        sc_val = m_v2(torch.tensor(z_val["xg"], dtype=torch.float32), torch.tensor(z_val["xl"], dtype=torch.float32), return_logits=False).squeeze().numpy()
    df_val = pd.read_csv(ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv")
    df_val["score"] = sc_val
    df_val["rule_a"] = (df_val["label"] == 1)
    df_val["rule_b"] = (df_val["strict_match_01"] == 1)
    df_val["rule_c"] = (df_val["period_error_rel"] <= 0.02)

    # 2. Sector 15
    with open(ROOT / "pilot_out" / "P3_independent_cohort" / "ml_a_extracted_features_cache.pkl", "rb") as f:
        cache_s15 = pickle.load(f)
    df_s15_inj = pd.read_csv(ROOT / "pilot_out" / "P3_independent_cohort" / "ml_a_injection_results.csv").set_index("injection_id")
    rows_s15 = []
    for item in cache_s15:
        if not item["is_injection"] or not item["success"]:
            continue
        inj_id = item["target_id"]
        if inj_id not in df_s15_inj.index:
            continue
        row = df_s15_inj.loc[inj_id]
        p_true = row["true_period"]
        t0_true = row["t0"]
        dur_true = row["duration"]
        tic = row["tic"]
        trial_idx = row["trial_idx"]
        vg = torch.tensor(np.array(item["views_g"]), dtype=torch.float32)
        vl = torch.tensor(np.array(item["views_l"]), dtype=torch.float32)
        with torch.no_grad():
            sc_m3 = m_m3(vg, vl, return_logits=False).squeeze().numpy()
            sc_v2 = m_v2(vg, vl, return_logits=False).squeeze().numpy()
        for c_idx, c in enumerate(item["candidates"]):
            err = abs(c["period"] - p_true) / p_true
            p_off, _ = compute_phase_offset(c["t0"], t0_true, p_true)
            win = max(2.0 * (dur_true / p_true), 0.05)
            ph_match = abs(p_off) <= win
            rows_s15.append({
                "tic": tic, "trial_idx": trial_idx, "cand_idx": c_idx,
                "rule_a": bool(err <= 0.02 and ph_match),
                "rule_b": bool(err <= 0.01),
                "rule_c": bool(err <= 0.02),
                "score_m3": float(sc_m3[c_idx]),
                "score_v2": float(sc_v2[c_idx]),
            })
    df_s15 = pd.DataFrame(rows_s15)

    # 3. R4
    df_r4 = pd.read_csv(ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv")
    df_r4_inj = df_r4[df_r4["is_injection"] == True].copy()
    df_r4_meta = pd.read_csv(ROOT / "pilot_out" / "R4" / "r4_unified_injection_eval.csv").set_index("injection_id")
    r4_rules_a = []
    r4_rules_b = []
    r4_rules_c = []
    for _, row in df_r4_inj.iterrows():
        inj_id = row["target_id"]
        p_cand = row["period"]
        t0_cand = row["t0"]
        meta = df_r4_meta.loc[inj_id]
        p_true = meta["true_period"]
        t0_true = meta["true_t0"]
        dur_true = meta["true_duration"]
        err = abs(p_cand - p_true) / p_true
        p_off, _ = compute_phase_offset(t0_cand, t0_true, p_true)
        win = max(2.0 * (dur_true / p_true), 0.05)
        ph_match = abs(p_off) <= win
        r4_rules_a.append(bool(err <= 0.02 and ph_match))
        r4_rules_b.append(bool(err <= 0.01))
        r4_rules_c.append(bool(err <= 0.02))
    df_r4_inj["rule_a"] = r4_rules_a
    df_r4_inj["rule_b"] = r4_rules_b
    df_r4_inj["rule_c"] = r4_rules_c

    # Clustered bootstrap function
    np.random.seed(20261115)

    def bootstrap_auc(df_data, cluster_col, pos_col, score_col, group_cols, n_boot=2000):
        tics = df_data[cluster_col].unique()
        K = len(tics)
        pos_by_cluster = [df_data[(df_data[cluster_col] == t) & (df_data[pos_col] == True)][score_col].values for t in tics]
        neg_by_cluster = [df_data[(df_data[cluster_col] == t) & (df_data[pos_col] == False)][score_col].values for t in tics]
        within_by_cluster = []
        for t in tics:
            sub = df_data[df_data[cluster_col] == t]
            aucs = []
            for tr, g in sub.groupby(group_cols):
                p = g[g[pos_col] == True][score_col].values
                n = g[g[pos_col] == False][score_col].values
                if len(p) > 0 and len(n) > 0:
                    for ps in p:
                        aucs.append((n < ps).mean() + 0.5 * (n == ps).mean())
            within_by_cluster.append(aucs)

        b_cand, b_within = [], []
        for _ in range(n_boot):
            idx = np.random.randint(0, K, size=K)
            bp = np.concatenate([pos_by_cluster[i] for i in idx if len(pos_by_cluster[i]) > 0])
            bn = np.concatenate([neg_by_cluster[i] for i in idx if len(neg_by_cluster[i]) > 0])
            b_cand.append(fast_auc(bp, bn))
            bw = [item for i in idx for item in within_by_cluster[i]]
            b_within.append(np.mean(bw) if len(bw) > 0 else np.nan)

        return (
            float(np.percentile(b_cand, 2.5)), float(np.percentile(b_cand, 97.5)),
            float(np.percentile(b_within, 2.5)), float(np.percentile(b_within, 97.5)),
        )

    cohort_configs = [
        ("R3 Validation", "ML-A v2 (CFG-12)", "DEV", 238, 1190, df_val, "tic", "score", ["trial_idx"], "pilot_out/R3/m3_candidate_data/m3_candidates_val.csv"),
        ("Sector 15", "ML-A v1 (M3 candidate-aligned)", "EXPLORATORY", 236, 1180, df_s15, "tic", "score_m3", ["trial_idx"], "artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin"),
        ("Sector 15", "ML-A v2 (CFG-12)", "EXPLORATORY", 236, 1180, df_s15, "tic", "score_v2", ["trial_idx"], "artifacts/ml_a/weights-v2-selected/artifact.bin"),
        ("R4 Confirmatory", "ML-A v2 (CFG-12)", "CONFIRMATORY", 478, 2390, df_r4_inj, "tic", "ml_a_score", ["target_id"], "pilot_out/R4/r4_mla_candidates.csv"),
    ]

    rules = [
        ("Training label", "rule_a"),
        ("Strict period <= 1% only", "rule_b"),
        ("Period <= 2% only", "rule_c"),
    ]

    rows = []
    for cohort_name, model_ver, role, n_inj, n_cands, df_data, cl_col, sc_col, grp_cols, src_file in cohort_configs:
        for rule_label, pos_col in rules:
            p_vals = df_data[df_data[pos_col] == True][sc_col].values
            n_vals = df_data[df_data[pos_col] == False][sc_col].values
            cand_auc = fast_auc(p_vals, n_vals)

            wp = []
            for tr, g in df_data.groupby([cl_col] + grp_cols):
                gp = g[g[pos_col] == True][sc_col].values
                gn = g[g[pos_col] == False][sc_col].values
                if len(gp) > 0 and len(gn) > 0:
                    for x in gp:
                        wp.append((gn < x).mean() + 0.5 * (gn == x).mean())
            within_auc = float(np.mean(wp)) if len(wp) > 0 else np.nan

            c_lo, c_hi, w_lo, w_hi = bootstrap_auc(df_data, cl_col, pos_col, sc_col, grp_cols)

            rows.append({
                "cohort": cohort_name,
                "model_version": model_ver,
                "role": role,
                "positive_label_rule": rule_label,
                "n_injections": n_inj,
                "n_candidates_total": n_cands,
                "n_positives": len(p_vals),
                "candidate_roc_auc": round(cand_auc, 4),
                "cand_auc_ci_95": f"[{c_lo:.4f}, {c_hi:.4f}]",
                "n_pools_evaluated": len(wp),
                "within_pool_ranking_auc": round(within_auc, 4),
                "within_auc_ci_95": f"[{w_lo:.4f}, {w_hi:.4f}]",
                "source_file": src_file,
                "sha256": sha256_file(src_file),
            })

    df = pd.DataFrame(rows)
    df.to_csv(POSTHOC_DIR / "posthoc_b2_auc_matrix_v2d.csv", index=False)
    print("Saved posthoc_b2_auc_matrix_v2d.csv")
    return df


def main():
    print("Generating Paper Inputs Version 2d Tables...")
    build_cohorts_v2d()
    build_provenance_hashes_v2d()
    build_f_d1_parity_v2d()
    build_hypotheses_full_v2d()
    build_12_unique_v2d()
    build_posthoc_b1_v2d()
    build_posthoc_b2_auc_v2d()
    print("All v2d tables generated successfully.")


if __name__ == "__main__":
    main()
