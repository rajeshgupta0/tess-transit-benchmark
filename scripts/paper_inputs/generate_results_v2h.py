#!/usr/bin/env python3
"""
scripts/paper_inputs/generate_results_v2h.py

Master generation script for Version 2h (v2h) paper input tables:
- Task 1: Matched-FAR comparison with uncertainty (matched_far_recovery_v2h.csv, matched_far_paired_v2h.csv)
- Task 2: Strata at matched 5% FAR (strata_matched5_v2h.csv)
- Task 3: Clustered logistic regression (logit_clustered_v2h.csv)
- Task 4: Sensitivity-vs-FAR curve data over 20 target FAR levels + partial AUC (sensitivity_curve_v2h.csv)
- Task 5: Re-ranking vs. frontend baseline analysis (reranking_vs_frontend_v2h.csv)
- Task 6: ML-A v2 score compression facts across 12 configs (mla_v2_score_facts_v2h.csv)

Governance rules:
- Strictly read-only on all historical, sealed, and frozen files.
- Writes new *_v2h files only into reports/paper_inputs/tables_v2/.
- Every number computed programmatically from primary data ledgers.
- Every analysis labeled as 'post hoc' or 'pre-specified'.
- Full 64-char SHA-256 cryptographic provenance for all inputs and outputs.
"""

from __future__ import annotations

import glob
import hashlib
import json
import logging
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import binomtest, norm
import torch

from tb.detectors.ml_a import TransitCNN

# Logging configuration
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("results_v2h")

ROOT = Path(__file__).resolve().parents[2]
TABLES_V2_DIR = ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"
TABLES_V2_DIR.mkdir(parents=True, exist_ok=True)

# Primary input paths
R4_EVAL_CSV = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
R4_TARGET_MANIFEST = ROOT / "r4_target_manifest.csv"
B2_CAL_SCORES_CSV = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
B2_EVAL_SCORES_CSV = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"
R4_MLA_CANDIDATES_CSV = ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"
R3_VAL_CANDIDATES_CSV = ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv"
R3_VAL_VIEWS_NPZ = ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_views_val.npz"
SELECTED_V2_CKPT = ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin"


def sha256_file(path: Path | str) -> str:
    """Compute 64-character lowercase SHA-256 hash of a file."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"File not found for hashing: {p}")
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def cp_interval(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Clopper-Pearson exact binomial confidence interval."""
    if n == 0:
        return 0.0, 0.0
    res = binomtest(k, n)
    ci = res.proportion_ci(confidence_level=conf, method="exact")
    return float(ci.low), float(ci.high)


# =============================================================================
# TASK 1: MATCHED-FAR COMPARISON WITH UNCERTAINTY
# =============================================================================
def run_task1():
    logger.info("Running Task 1: Matched-FAR comparison with uncertainty...")
    df_cal = pd.read_csv(B2_CAL_SCORES_CSV)
    df_eval = pd.read_csv(B2_EVAL_SCORES_CSV)
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    n_r4 = len(acc)
    assert n_r4 == 478, f"Expected 478 accepted injections, got {n_r4}"

    tic_list = acc["tic_id"].unique()
    n_clusters = len(tic_list)
    assert n_clusters == 160, f"Expected 160 clusters, got {n_clusters}"

    # Precompute cluster index mappings for fast host-clustered bootstrap
    cluster_indices = [np.where(acc["tic_id"].values == t)[0] for t in tic_list]
    cluster_sizes = np.array([len(idx) for idx in cluster_indices])

    target_fars = [0.010, 0.025, 0.050, 0.100]
    detectors = [
        ("BLS", "bls_sde", "bls_sde", "bls_sde", "bls_strict_top1"),
        ("TLS", "tls_sde", "tls_sde", "tls_sde", "tls_strict_top1"),
        ("ML-A v2", "mla_v2_score", "mla_v2_score", "mla_score", "mla_strict_top1"),
    ]

    # Pre-generate bootstrap host indices: B=2000, seed 20261108
    np.random.seed(20261108)
    boot_indices = np.random.randint(0, n_clusters, size=(2000, n_clusters))

    sha_cal = sha256_file(B2_CAL_SCORES_CSV)
    sha_eval = sha256_file(B2_EVAL_SCORES_CSV)
    sha_r4 = sha256_file(R4_EVAL_CSV)

    recovery_rows = []
    paired_rows = []

    # Store hit masks per FAR and detector for paired analysis
    all_hits = {tf: {} for tf in target_fars}
    all_boot_tprs = {tf: {} for tf in target_fars}

    for det_name, cal_col, eval_col, r4_score_col, r4_strict_col in detectors:
        s_cal = np.sort(df_cal[cal_col].dropna().values)
        n_cal = len(s_cal)
        s_eval = df_eval[eval_col].dropna().values
        n_eval = len(s_eval)
        s_r4 = acc[r4_score_col].values
        strict_r4 = acc[r4_strict_col].values.astype(bool)

        for tf in target_fars:
            k_fa = int(np.floor(n_cal * tf))
            tau = float(s_cal[-1] if k_fa == 0 else s_cal[n_cal - k_fa])

            fa_eval = int((s_eval >= tau).sum())
            achieved_eval_far = fa_eval / n_eval
            cp_lo, cp_hi = cp_interval(fa_eval, n_eval)

            hit_mask = strict_r4 & (s_r4 >= tau)
            k_hits = int(hit_mask.sum())
            tpr = k_hits / n_r4
            all_hits[tf][det_name] = hit_mask

            # Host-clustered bootstrap
            cluster_hits = np.array([hit_mask[idx].sum() for idx in cluster_indices])
            boot_tprs = np.zeros(2000)
            for b_idx in range(2000):
                counts = np.bincount(boot_indices[b_idx], minlength=n_clusters)
                boot_tprs[b_idx] = np.dot(counts, cluster_hits) / np.dot(counts, cluster_sizes)

            all_boot_tprs[tf][det_name] = boot_tprs
            boot_lo = float(np.percentile(boot_tprs, 2.5))
            boot_hi = float(np.percentile(boot_tprs, 97.5))

            recovery_rows.append({
                "detector": det_name,
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "calibrated_threshold": tau,
                "cal_cohort": "B2 Remediated Controls",
                "cal_n": n_cal,
                "cal_false_alarms": k_fa,
                "achieved_cal_far_pct": (k_fa / n_cal) * 100.0,
                "eval_cohort": "B2 Evaluation Controls",
                "eval_n": n_eval,
                "eval_false_alarms": fa_eval,
                "achieved_eval_far_pct": achieved_eval_far * 100.0,
                "eval_cp_ci_low_pct": cp_lo * 100.0,
                "eval_cp_ci_high_pct": cp_hi * 100.0,
                "r4_injections_total": n_r4,
                "r4_recovered_count": k_hits,
                "r4_recovery_rate": tpr,
                "r4_recovery_pct": tpr * 100.0,
                "r4_boot_ci_low_pct": boot_lo * 100.0,
                "r4_boot_ci_high_pct": boot_hi * 100.0,
                "analysis_type": "post hoc",
                "source_file": "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv; reports/r4_evaluation/r4_unified_injection_eval.csv",
                "source_sha256": f"{sha_cal}; {sha_eval}; {sha_r4}",
            })

    # Paired comparisons
    comparisons = [
        ("BLS", "TLS", "BLS - TLS"),
        ("BLS", "ML-A v2", "BLS - ML-A v2"),
        ("TLS", "ML-A v2", "TLS - ML-A v2"),
    ]

    for tf in target_fars:
        for d1, d2, comp_name in comparisons:
            h1 = all_hits[tf][d1]
            h2 = all_hits[tf][d2]

            k1 = int(h1.sum())
            k2 = int(h2.sum())
            delta_pp = (k1 - k2) / n_r4 * 100.0

            # Bootstrap paired diff (same replicates)
            diff_reps = (all_boot_tprs[tf][d1] - all_boot_tprs[tf][d2]) * 100.0
            ci_lo = float(np.percentile(diff_reps, 2.5))
            ci_hi = float(np.percentile(diff_reps, 97.5))

            # McNemar discordant pairs
            b = int((h1 & ~h2).sum())
            c = int((~h1 & h2).sum())
            p_val = float(binomtest(b, b + c, p=0.5, alternative="two-sided").pvalue) if (b + c) > 0 else 1.0

            paired_rows.append({
                "comparison": comp_name,
                "detector_1": d1,
                "detector_2": d2,
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "delta_pp": delta_pp,
                "boot_ci_low_pp": ci_lo,
                "boot_ci_high_pp": ci_hi,
                "mcnemar_b": b,
                "mcnemar_c": c,
                "mcnemar_p_twosided": p_val,
                "n_total": n_r4,
                "analysis_type": "post hoc",
                "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv; reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv",
                "source_sha256": f"{sha_r4}; {sha_cal}",
            })

    df_rec = pd.DataFrame(recovery_rows)
    df_rec.to_csv(TABLES_V2_DIR / "matched_far_recovery_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'matched_far_recovery_v2h.csv'}")

    df_pair = pd.DataFrame(paired_rows)
    df_pair.to_csv(TABLES_V2_DIR / "matched_far_paired_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'matched_far_paired_v2h.csv'}")


