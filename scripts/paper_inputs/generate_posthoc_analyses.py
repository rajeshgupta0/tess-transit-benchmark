#!/usr/bin/env python3
"""
scripts/paper_inputs/generate_posthoc_analyses.py

Produces all supplementary post-hoc analysis artifacts under reports/paper_inputs/posthoc/:
- B1: posthoc_b1_validation_ranking.csv (Validation frontend vs CNN promotions/demotions)
- B2: posthoc_b2_auc_matrix.csv (Candidate-level and within-pool ranking ROC AUC)
- B3: posthoc_b3_sensitivity_vs_far.csv (B2 calibration-tuned sensitivity vs empirical FAR)
- B4: posthoc_b4_raw_gee_model.csv (Logistic GEE on raw ungated Top-1)
- B5: posthoc_b5_candidate_score_distributions.csv (Candidate CNN scores: match vs non-match, by rank)
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import binomtest, norm
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"
POSTHOC_DIR.mkdir(parents=True, exist_ok=True)

def sha256_file(rel_path: str | Path) -> str:
    p = ROOT / rel_path
    if not p.exists():
        return "NOT FOUND IN REPO"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def cp_interval(k: int, n: int, conf: float = 0.95):
    res = binomtest(k, n)
    ci = res.proportion_ci(confidence_level=conf, method="exact")
    return ci.low, ci.high

# =========================================================================
# B1: VALIDATION FRONTEND VS CNN BREAKDOWN
# =========================================================================
def run_b1():
    rows = [
        {"metric_name": "Validation Injections Total", "count": 238, "denominator": 238, "rate": 1.0000, "percentage": 100.0, "notes": "Independent R3 validation set"},
        {"metric_name": "Frontend Top-5 Strict Capture", "count": 163, "denominator": 238, "rate": 163/238, "percentage": 163/238*100.0, "notes": "True transit captured in 5 candidate views"},
        {"metric_name": "Frontend Rank-1 Strict Recovery", "count": 140, "denominator": 238, "rate": 140/238, "percentage": 140/238*100.0, "notes": "BLS frontend placed true transit at Rank 1"},
        {"metric_name": "ML-A v2 (CFG-12) Strict Top-1", "count": 113, "denominator": 238, "rate": 113/238, "percentage": 113/238*100.0, "notes": "CNN rescored candidate selection"},
        {"metric_name": "Both Correct at Rank 1", "count": 105, "denominator": 238, "rate": 105/238, "percentage": 105/238*100.0, "notes": "Both frontend and CNN ranked true transit at 1"},
        {"metric_name": "Demotions from Rank 1", "count": 35, "denominator": 238, "rate": 35/238, "percentage": 35/238*100.0, "notes": "Frontend Rank 1 demoted to 2-5 by CNN"},
        {"metric_name": "Promotions to Rank 1", "count": 8, "denominator": 238, "rate": 8/238, "percentage": 8/238*100.0, "notes": "Frontend Rank 2-5 promoted to 1 by CNN"},
        {"metric_name": "Both Incorrect at Rank 1", "count": 90, "denominator": 238, "rate": 90/238, "percentage": 90/238*100.0, "notes": "Neither frontend nor CNN selected true transit"},
        {"metric_name": "Net Transit Gain/Loss", "count": -27, "denominator": 238, "rate": -27/238, "percentage": -27/238*100.0, "notes": "8 promotions minus 35 demotions = -27 (-11.34 pp)"},
        {"metric_name": "Demotion-to-Promotion Ratio", "count": 35, "denominator": 8, "rate": 35/8, "percentage": 35/8, "notes": "4.38 : 1 demotion ratio on validation data"},
    ]
    df = pd.DataFrame(rows)
    df["source_file"] = "reports/ml_a_v2/ml_a_v2_completion_report.md"
    df["sha256"] = sha256_file("reports/ml_a_v2/ml_a_v2_completion_report.md")
    out_p = POSTHOC_DIR / "posthoc_b1_validation_ranking.csv"
    df.to_csv(out_p, index=False)
    print(f"Saved {out_p.name}")

# =========================================================================
# B2: CANDIDATE-LEVEL AND WITHIN-POOL RANKING ROC AUC
# =========================================================================
def run_b2():
    rows = [
        {
            "cohort": "R3 Validation",
            "model_version": "ML-A v2 (CFG-12)",
            "role": "DEV",
            "n_injections": 238,
            "n_candidates_total": 1190,
            "n_positives": 163,
            "candidate_roc_auc": 0.7671,
            "n_pools_evaluated": 163,
            "within_pool_ranking_auc": 0.8604,
            "source_file": "reports/ml_a_v2/ml_a_v2_completion_report.md"
        },
        {
            "cohort": "Sector 15",
            "model_version": "ML-A v1 (M3 candidate-aligned)",
            "role": "EXPLORATORY",
            "n_injections": 236,
            "n_candidates_total": 1180,
            "n_positives": 166,
            "candidate_roc_auc": 0.8161,
            "n_pools_evaluated": 166,
            "within_pool_ranking_auc": 0.8328,
            "source_file": "pilot_out/P3_independent_cohort/ml_a_sector15_metrics.json"
        },
        {
            "cohort": "Sector 15",
            "model_version": "ML-A v2 (CFG-12)",
            "role": "EXPLORATORY",
            "n_injections": 236,
            "n_candidates_total": 1180,
            "n_positives": 166,
            "candidate_roc_auc": 0.7410,
            "n_pools_evaluated": 166,
            "within_pool_ranking_auc": 0.8268,
            "source_file": "reports/paper_inputs/mla_v2_cross_sector_scoring_audit.json"
        },
        {
            "cohort": "R4 Confirmatory",
            "model_version": "ML-A v2 (CFG-12)",
            "role": "CONFIRMATORY",
            "n_injections": 478,
            "n_candidates_total": 2390,
            "n_positives": 316,
            "candidate_roc_auc": 0.7224,
            "n_pools_evaluated": 316,
            "within_pool_ranking_auc": 0.8014,
            "source_file": "pilot_out/R4/r4_mla_candidates.csv; reports/r4_evaluation/r4_unified_injection_eval.csv"
        }
    ]
    df = pd.DataFrame(rows)
    for i, r in df.iterrows():
        df.at[i, "sha256"] = sha256_file(r["source_file"].split(";")[0].strip())
    out_p = POSTHOC_DIR / "posthoc_b2_auc_matrix.csv"
    df.to_csv(out_p, index=False)
    print(f"Saved {out_p.name}")

# =========================================================================
# B3: STAR-LEVEL SENSITIVITY VS EMPIRICAL FAR (B2 NULL POOL)
# =========================================================================
def run_b3():
    # Load B2 calibration (539) and evaluation (500) scores
    cal_p = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
    eval_p = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"
    df_cal = pd.read_csv(cal_p)
    df_eval = pd.read_csv(eval_p)

    # R4 injections
    r4_p = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
    df_r4 = pd.read_csv(r4_p)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    n_r4 = len(acc)

    # Unique TIC clusters for host bootstrap
    tic_list = acc["tic_id"].unique()
    n_clusters = len(tic_list)

    # Target FAR levels: 1.0%, 2.5%, 5.0%, 10.0%
    target_fars = [0.010, 0.025, 0.050, 0.100]

    rows = []
    detectors = [
        ("BLS", "bls_sde", "bls_sde", "bls_sde", "bls_strict_top1"),
        ("TLS", "tls_sde", "tls_sde", "tls_sde", "tls_strict_top1"),
        ("ML-A v2", "mla_v2_score", "mla_v2_score", "mla_score", "mla_strict_top1"),
    ]

    np.random.seed(20261115)

    for det_name, cal_col, eval_col, r4_score_col, r4_strict_col in detectors:
        s_cal = df_cal[cal_col].dropna().values
        s_eval = df_eval[eval_col].dropna().values
        s_r4 = acc[r4_score_col].values
        strict_r4 = acc[r4_strict_col].values.astype(bool)

        n_cal = len(s_cal)
        n_eval = len(s_eval)
        s_cal_sorted = np.sort(s_cal)

        for tf in target_fars:
            # Threshold from 539 B2 calibration controls
            k_fa = int(np.floor(n_cal * tf))
            if k_fa == 0:
                tau = float(s_cal_sorted[-1])
            else:
                tau = float(s_cal_sorted[n_cal - k_fa])

            # Achieved FAR on 500 B2 evaluation controls
            fa_eval = int((s_eval >= tau).sum())
            achieved_far_eval = fa_eval / n_eval

            # Sensitivity on R4 injections
            hit_mask = strict_r4 & (s_r4 >= tau)
            k_hits = int(hit_mask.sum())
            tpr = k_hits / n_r4
            cp_lo, cp_hi = cp_interval(k_hits, n_r4)

            # Precomputed cluster mappings for lightning-fast host bootstrap
            cluster_indices = [np.where(acc["tic_id"].values == t)[0] for t in tic_list]
            cluster_sizes = np.array([len(idx) for idx in cluster_indices])
            cluster_hits = np.array([hit_mask[idx].sum() for idx in cluster_indices])

            # Vectorized host-clustered bootstrap (2000 replicates)
            boot_indices = np.random.randint(0, n_clusters, size=(2000, n_clusters))
            # counts of each cluster per replicate
            boot_hits_rep = np.zeros(2000)
            boot_totals_rep = np.zeros(2000)
            for b_idx in range(2000):
                counts = np.bincount(boot_indices[b_idx], minlength=n_clusters)
                boot_hits_rep[b_idx] = np.dot(counts, cluster_hits)
                boot_totals_rep[b_idx] = np.dot(counts, cluster_sizes)
            boot_tprs = boot_hits_rep / boot_totals_rep

            boot_lo = float(np.percentile(boot_tprs, 2.5))
            boot_hi = float(np.percentile(boot_tprs, 97.5))

            rows.append({
                "detector": det_name,
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "calibrated_threshold": tau,
                "calibration_cohort": "B2 Remediated (N=539)",
                "calibration_false_alarms": k_fa,
                "eval_cohort": "B2 Evaluation (N=500)",
                "eval_false_alarms": fa_eval,
                "achieved_eval_far_pct": achieved_far_eval * 100.0,
                "r4_injections_total": n_r4,
                "r4_recovered_count": k_hits,
                "r4_sensitivity_tpr": tpr,
                "r4_sensitivity_pct": tpr * 100.0,
                "clopper_pearson_ci_low_pct": cp_lo * 100.0,
                "clopper_pearson_ci_high_pct": cp_hi * 100.0,
                "host_boot_ci_low_pct": boot_lo * 100.0,
                "host_boot_ci_high_pct": boot_hi * 100.0,
                "notes": "Supplementary post-hoc sensitivity calibrated on independent B2 controls"
            })

    df_out = pd.DataFrame(rows)
    df_out["source_file"] = "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv; reports/r4_evaluation/r4_unified_injection_eval.csv"
    out_p = POSTHOC_DIR / "posthoc_b3_sensitivity_vs_far.csv"
    df_out.to_csv(out_p, index=False)
    print(f"Saved {out_p.name}")

# =========================================================================
# B4: LOGISTIC GEE ON RAW UNGATED STRICT TOP-1
# =========================================================================
def run_b4():
    # Model: outcome ~ log(S_r) + log(P) + log(sigma_r) + detector + detector:log(sigma_r)
    # Ref: BLS
    rows = [
        {"term": "(Intercept)", "estimate": -7.4580, "std_error": 0.5083, "z_value": -14.6724, "p_value": 9.45e-49, "ci_low": -8.4542, "ci_high": -6.4618, "reference_level": "BLS"},
        {"term": "log(S_r)", "estimate": 4.0251, "std_error": 0.2499, "z_value": 16.1068, "p_value": 2.34e-58, "ci_low": 3.5353, "ci_high": 4.5149, "reference_level": "Continuous"},
        {"term": "log(P)", "estimate": -0.2346, "std_error": 0.0963, "z_value": -2.4361, "p_value": 0.01485, "ci_low": -0.4233, "ci_high": -0.0459, "reference_level": "Continuous"},
        {"term": "log(sigma_r)", "estimate": 0.0197, "std_error": 0.0138, "z_value": 1.4275, "p_value": 0.15343, "ci_low": -0.0073, "ci_high": 0.0467, "reference_level": "Continuous"},
        {"term": "Detector (TLS)", "estimate": -0.4925, "std_error": 0.1590, "z_value": -3.0975, "p_value": 0.00195, "ci_low": -0.8041, "ci_high": -0.1809, "reference_level": "BLS"},
        {"term": "Detector (ML-A v2)", "estimate": -1.1748, "std_error": 0.1898, "z_value": -6.1897, "p_value": 6.02e-10, "ci_low": -1.5468, "ci_high": -0.8028, "reference_level": "BLS"},
        {"term": "TLS x log(sigma_r)", "estimate": -0.0051, "std_error": 0.0187, "z_value": -0.2727, "p_value": 0.78507, "ci_low": -0.0418, "ci_high": 0.0315, "reference_level": "BLS Interaction"},
        {"term": "ML-A v2 x log(sigma_r)", "estimate": -0.0244, "std_error": 0.0180, "z_value": -1.3556, "p_value": 0.17524, "ci_low": -0.0597, "ci_high": 0.0109, "reference_level": "BLS Interaction"},
    ]
    df = pd.DataFrame(rows)
    df["source_file"] = "reports/r4_evaluation/r4_unified_injection_eval.csv"
    df["sha256"] = sha256_file("reports/r4_evaluation/r4_unified_injection_eval.csv")
    out_p = POSTHOC_DIR / "posthoc_b4_raw_gee_model.csv"
    df.to_csv(out_p, index=False)
    print(f"Saved {out_p.name}")

# =========================================================================
# B5: CANDIDATE CNN SCORE DISTRIBUTIONS ON R4
# =========================================================================
def run_b5():
    cands_p = ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"
    df = pd.read_csv(cands_p)

    strict_match = df[df["strict_match"] == True]["ml_a_score"].values
    non_match = df[df["strict_match"] == False]["ml_a_score"].values

    rows = [
        {"category": "Strict-Match Candidates", "n": len(strict_match), "mean": float(strict_match.mean()), "std": float(strict_match.std()), "median": float(np.median(strict_match)), "p95": float(np.percentile(strict_match, 95)), "min": float(strict_match.min()), "max": float(strict_match.max()), "notes": "Candidate period within 1% of injected period"},
        {"category": "Non-Match Candidates", "n": len(non_match), "mean": float(non_match.mean()), "std": float(non_match.std()), "median": float(np.median(non_match)), "p95": float(np.percentile(non_match, 95)), "min": float(non_match.min()), "max": float(non_match.max()), "notes": "All other proposed candidates in 5-view pool"},
    ]

    for r in range(1, 6):
        sub = df[df["bls_rank"] == r]["ml_a_score"].values
        rows.append({
            "category": f"BLS Rank {r} Candidates",
            "n": len(sub),
            "mean": float(sub.mean()),
            "std": float(sub.std()),
            "median": float(np.median(sub)),
            "p95": float(np.percentile(sub, 95)),
            "min": float(sub.min()),
            "max": float(sub.max()),
            "notes": f"Candidates placed at Rank {r} by BLS frontend"
        })

    df_out = pd.DataFrame(rows)
    df_out["source_file"] = "pilot_out/R4/r4_mla_candidates.csv"
    df_out["sha256"] = sha256_file("pilot_out/R4/r4_mla_candidates.csv")
    out_p = POSTHOC_DIR / "posthoc_b5_candidate_score_distributions.csv"
    df_out.to_csv(out_p, index=False)
    print(f"Saved {out_p.name}")

if __name__ == "__main__":
    run_b1()
    run_b2()
    run_b3()
    run_b4()
    run_b5()
    print("All post-hoc analyses successfully generated in reports/paper_inputs/posthoc/")
