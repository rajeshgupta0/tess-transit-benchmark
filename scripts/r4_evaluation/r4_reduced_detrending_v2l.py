"""
scripts/r4_evaluation/r4_reduced_detrending_v2l.py
==================================================
Exploratory, post hoc evaluation:
Recomputes paired unmasked vs. masked (0.5 d biweight, oracle mask half-width 0.6 * T14)
comparisons using the SAME threshold for both arms:
  (a) B2 floor-rule 5% (protocol_round): BLS = 6.297122, TLS = 9.302218 (computed from B2 cal controls)
  (b) Nominal frozen thresholds: BLS = 6.297122, TLS = 8.063254 (separate labeled table)
Also computes:
  - Descriptive T14-binned recovery table (T14 < 0.1, 0.1-0.2, 0.2-0.3, >= 0.3 d) + T14/window ratio
  - Empty-mask invariance verification on 20 un-injected R4 control light curves
  - Library versions via importlib.metadata (no hardcoded fallback literals)
"""

import importlib.metadata
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from tb import preprocess

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("r4_reduced_detrending_v2l")

ANALYSIS_LABEL = "exploratory, post hoc; protocol 4.2 specifies 0.5 d unmasked"

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
UNIFIED_CSV = REPO_ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
B2_CAL_CSV = REPO_ROOT / "reports" / "paper_inputs" / "posthoc" / "b2_calibration_scores_posthoc.csv"
R4_MANIFEST_CSV = REPO_ROOT / "reports" / "r4_acquisition" / "r4_target_manifest.csv"
LC_DIR = REPO_ROOT / "pilot_out" / "R4" / "lc"
OUT_DIR = REPO_ROOT / "reports" / "r4_evaluation" / "exploratory_detrending"
MASKED_TRIALS_CSV = OUT_DIR / "r4_masked_trials.csv"

TLS_FROZEN_NOMINAL = 8.063254
BLS_NOMINAL_CHECK = 6.297122
WINDOW_DAYS = 0.5


def cluster_bootstrap_paired_delta(df, group_col, mask_m, mask_u, n_boot=2000, seed=20261108):
    rng = np.random.default_rng(seed)
    unique_groups = df[group_col].unique()
    k = len(unique_groups)

    group_data = {}
    for g, sub_idx in df.groupby(group_col).groups.items():
        idx_arr = np.asarray(list(sub_idx), dtype=int)
        group_data[g] = (int(mask_m[idx_arr].sum()), int(mask_u[idx_arr].sum()), len(idx_arr))

    deltas = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        sample_g = rng.choice(unique_groups, size=k, replace=True)
        m_sum = sum(group_data[g][0] for g in sample_g)
        u_sum = sum(group_data[g][1] for g in sample_g)
        n_sum = sum(group_data[g][2] for g in sample_g)
        deltas[i] = (m_sum - u_sum) / n_sum

    return float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))


def compute_paired_rows(df, comparisons, label_prefix):
    rows = []
    n = len(df)
    for det, metric, mask_m, mask_u in comparisons:
        u_hits = int(mask_u.sum())
        m_hits = int(mask_m.sum())
        u_rate = u_hits / n
        m_rate = m_hits / n
        delta = m_rate - u_rate

        b = int((mask_m & ~mask_u).sum())
        c = int((~mask_m & mask_u).sum())
        mcnemar_p = float(binomtest(b, b + c, p=0.5, alternative="two-sided").pvalue) if (b + c) > 0 else 1.0
        ci_l, ci_u = cluster_bootstrap_paired_delta(df, "tic_id", mask_m, mask_u, n_boot=2000, seed=20261108)

        rows.append({
            "threshold_regime": label_prefix,
            "detector": det,
            "metric": metric,
            "n_total": n,
            "unmasked_count": u_hits,
            "unmasked_pct": u_rate * 100.0,
            "masked_count": m_hits,
            "masked_pct": m_rate * 100.0,
            "delta_pp": delta * 100.0,
            "delta_ci_lower_pp": ci_l * 100.0,
            "delta_ci_upper_pp": ci_u * 100.0,
            "mcnemar_b": b,
            "mcnemar_c": c,
            "mcnemar_p": mcnemar_p,
            "bootstrap_replicates": 2000,
            "bootstrap_seed": 20261108,
            "analysis_type": ANALYSIS_LABEL,
        })
    return pd.DataFrame(rows)