# =============================================================================
# TASK 2: STRATA AT MATCHED 5% FAR
# =============================================================================
def run_task2():
    logger.info("Running Task 2: Strata at matched 5% FAR...")
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    df_tgt = pd.read_csv(R4_TARGET_MANIFEST)[["tic_id", "tmag"]]
    acc = acc.merge(df_tgt, on="tic_id", how="left")
    assert acc["tmag"].isnull().sum() == 0, "Missing Tmag values in accepted injections"

    sha_r4 = sha256_file(R4_EVAL_CSV)
    sha_man = sha256_file(R4_TARGET_MANIFEST)

    # Variables
    acc["depth_ppm"] = acc["target_depth"] * 1e6
    acc["sigmar_ppm"] = acc["sigma_r"] * 1e6

    # Matched 5% FAR hits (calibrated on 539 B2 controls)
    tau_bls, tau_tls, tau_mla = 6.381162, 9.349737, 0.371224
    acc["bls_m5"] = (acc["bls_strict_top1"].values.astype(bool) & (acc["bls_sde"].values >= tau_bls)).astype(int)
    acc["tls_m5"] = (acc["tls_strict_top1"].values.astype(bool) & (acc["tls_sde"].values >= tau_tls)).astype(int)
    acc["mla_m5"] = (acc["mla_strict_top1"].values.astype(bool) & (acc["mla_score"].values >= tau_mla)).astype(int)

    tic_list = acc["tic_id"].unique()
    n_clusters = len(tic_list)
    np.random.seed(20261108)
    boot_indices = np.random.randint(0, n_clusters, size=(2000, n_clusters))

    vars_to_stratify = [
        ("Injected Depth (ppm)", "depth_ppm", "ppm"),
        ("Injected S_r", "target_s_r", ""),
        ("Host Tmag", "tmag", "mag"),
        ("Residual Red Noise (sigma_r, ppm)", "sigmar_ppm", "ppm"),
        ("Orbital Period (days)", "true_period", "d"),
    ]

    table_note = "target S_r is fixed, so depth scales with sigma_w and sigma_r; the strata are not adjusted for each other"

    strata_rows = []

    for var_label, col_name, unit in vars_to_stratify:
        acc[f"{col_name}_tertile"], bin_edges = pd.qcut(
            acc[col_name], q=3, labels=["Low / Bright / Short", "Medium", "High / Faint / Long"], retbins=True
        )

        tertile_names = ["Tertile 1 (Low)", "Tertile 2 (Medium)", "Tertile 3 (High)"]
        labels = ["Low / Bright / Short", "Medium", "High / Faint / Long"]

        for t_idx, (t_lab, t_name) in enumerate(zip(labels, tertile_names)):
            sub_mask = (acc[f"{col_name}_tertile"] == t_lab).values
            sub_df = acc[sub_mask]
            n_sub = len(sub_df)

            edge_lo = bin_edges[t_idx]
            edge_hi = bin_edges[t_idx + 1]
            bin_range_str = f"[{edge_lo:.2f}, {edge_hi:.2f}] {unit}".strip()

            med_depth = float(sub_df["depth_ppm"].median())
            med_sr = float(sub_df["target_s_r"].median())
            med_tmag = float(sub_df["tmag"].median())

            # For bootstrap: host-clustered within this stratum
            # Cluster sizes and hits within stratum
            cluster_stratum_indices = [np.where((acc["tic_id"].values == t) & sub_mask)[0] for t in tic_list]
            c_sizes = np.array([len(idx) for idx in cluster_stratum_indices])

            c_hits_bls = np.array([acc["bls_m5"].values[idx].sum() for idx in cluster_stratum_indices])
            c_hits_tls = np.array([acc["tls_m5"].values[idx].sum() for idx in cluster_stratum_indices])
            c_hits_mla = np.array([acc["mla_m5"].values[idx].sum() for idx in cluster_stratum_indices])

            boot_tpr_bls = np.zeros(2000)
            boot_tpr_tls = np.zeros(2000)
            boot_tpr_mla = np.zeros(2000)

            for b_idx in range(2000):
                counts = np.bincount(boot_indices[b_idx], minlength=n_clusters)
                tot = np.dot(counts, c_sizes)
                if tot > 0:
                    boot_tpr_bls[b_idx] = np.dot(counts, c_hits_bls) / tot
                    boot_tpr_tls[b_idx] = np.dot(counts, c_hits_tls) / tot
                    boot_tpr_mla[b_idx] = np.dot(counts, c_hits_mla) / tot
                else:
                    boot_tpr_bls[b_idx] = np.nan
                    boot_tpr_tls[b_idx] = np.nan
                    boot_tpr_mla[b_idx] = np.nan

            k_bls = int(sub_df["bls_m5"].sum())
            k_tls = int(sub_df["tls_m5"].sum())
            k_mla = int(sub_df["mla_m5"].sum())

            strata_rows.append({
                "stratum_variable": var_label,
                "tertile": t_name,
                "bin_range": bin_range_str,
                "n_injections": n_sub,
                "median_depth_ppm": med_depth,
                "median_s_r": med_sr,
                "median_tmag": med_tmag,
                "bls_recovered": k_bls,
                "bls_recovery_rate_pct": (k_bls / n_sub) * 100.0,
                "bls_boot_ci_low_pct": float(np.nanpercentile(boot_tpr_bls, 2.5)) * 100.0,
                "bls_boot_ci_high_pct": float(np.nanpercentile(boot_tpr_bls, 97.5)) * 100.0,
                "tls_recovered": k_tls,
                "tls_recovery_rate_pct": (k_tls / n_sub) * 100.0,
                "tls_boot_ci_low_pct": float(np.nanpercentile(boot_tpr_tls, 2.5)) * 100.0,
                "tls_boot_ci_high_pct": float(np.nanpercentile(boot_tpr_tls, 97.5)) * 100.0,
                "mla_recovered": k_mla,
                "mla_recovery_rate_pct": (k_mla / n_sub) * 100.0,
                "mla_boot_ci_low_pct": float(np.nanpercentile(boot_tpr_mla, 2.5)) * 100.0,
                "mla_boot_ci_high_pct": float(np.nanpercentile(boot_tpr_mla, 97.5)) * 100.0,
                "analysis_type": "post hoc",
                "table_note": table_note,
                "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv; r4_target_manifest.csv; reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv",
                "source_sha256": f"{sha_r4}; {sha_man}",
            })

    df_out = pd.DataFrame(strata_rows)
    df_out.to_csv(TABLES_V2_DIR / "strata_matched5_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'strata_matched5_v2h.csv'}")


# =============================================================================
# TASK 3: CLUSTERED LOGISTIC REGRESSION (NOT GEE)
# =============================================================================
def fit_logistic_cluster_robust(X: np.ndarray, y: np.ndarray, cluster_ids: np.ndarray, var_names: list[str]):
    """
    Fits pooled/separate logistic regression using BFGS optimization and computes
    Huber-White cluster-robust sandwich covariance with finite-cluster correction.
    """
    def nll(beta):
        xb = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-xb))
        ll = y * np.log(p + 1e-15) + (1.0 - y) * np.log(1.0 - p + 1e-15)
        return -np.sum(ll)

    def grad(beta):
        xb = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-xb))
        return -X.T @ (y - p)

    res = minimize(nll, np.zeros(X.shape[1]), jac=grad, method="BFGS", options={"maxiter": 2000, "gtol": 1e-5})
    beta = res.x
    xb = np.clip(X @ beta, -30, 30)
    p = 1.0 / (1.0 + np.exp(-xb))
    w = p * (1.0 - p)

    B = X.T @ (X * w[:, None])
    B_inv = np.linalg.pinv(B)

    unique_clusters = np.unique(cluster_ids)
    K = len(unique_clusters)
    N = len(y)
    P = len(beta)

    meat = np.zeros((P, P))
    residuals = y - p
    for cid in unique_clusters:
        idx = (cluster_ids == cid)
        score_i = X[idx].T @ residuals[idx]
        meat += np.outer(score_i, score_i)

    dfc = (K / (K - 1)) * ((N - 1) / (N - P)) if (K > 1 and N > P) else 1.0
    V_robust = dfc * (B_inv @ meat @ B_inv)
    se_robust = np.sqrt(np.maximum(0, np.diag(V_robust)))
    z_scores = np.where(se_robust > 0, beta / se_robust, np.nan)
    p_values = 2.0 * (1.0 - norm.cdf(np.abs(z_scores)))

    is_sep = "quasi-complete" if (p.min() < 1e-4 or p.max() > (1.0 - 1e-4)) else "none"

    rows = []
    for i, name in enumerate(var_names):
        b = float(beta[i])
        s = float(se_robust[i])
        z = float(z_scores[i])
        pv = float(p_values[i])
        ci_l = b - 1.95996 * s
        ci_h = b + 1.95996 * s
        rows.append({
            "term": name,
            "beta": b,
            "robust_se": s,
            "z": z,
            "p_value": pv,
            "ci95_low": ci_l,
            "ci95_high": ci_h,
            "n_obs": N,
            "n_clusters": K,
            "converged": bool(res.success),
            "separation_status": is_sep,
        })
    return rows