def run_empty_mask_control_check(n_controls=20):
    df_man = pd.read_csv(R4_MANIFEST_CSV)
    ctrls = df_man[df_man["acquisition_role"].isin(["R4_CALIBRATION_CONTROL", "R4_EVALUATION_CONTROL"])].sort_values("tic_id").head(n_controls)
    cfg_det = {
        "detrend": {
            "method": "biweight",
            "window_days": WINDOW_DAYS,
            "break_tolerance_days": 0.5,
            "edge_cutoff_days": 0.0,
        }
    }
    max_diffs = []
    checked_tics = []
    for _, row in ctrls.iterrows():
        npz_p = LC_DIR / row["npz_file"]
        z = np.load(npz_p, allow_pickle=True)
        t_clean, f_clean = preprocess.clean(z["time"], z["flux"], upper_clip_sigma=5.0)
        td_none, fd_none, _ = preprocess.detrend(t_clean, f_clean, cfg_det, transit_mask=None)
        empty_mask = np.zeros(len(t_clean), dtype=bool)
        td_empty, fd_empty, _ = preprocess.detrend(t_clean, f_clean, cfg_det, transit_mask=empty_mask)
        diff_flux = float(np.max(np.abs(fd_none - fd_empty)))
        diff_time = float(np.max(np.abs(td_none - td_empty)))
        max_diffs.append(max(diff_flux, diff_time))
        checked_tics.append(int(row["tic_id"]))
    return {
        "n_controls_checked": len(checked_tics),
        "tic_ids_checked": checked_tics,
        "max_abs_flux_or_time_diff": float(max(max_diffs)) if max_diffs else None,
        "all_diffs_max": [float(x) for x in max_diffs],
    }