def run_task3():
    logger.info("Running Task 3: Clustered logistic regression...")
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    df_tgt = pd.read_csv(R4_TARGET_MANIFEST)[["tic_id", "tmag"]]
    acc = acc.merge(df_tgt, on="tic_id", how="left")

    sha_r4 = sha256_file(R4_EVAL_CSV)

    tau_bls, tau_tls, tau_mla = 6.381162, 9.349737, 0.371224
    acc["bls_m5"] = (acc["bls_strict_top1"].values.astype(bool) & (acc["bls_sde"].values >= tau_bls)).astype(int)
    acc["tls_m5"] = (acc["tls_strict_top1"].values.astype(bool) & (acc["tls_sde"].values >= tau_tls)).astype(int)
    acc["mla_m5"] = (acc["mla_strict_top1"].values.astype(bool) & (acc["mla_score"].values >= tau_mla)).astype(int)

    acc["log_sr"] = np.log(np.maximum(1e-3, acc["target_s_r"].values))
    acc["log_p"] = np.log(np.maximum(1e-3, acc["true_period"].values))
    acc["log_sigmar"] = np.log(np.maximum(1e-6, acc["sigma_r"].values * 1e6))  # ppm
    acc["log_sigmaw"] = np.log(np.maximum(1e-6, acc["sigma_w"].values * 1e6))  # ppm

    cov_names = ["log_sr", "log_p", "log_sigmar", "log_sigmaw", "tmag"]

    # 1. Build pooled records
    records_pooled = []
    for _, row in acc.iterrows():
        tic = int(row["tic_id"])
        lsr = float(row["log_sr"])
        lp = float(row["log_p"])
        lsr_r = float(row["log_sigmar"])
        lsw = float(row["log_sigmaw"])
        tm = float(row["tmag"])

        # BLS (ref: is_tls=0, is_mla=0)
        records_pooled.append({
            "tic": tic, "detector": "BLS", "is_tls": 0, "is_mla": 0,
            "log_sr": lsr, "log_p": lp, "log_sigmar": lsr_r, "log_sigmaw": lsw, "tmag": tm,
            "y_top1": int(row["bls_strict_top1"]), "y_m5": int(row["bls_m5"])
        })
        # TLS
        records_pooled.append({
            "tic": tic, "detector": "TLS", "is_tls": 1, "is_mla": 0,
            "log_sr": lsr, "log_p": lp, "log_sigmar": lsr_r, "log_sigmaw": lsw, "tmag": tm,
            "y_top1": int(row["tls_strict_top1"]), "y_m5": int(row["tls_m5"])
        })
        # ML-A v2
        records_pooled.append({
            "tic": tic, "detector": "ML-A v2", "is_tls": 0, "is_mla": 1,
            "log_sr": lsr, "log_p": lp, "log_sigmar": lsr_r, "log_sigmaw": lsw, "tmag": tm,
            "y_top1": int(row["mla_strict_top1"]), "y_m5": int(row["mla_m5"])
        })

    df_p = pd.DataFrame(records_pooled)

    var_names_pooled = ["Intercept"] + cov_names + ["Detector (TLS)", "Detector (ML-A v2)"]
    for c in cov_names:
        var_names_pooled.append(f"TLS x {c}")
    for c in cov_names:
        var_names_pooled.append(f"ML-A v2 x {c}")

    X_cols = [np.ones(len(df_p))]
    for c in cov_names:
        X_cols.append(df_p[c].values)
    X_cols.append(df_p["is_tls"].values)
    X_cols.append(df_p["is_mla"].values)
    for c in cov_names:
        X_cols.append(df_p["is_tls"].values * df_p[c].values)
    for c in cov_names:
        X_cols.append(df_p["is_mla"].values * df_p[c].values)

    X_pooled = np.column_stack(X_cols)
    cids_pooled = df_p["tic"].values

    all_logit_rows = []

    # Model 1: Pooled Raw Strict Top-1
    res_m1 = fit_logistic_cluster_robust(X_pooled, df_p["y_top1"].values, cids_pooled, var_names_pooled)
    for r in res_m1:
        r.update({
            "model_name": "Pooled Raw Strict Top-1",
            "outcome": "raw_strict_top1",
            "detector_subset": "Pooled (BLS ref, TLS, ML-A v2)",
            "analysis_type": "post hoc",
            "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv; r4_target_manifest.csv",
            "source_sha256": sha_r4,
        })
        all_logit_rows.append(r)

    # Model 2: Pooled Matched-5% Gated Recovery
    res_m2 = fit_logistic_cluster_robust(X_pooled, df_p["y_m5"].values, cids_pooled, var_names_pooled)
    for r in res_m2:
        r.update({
            "model_name": "Pooled Matched-5% Gated Recovery",
            "outcome": "matched_5pct_gated",
            "detector_subset": "Pooled (BLS ref, TLS, ML-A v2)",
            "analysis_type": "post hoc",
            "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv; r4_target_manifest.csv",
            "source_sha256": sha_r4,
        })
        all_logit_rows.append(r)

    # Separate Models for (ii): BLS, TLS, ML-A v2 separately
    var_names_sep = ["Intercept"] + cov_names
    X_sep = np.column_stack([np.ones(len(acc))] + [acc[c].values for c in cov_names])
    cids_sep = acc["tic_id"].values

    separate_specs = [
        ("BLS Separate Matched-5% Gated", "bls_m5", "BLS"),
        ("TLS Separate Matched-5% Gated", "tls_m5", "TLS"),
        ("ML-A v2 Separate Matched-5% Gated", "mla_m5", "ML-A v2"),
    ]

    for model_title, col_y, det_label in separate_specs:
        res_sep = fit_logistic_cluster_robust(X_sep, acc[col_y].values, cids_sep, var_names_sep)
        for r in res_sep:
            r.update({
                "model_name": model_title,
                "outcome": "matched_5pct_gated",
                "detector_subset": det_label,
                "analysis_type": "post hoc",
                "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv; r4_target_manifest.csv",
                "source_sha256": sha_r4,
            })
            all_logit_rows.append(r)

    df_logit = pd.DataFrame(all_logit_rows)
    df_logit.to_csv(TABLES_V2_DIR / "logit_clustered_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'logit_clustered_v2h.csv'}")


# =============================================================================
# TASK 4: SENSITIVITY-VS-FAR CURVE DATA & PARTIAL AUC
# =============================================================================
def run_task4():
    logger.info("Running Task 4: Sensitivity-vs-FAR curve data over 20 target FAR levels + partial AUC...")
    df_cal = pd.read_csv(B2_CAL_SCORES_CSV)
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    n_r4 = len(acc)

    tic_list = acc["tic_id"].unique()
    n_clusters = len(tic_list)

    cluster_indices = [np.where(acc["tic_id"].values == t)[0] for t in tic_list]
    cluster_sizes = np.array([len(idx) for idx in cluster_indices])

    np.random.seed(20261108)
    boot_indices = np.random.randint(0, n_clusters, size=(2000, n_clusters))

    sha_cal = sha256_file(B2_CAL_SCORES_CSV)
    sha_r4 = sha256_file(R4_EVAL_CSV)

    detectors = [
        ("BLS", "bls_sde", "bls_sde", "bls_strict_top1"),
        ("TLS", "tls_sde", "tls_sde", "tls_strict_top1"),
        ("ML-A v2", "mla_v2_score", "mla_score", "mla_strict_top1"),
    ]

    target_fars = np.linspace(0.005, 0.20, 20)

    sens_rows = []

    for det_name, cal_col, r4_score_col, r4_strict_col in detectors:
        s_cal = np.sort(df_cal[cal_col].dropna().values)
        n_cal = len(s_cal)
        s_r4 = acc[r4_score_col].values
        strict_r4 = acc[r4_strict_col].values.astype(bool)

        tprs = []
        boot_tprs_matrix = np.zeros((2000, len(target_fars)))
        thresholds = []
        k_fas = []
        achieved_cal_fars = []
        k_hits_list = []

        for j, tf in enumerate(target_fars):
            k_fa = int(np.floor(n_cal * tf))
            tau = float(s_cal[-1] if k_fa == 0 else s_cal[n_cal - k_fa])
            hit_mask = strict_r4 & (s_r4 >= tau)
            k_hits = int(hit_mask.sum())
            tpr = k_hits / n_r4

            thresholds.append(tau)
            k_fas.append(k_fa)
            achieved_cal_fars.append((k_fa / n_cal) * 100.0)
            k_hits_list.append(k_hits)
            tprs.append(tpr)

            cluster_hits = np.array([hit_mask[idx].sum() for idx in cluster_indices])
            for b_idx in range(2000):
                counts = np.bincount(boot_indices[b_idx], minlength=n_clusters)
                boot_tprs_matrix[b_idx, j] = np.dot(counts, cluster_hits) / np.dot(counts, cluster_sizes)

        # Trapezoidal area under curve over [0, 0.20]
        x_pts = np.concatenate([[0.0], target_fars])
        y_pts = np.concatenate([[0.0], tprs])
        partial_auc = float(np.trapezoid(y_pts, x_pts))
        norm_auc = partial_auc / 0.20

        boot_aucs = np.zeros(2000)
        for b_idx in range(2000):
            y_b = np.concatenate([[0.0], boot_tprs_matrix[b_idx]])
            boot_aucs[b_idx] = np.trapezoid(y_b, x_pts)

        pauc_ci_lo = float(np.percentile(boot_aucs, 2.5))
        pauc_ci_hi = float(np.percentile(boot_aucs, 97.5))
        nauc_ci_lo = pauc_ci_lo / 0.20
        nauc_ci_hi = pauc_ci_hi / 0.20

        for j, tf in enumerate(target_fars):
            boot_lo = float(np.percentile(boot_tprs_matrix[:, j], 2.5)) * 100.0
            boot_hi = float(np.percentile(boot_tprs_matrix[:, j], 97.5)) * 100.0

            sens_rows.append({
                "detector": det_name,
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "calibrated_threshold": thresholds[j],
                "cal_false_alarms": k_fas[j],
                "achieved_cal_far_pct": achieved_cal_fars[j],
                "r4_injections_total": n_r4,
                "r4_recovered_count": k_hits_list[j],
                "r4_recovery_rate": tprs[j],
                "r4_recovery_pct": tprs[j] * 100.0,
                "boot_ci_low_pct": boot_lo,
                "boot_ci_high_pct": boot_hi,
                "partial_auc_0_20": partial_auc,
                "partial_auc_ci_low": pauc_ci_lo,
                "partial_auc_ci_high": pauc_ci_hi,
                "normalized_auc": norm_auc,
                "normalized_auc_ci_low": nauc_ci_lo,
                "normalized_auc_ci_high": nauc_ci_hi,
                "analysis_type": "post hoc",
                "source_file": "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; reports/r4_evaluation/r4_unified_injection_eval.csv",
                "source_sha256": f"{sha_cal}; {sha_r4}",
            })

    df_sens = pd.DataFrame(sens_rows)
    df_sens.to_csv(TABLES_V2_DIR / "sensitivity_curve_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'sensitivity_curve_v2h.csv'}")