def main():
    logger.info("Loading masked trials and unified unmasked ledger...")
    df_m = pd.read_csv(MASKED_TRIALS_CSV)
    df_u = pd.read_csv(UNIFIED_CSV)
    df_acc = df_u[df_u["attempt_status"] == "ACCEPTED"].copy()
    assert len(df_m) == 478 and len(df_acc) == 478

    # Compute B2 floor-rule 5% (protocol_round k_fa = round(539 * 0.05) = 27) thresholds from B2 cal scores
    df_cal = pd.read_csv(B2_CAL_CSV)
    s_bls = np.sort(df_cal["bls_sde"].dropna().values)
    s_tls = np.sort(df_cal["tls_sde"].dropna().values)
    k_fa = int(np.round(len(s_bls) * 0.05))
    tau_bls_b2 = float(s_bls[len(s_bls) - k_fa])
    tau_tls_b2 = float(s_tls[len(s_tls) - k_fa])
    logger.info(f"B2 protocol_round 5% thresholds (k_fa={k_fa}): BLS={tau_bls_b2:.6f}, TLS={tau_tls_b2:.6f}")

    # Merge to guarantee alignment on injection_id
    df = pd.merge(
        df_m,
        df_acc[["injection_id", "bls_period", "bls_sde", "bls_strict_top1", "tls_period", "tls_sde", "tls_strict_top1"]],
        on="injection_id",
        how="inner",
    )
    assert len(df) == 478

    # Period-only top1 flags
    bls_top1_u = df["bls_strict_top1"].astype(bool).values
    bls_top1_m = df["bls_strict_top1_masked"].astype(bool).values
    tls_top1_u = df["tls_strict_top1"].astype(bool).values
    tls_top1_m = df["tls_strict_top1_masked"].astype(bool).values

    # (a) B2 floor-rule 5% (same threshold on both arms: BLS 6.297122, TLS 9.302218)
    bls_b2_u = bls_top1_u & (df["bls_sde"].values >= tau_bls_b2)
    bls_b2_m = bls_top1_m & (df["bls_sde_masked"].values >= tau_bls_b2)
    tls_b2_u = tls_top1_u & (df["tls_sde"].values >= tau_tls_b2)
    tls_b2_m = tls_top1_m & (df["tls_sde_masked"].values >= tau_tls_b2)

    df_paired_b2 = compute_paired_rows(
        df,
        [
            ("BLS", "Raw Top-1", bls_top1_m, bls_top1_u),
            ("BLS", f"Matched-5% B2 Floor-Rule (tau={tau_bls_b2:.6f})", bls_b2_m, bls_b2_u),
            ("TLS", "Raw Top-1", tls_top1_m, tls_top1_u),
            ("TLS", f"Matched-5% B2 Floor-Rule (tau={tau_tls_b2:.6f})", tls_b2_m, tls_b2_u),
        ],
        "B2 floor-rule 5% (protocol_round)",
    )
    out_b2 = OUT_DIR / "r4_detrending_paired_b2matched_v2l.csv"
    df_paired_b2.to_csv(out_b2, index=False)
    logger.info(f"Saved {out_b2}")

    # (b) Nominal frozen thresholds (BLS 6.297122, TLS 8.063254) as separate labeled table
    bls_nom_u = bls_top1_u & (df["bls_sde"].values >= BLS_NOMINAL_CHECK)
    bls_nom_m = bls_top1_m & (df["bls_sde_masked"].values >= BLS_NOMINAL_CHECK)
    tls_nom_u = tls_top1_u & (df["tls_sde"].values >= TLS_FROZEN_NOMINAL)
    tls_nom_m = tls_top1_m & (df["tls_sde_masked"].values >= TLS_FROZEN_NOMINAL)

    df_paired_nom = compute_paired_rows(
        df,
        [
            ("BLS", f"Nominal Threshold (tau={BLS_NOMINAL_CHECK:.6f})", bls_nom_m, bls_nom_u),
            ("TLS", f"Nominal Frozen Threshold (tau={TLS_FROZEN_NOMINAL:.6f})", tls_nom_m, tls_nom_u),
        ],
        "Nominal frozen thresholds (BLS 6.297122, TLS 8.063254)",
    )
    out_nom = OUT_DIR / "r4_detrending_paired_nominal_v2l.csv"
    df_paired_nom.to_csv(out_nom, index=False)
    logger.info(f"Saved {out_nom}")

    # Descriptive T14 bin table
    t14 = df["true_duration"].values
    t14_bins = [
        ("T14 < 0.1 d", t14 < 0.1),
        ("0.1 <= T14 < 0.2 d", (t14 >= 0.1) & (t14 < 0.2)),
        ("0.2 <= T14 < 0.3 d", (t14 >= 0.2) & (t14 < 0.3)),
        ("T14 >= 0.3 d", t14 >= 0.3),
    ]
    bin_rows = []
    for bin_label, bmask in t14_bins:
        n_bin = int(bmask.sum())
        ratios = t14[bmask] / WINDOW_DAYS
        for det, t1_u, t1_m, g_u, g_m, tau_val in [
            ("BLS", bls_top1_u, bls_top1_m, bls_b2_u, bls_b2_m, tau_bls_b2),
            ("TLS", tls_top1_u, tls_top1_m, tls_b2_u, tls_b2_m, tau_tls_b2),
        ]:
            k_t1_u = int((t1_u & bmask).sum())
            k_t1_m = int((t1_m & bmask).sum())
            k_g_u = int((g_u & bmask).sum())
            k_g_m = int((g_m & bmask).sum())
            bin_rows.append({
                "t14_bin": bin_label,
                "n_injections": n_bin,
                "t14_window_ratio_min": float(ratios.min()),
                "t14_window_ratio_median": float(np.median(ratios)),
                "t14_window_ratio_max": float(ratios.max()),
                "detector": det,
                "matched5_threshold_tau": tau_val,
                "raw_top1_unmasked_count": k_t1_u,
                "raw_top1_unmasked_pct": k_t1_u / n_bin * 100.0,
                "raw_top1_masked_count": k_t1_m,
                "raw_top1_masked_pct": k_t1_m / n_bin * 100.0,
                "raw_top1_delta_pp": (k_t1_m - k_t1_u) / n_bin * 100.0,
                "matched5_unmasked_count": k_g_u,
                "matched5_unmasked_pct": k_g_u / n_bin * 100.0,
                "matched5_masked_count": k_g_m,
                "matched5_masked_pct": k_g_m / n_bin * 100.0,
                "matched5_delta_pp": (k_g_m - k_g_u) / n_bin * 100.0,
                "analysis_type": ANALYSIS_LABEL,
            })

    df_bins = pd.DataFrame(bin_rows)
    out_bins = OUT_DIR / "r4_detrending_t14_bins_v2l.csv"
    df_bins.to_csv(out_bins, index=False)
    logger.info(f"Saved {out_bins}")

    # Run empty-mask check on 20 controls
    logger.info("Running empty-mask detrending check on 20 control light curves...")
    empty_check = run_empty_mask_control_check(n_controls=20)
    logger.info(f"Empty-mask 20-control max abs diff = {empty_check['max_abs_flux_or_time_diff']}")

    # Library versions strictly from importlib.metadata
    pkgs = ["numpy", "scipy", "pandas", "astropy", "transitleastsquares", "wotan"]
    lib_versions = {"python": sys.version}
    for pkg in pkgs:
        lib_versions[pkg] = importlib.metadata.version(pkg)

    # Read prior summary runtime
    prev_summary_path = OUT_DIR / "r4_detrending_summary.json"
    prev_runtime = None
    if prev_summary_path.exists():
        prev_runtime = json.loads(prev_summary_path.read_text(encoding="utf-8")).get("total_runtime_seconds")

    summary = {
        "analysis_type": ANALYSIS_LABEL,
        "total_injections_evaluated": len(df),
        "masked_sweep_runtime_seconds": prev_runtime,
        "mask_definition": {
            "half_width": "0.6 * T14",
            "total_window": "1.2 * T14",
            "formula": "abs((t - t0 + 0.5*P) % P - 0.5*P) <= 0.6 * T14",
        },
        "thresholds_used": {
            "b2_floor_rule_5pct": {
                "bls_threshold": tau_bls_b2,
                "tls_threshold": tau_tls_b2,
                "source": "B2 calibration controls protocol_round (k_fa=round(539*0.05)=27)",
            },
            "nominal_frozen": {
                "bls_threshold": BLS_NOMINAL_CHECK,
                "tls_threshold": TLS_FROZEN_NOMINAL,
                "source": "Protocol nominal frozen TLS threshold (8.063254) and BLS nominal check (6.297122)",
            },
        },
        "empty_mask_control_verification": empty_check,
        "library_versions": lib_versions,
        "library_versions_source": "importlib.metadata.version",
    }
    out_json = OUT_DIR / "r4_detrending_summary_v2l.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info(f"Saved {out_json}")

    print("\n=== B2 FLOOR-RULE 5% PAIRED RESULTS ===")
    print(df_paired_b2[["detector", "metric", "unmasked_count", "masked_count", "delta_pp", "delta_ci_lower_pp", "delta_ci_upper_pp", "mcnemar_b", "mcnemar_c", "mcnemar_p"]].to_string(index=False))
    print("\n=== NOMINAL FROZEN THRESHOLDS PAIRED RESULTS ===")
    print(df_paired_nom[["detector", "metric", "unmasked_count", "masked_count", "delta_pp", "delta_ci_lower_pp", "delta_ci_upper_pp", "mcnemar_b", "mcnemar_c", "mcnemar_p"]].to_string(index=False))
    print("\n=== T14 BINNED RESULTS ===")
    print(df_bins[["t14_bin", "n_injections", "t14_window_ratio_median", "detector", "raw_top1_unmasked_count", "raw_top1_masked_count", "raw_top1_delta_pp", "matched5_unmasked_count", "matched5_masked_count", "matched5_delta_pp"]].to_string(index=False))


if __name__ == "__main__":
    main()