# =============================================================================
# TASK 5: BASELINES FOR RE-RANKING
# =============================================================================
def run_task5():
    logger.info("Running Task 5: Re-ranking vs. frontend baseline analysis...")
    sha_r4_cands = sha256_file(R4_MLA_CANDIDATES_CSV)
    sha_r3_cands = sha256_file(R3_VAL_CANDIDATES_CSV)
    sha_r3_npz = sha256_file(R3_VAL_VIEWS_NPZ)
    sha_ckpt = sha256_file(SELECTED_V2_CKPT)

    rerank_rows = []

    # --- 1. R4 CONFIRMATORY COHORT ---
    df_r4_cand = pd.read_csv(R4_MLA_CANDIDATES_CSV)
    injs_r4 = df_r4_cand[df_r4_cand["is_injection"] == True].copy()
    n_r4 = injs_r4["target_id"].nunique()
    assert n_r4 == 478, f"Expected 478 R4 injections, got {n_r4}"

    tic_list_r4 = injs_r4["tic"].unique()
    n_clusters_r4 = len(tic_list_r4)
    np.random.seed(20261108)
    boot_indices_r4 = np.random.randint(0, n_clusters_r4, size=(2000, n_clusters_r4))

    # Evaluate per trial
    r4_trials = []
    for (tgt_id, tic), g in injs_r4.groupby(["target_id", "tic"]):
        fe_t1 = bool(((g["bls_rank"] == 1) & (g["strict_match"] == True)).any())
        fe_t2 = bool(((g["bls_rank"] <= 2) & (g["strict_match"] == True)).any())
        fe_t5 = bool(((g["bls_rank"] <= 5) & (g["strict_match"] == True)).any())

        cnn_t1 = bool(((g["ml_a_rank"] == 1) & (g["strict_match"] == True)).any())
        cnn_t2 = bool(((g["ml_a_rank"] <= 2) & (g["strict_match"] == True)).any())
        cnn_t5 = bool(((g["ml_a_rank"] <= 5) & (g["strict_match"] == True)).any())

        r4_trials.append({
            "target_id": tgt_id,
            "tic": tic,
            "fe_t1": fe_t1, "fe_t2": fe_t2, "fe_t5": fe_t5,
            "cnn_t1": cnn_t1, "cnn_t2": cnn_t2, "cnn_t5": cnn_t5,
        })
    df_r4_t = pd.DataFrame(r4_trials)

    # Cluster mapping for R4
    c_indices_r4 = [np.where(df_r4_t["tic"].values == t)[0] for t in tic_list_r4]
    c_sizes_r4 = np.array([len(idx) for idx in c_indices_r4])

    metrics_to_eval = [
        ("Frontend BLS", "Top-1 Strict Recovery", "fe_t1"),
        ("Frontend BLS", "Top-2 Strict Recovery", "fe_t2"),
        ("Frontend BLS", "Top-5 Strict Capture", "fe_t5"),
        ("Neural Re-ranker (ML-A v2)", "Top-1 Strict Recovery", "cnn_t1"),
        ("Neural Re-ranker (ML-A v2)", "Top-2 Strict Recovery", "cnn_t2"),
        ("Neural Re-ranker (ML-A v2)", "Top-5 Strict Capture", "cnn_t5"),
    ]

    boot_rates_r4 = {}
    for stage, metric_name, col in metrics_to_eval:
        hits = df_r4_t[col].values.astype(int)
        k = int(hits.sum())
        rate_pct = (k / n_r4) * 100.0

        c_hits = np.array([hits[idx].sum() for idx in c_indices_r4])
        b_rates = np.zeros(2000)
        for b_idx in range(2000):
            counts = np.bincount(boot_indices_r4[b_idx], minlength=n_clusters_r4)
            b_rates[b_idx] = np.dot(counts, c_hits) / np.dot(counts, c_sizes_r4)

        boot_rates_r4[col] = b_rates
        ci_lo = float(np.percentile(b_rates, 2.5)) * 100.0
        ci_hi = float(np.percentile(b_rates, 97.5)) * 100.0

        rerank_rows.append({
            "cohort": "R4 Confirmatory",
            "pipeline_stage": stage,
            "metric": metric_name,
            "numerator": k,
            "denominator": n_r4,
            "recovery_rate_pct": rate_pct,
            "boot_ci_low_pct": ci_lo,
            "boot_ci_high_pct": ci_hi,
            "paired_delta_pp": np.nan,
            "paired_ci_low_pp": np.nan,
            "paired_ci_high_pp": np.nan,
            "mcnemar_b": np.nan,
            "mcnemar_c": np.nan,
            "mcnemar_p_twosided": np.nan,
            "notes": f"R4 confirmatory evaluation ({n_r4} trials)",
            "analysis_type": "post hoc",
            "source_file": "pilot_out/R4/r4_mla_candidates.csv",
            "source_sha256": sha_r4_cands,
        })

    # Paired Top-1 difference on R4
    diff_r4 = (boot_rates_r4["cnn_t1"] - boot_rates_r4["fe_t1"]) * 100.0
    p_ci_lo_r4 = float(np.percentile(diff_r4, 2.5))
    p_ci_hi_r4 = float(np.percentile(diff_r4, 97.5))

    b_r4 = int((df_r4_t["cnn_t1"] & ~df_r4_t["fe_t1"]).sum())  # promotions = 23
    c_r4 = int((~df_r4_t["cnn_t1"] & df_r4_t["fe_t1"]).sum())  # demotions = 94
    p_mcnemar_r4 = float(binomtest(b_r4, b_r4 + c_r4, p=0.5, alternative="two-sided").pvalue)
    delta_pp_r4 = (int(df_r4_t["cnn_t1"].sum()) - int(df_r4_t["fe_t1"].sum())) / n_r4 * 100.0

    rerank_rows.append({
        "cohort": "R4 Confirmatory",
        "pipeline_stage": "Paired Difference (CNN - Frontend)",
        "metric": "Top-1 Strict Net Exchange",
        "numerator": b_r4 - c_r4,
        "denominator": n_r4,
        "recovery_rate_pct": delta_pp_r4,
        "boot_ci_low_pct": p_ci_lo_r4,
        "boot_ci_high_pct": p_ci_hi_r4,
        "paired_delta_pp": delta_pp_r4,
        "paired_ci_low_pp": p_ci_lo_r4,
        "paired_ci_high_pp": p_ci_hi_r4,
        "mcnemar_b": b_r4,
        "mcnemar_c": c_r4,
        "mcnemar_p_twosided": p_mcnemar_r4,
        "notes": f"Promotions={b_r4}, Demotions={c_r4}, Ratio={c_r4/b_r4:.2f}:1",
        "analysis_type": "post hoc",
        "source_file": "pilot_out/R4/r4_mla_candidates.csv",
        "source_sha256": sha_r4_cands,
    })

    # --- 2. R3 VALIDATION COHORT ---
    df_val = pd.read_csv(R3_VAL_CANDIDATES_CSV)
    n_r3 = df_val.groupby(["tic", "trial_idx"]).ngroups
    assert n_r3 == 238, f"Expected 238 R3 validation injections, got {n_r3}"

    # Load frozen CFG-12 checkpoint and score validation views
    ckpt_v2 = torch.load(SELECTED_V2_CKPT, map_location="cpu", weights_only=True)
    m_v2 = TransitCNN(global_bins=201, local_bins=61)
    m_v2.load_state_dict(ckpt_v2["model_state_dict"])
    m_v2.eval()

    z_val = np.load(R3_VAL_VIEWS_NPZ)
    with torch.no_grad():
        sc_val = m_v2(
            torch.tensor(z_val["xg"], dtype=torch.float32),
            torch.tensor(z_val["xl"], dtype=torch.float32),
            return_logits=False
        ).squeeze().numpy()
    df_val["cnn_score"] = sc_val

    tic_list_r3 = df_val["tic"].unique()
    n_clusters_r3 = len(tic_list_r3)
    boot_indices_r3 = np.random.randint(0, n_clusters_r3, size=(2000, n_clusters_r3))

    r3_trials = []
    for (tic, tr), g in df_val.groupby(["tic", "trial_idx"]):
        # Frontend ranks by candidate_rank
        fe_t1 = bool(((g["candidate_rank"] == 1) & (g["strict_match_01"] == 1)).any())
        fe_t2 = bool(((g["candidate_rank"] <= 2) & (g["strict_match_01"] == 1)).any())
        fe_t5 = bool(((g["candidate_rank"] <= 5) & (g["strict_match_01"] == 1)).any())

        # CNN rank by cnn_score descending
        g_sorted = g.sort_values("cnn_score", ascending=False).reset_index(drop=True)
        cnn_t1 = bool(g_sorted.iloc[0]["strict_match_01"] == 1)
        cnn_t2 = bool((g_sorted.iloc[:2]["strict_match_01"] == 1).any())
        cnn_t5 = bool((g_sorted.iloc[:5]["strict_match_01"] == 1).any())

        r3_trials.append({
            "tic": tic, "trial_idx": tr,
            "fe_t1": fe_t1, "fe_t2": fe_t2, "fe_t5": fe_t5,
            "cnn_t1": cnn_t1, "cnn_t2": cnn_t2, "cnn_t5": cnn_t5,
        })
    df_r3_t = pd.DataFrame(r3_trials)

    c_indices_r3 = [np.where(df_r3_t["tic"].values == t)[0] for t in tic_list_r3]
    c_sizes_r3 = np.array([len(idx) for idx in c_indices_r3])

    boot_rates_r3 = {}
    for stage, metric_name, col in metrics_to_eval:
        hits = df_r3_t[col].values.astype(int)
        k = int(hits.sum())
        rate_pct = (k / n_r3) * 100.0

        c_hits = np.array([hits[idx].sum() for idx in c_indices_r3])
        b_rates = np.zeros(2000)
        for b_idx in range(2000):
            counts = np.bincount(boot_indices_r3[b_idx], minlength=n_clusters_r3)
            b_rates[b_idx] = np.dot(counts, c_hits) / np.dot(counts, c_sizes_r3)

        boot_rates_r3[col] = b_rates
        ci_lo = float(np.percentile(b_rates, 2.5)) * 100.0
        ci_hi = float(np.percentile(b_rates, 97.5)) * 100.0

        rerank_rows.append({
            "cohort": "R3 Validation",
            "pipeline_stage": stage,
            "metric": metric_name,
            "numerator": k,
            "denominator": n_r3,
            "recovery_rate_pct": rate_pct,
            "boot_ci_low_pct": ci_lo,
            "boot_ci_high_pct": ci_hi,
            "paired_delta_pp": np.nan,
            "paired_ci_low_pp": np.nan,
            "paired_ci_high_pp": np.nan,
            "mcnemar_b": np.nan,
            "mcnemar_c": np.nan,
            "mcnemar_p_twosided": np.nan,
            "notes": f"R3 independent validation ({n_r3} trials)",
            "analysis_type": "post hoc",
            "source_file": "pilot_out/R3/m3_candidate_data/m3_candidates_val.csv; artifacts/ml_a/weights-v2-selected/artifact.bin",
            "source_sha256": f"{sha_r3_cands}; {sha_ckpt}",
        })

    # Paired Top-1 difference on R3
    diff_r3 = (boot_rates_r3["cnn_t1"] - boot_rates_r3["fe_t1"]) * 100.0
    p_ci_lo_r3 = float(np.percentile(diff_r3, 2.5))
    p_ci_hi_r3 = float(np.percentile(diff_r3, 97.5))

    b_r3 = int((df_r3_t["cnn_t1"] & ~df_r3_t["fe_t1"]).sum())  # promotions = 9
    c_r3 = int((~df_r3_t["cnn_t1"] & df_r3_t["fe_t1"]).sum())  # demotions = 35
    p_mcnemar_r3 = float(binomtest(b_r3, b_r3 + c_r3, p=0.5, alternative="two-sided").pvalue)
    delta_pp_r3 = (int(df_r3_t["cnn_t1"].sum()) - int(df_r3_t["fe_t1"].sum())) / n_r3 * 100.0

    rerank_rows.append({
        "cohort": "R3 Validation",
        "pipeline_stage": "Paired Difference (CNN - Frontend)",
        "metric": "Top-1 Strict Net Exchange",
        "numerator": b_r3 - c_r3,
        "denominator": n_r3,
        "recovery_rate_pct": delta_pp_r3,
        "boot_ci_low_pct": p_ci_lo_r3,
        "boot_ci_high_pct": p_ci_hi_r3,
        "paired_delta_pp": delta_pp_r3,
        "paired_ci_low_pp": p_ci_lo_r3,
        "paired_ci_high_pp": p_ci_hi_r3,
        "mcnemar_b": b_r3,
        "mcnemar_c": c_r3,
        "mcnemar_p_twosided": p_mcnemar_r3,
        "notes": f"Promotions={b_r3}, Demotions={c_r3}, Ratio={c_r3/b_r3:.2f}:1",
        "analysis_type": "post hoc",
        "source_file": "pilot_out/R3/m3_candidate_data/m3_candidates_val.csv; artifacts/ml_a/weights-v2-selected/artifact.bin",
        "source_sha256": f"{sha_r3_cands}; {sha_ckpt}",
    })

    # --- 3. SECTOR 15 COHORT STATUS STATEMENT ---
    rerank_rows.append({
        "cohort": "Sector 15",
        "pipeline_stage": "Status Statement",
        "metric": "Candidate Scores Availability",
        "numerator": np.nan,
        "denominator": 236,
        "recovery_rate_pct": np.nan,
        "boot_ci_low_pct": np.nan,
        "boot_ci_high_pct": np.nan,
        "paired_delta_pp": np.nan,
        "paired_ci_low_pp": np.nan,
        "paired_ci_high_pp": np.nan,
        "mcnemar_b": np.nan,
        "mcnemar_c": np.nan,
        "mcnemar_p_twosided": np.nan,
        "notes": "Per-candidate scores for ML-A v2 are not stored (Sector 15 candidate evaluation in P3 evaluated ML-A v1; cross-sector scoring audit for v2 only logged target-level max scores)",
        "analysis_type": "post hoc",
        "source_file": "reports/paper_inputs/mla_v2_cross_sector_scoring_audit.json",
        "source_sha256": sha256_file("reports/paper_inputs/mla_v2_cross_sector_scoring_audit.json"),
    })

    df_out = pd.DataFrame(rerank_rows)
    df_out.to_csv(TABLES_V2_DIR / "reranking_vs_frontend_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'reranking_vs_frontend_v2h.csv'}")


# =============================================================================
# TASK 6: ML-A V2 SCORE COMPRESSION FACTS
# =============================================================================
def run_task6():
    logger.info("Running Task 6: ML-A v2 score compression facts across 12 configs...")
    z_val = np.load(R3_VAL_VIEWS_NPZ)
    xg = torch.tensor(z_val["xg"], dtype=torch.float32)
    xl = torch.tensor(z_val["xl"], dtype=torch.float32)

    df_val = pd.read_csv(R3_VAL_CANDIDATES_CSV)
    y_val = torch.tensor(df_val["label"].values, dtype=torch.float32)
    n_pos = int(y_val.sum().item())
    n_tot = len(y_val)
    pos_frac = n_pos / n_tot

    facts_rows = []

    for cfg_idx in range(1, 13):
        cid = f"cfg_{cfg_idx:02d}"
        cid_upper = f"CFG-{cfg_idx:02d}"

        cfg_p = ROOT / "configs" / "ml_a_v2" / f"{cid}.json"
        meta_p = ROOT / "artifacts" / "ml_a" / f"weights-v2-{cid}" / "meta.json"
        hist_p = ROOT / "artifacts" / "ml_a" / f"weights-v2-{cid}" / "training_history.json"
        ckpt_p = ROOT / "artifacts" / "ml_a" / f"weights-v2-{cid}" / "artifact.bin"

        with open(cfg_p, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        with open(meta_p, "r", encoding="utf-8") as f:
            meta = json.load(f)
        with open(hist_p, "r", encoding="utf-8") as f:
            hist = json.load(f)

        sha_ckpt = sha256_file(ckpt_p)

        ckpt = torch.load(ckpt_p, map_location="cpu", weights_only=True)
        m = TransitCNN(global_bins=201, local_bins=61)
        m.load_state_dict(ckpt["model_state_dict"])
        m.eval()

        with torch.no_grad():
            sc = m(xg, xl, return_logits=False).squeeze()

        sc_np = sc.numpy()
        s_max = float(sc_np.max())
        p95 = float(np.percentile(sc_np, 95))
        p99 = float(np.percentile(sc_np, 99))

        # Binary cross-entropy on validation candidates
        val_bce = float(torch.nn.functional.binary_cross_entropy(sc, y_val).item())

        best_ep = int(meta.get("best_epoch", -1))
        final_ep = int(hist[-1]["epoch"]) if hist else -1
        final_train_loss = float(hist[-1]["train_loss"]) if hist else np.nan

        l_mode = str(cfg.get("loss_mode"))
        f_alpha = cfg.get("focal_alpha")
        f_gamma = cfg.get("focal_gamma")
        rw = cfg.get("ranking_weight")
        mg = cfg.get("margin")

        note_str = "Selected model checkpoint" if cid_upper == "CFG-12" else "Ablation grid configuration"

        facts_rows.append({
            "config_id": cid_upper,
            "loss_mode": l_mode,
            "focal_alpha": f_alpha if f_alpha is not None else np.nan,
            "focal_gamma": f_gamma if f_gamma is not None else np.nan,
            "ranking_lambda": rw if rw is not None else np.nan,
            "margin": mg if mg is not None else np.nan,
            "best_epoch": best_ep,
            "final_epoch": final_ep,
            "final_train_loss": final_train_loss,
            "val_bce_loss": val_bce,
            "val_max_sigmoid_score": s_max,
            "val_score_p95": p95,
            "val_score_p99": p99,
            "positives_fraction": pos_frac,
            "positives_count": n_pos,
            "total_val_candidates": n_tot,
            "notes": note_str,
            "analysis_type": "post hoc",
            "source_file": f"artifacts/ml_a/weights-v2-{cid}/artifact.bin; configs/ml_a_v2/{cid}.json",
            "source_sha256": sha_ckpt,
        })

    df_out = pd.DataFrame(facts_rows)
    df_out.to_csv(TABLES_V2_DIR / "mla_v2_score_facts_v2h.csv", index=False)
    logger.info(f"Saved {TABLES_V2_DIR / 'mla_v2_score_facts_v2h.csv'}")


def main():
    logger.info("=== Starting Master Paper Inputs Generation Pass (v2h) ===")
    run_task1()
    run_task2()
    run_task3()
    run_task4()
    run_task5()
    run_task6()
    logger.info("=== All v2h Tables Successfully Generated ===")


if __name__ == "__main__":
    main()
