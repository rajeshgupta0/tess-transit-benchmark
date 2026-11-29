#!/usr/bin/env python3
"""
scripts/paper_inputs/generate_results_v2o.py
==========================================
Generate Version 2o (EXPLORATORY) post hoc detrending sweep tables from cached
per-setting results (`reports/r4_evaluation/exploratory_detrending/v2o_cache_*.csv`),
WITHOUT modifying any frozen/hashed files or v2m/v2n outputs.

Outputs (*_v2o):
  - reports/r4_evaluation/exploratory_detrending/r4_detrending_baseline_parity_v2o.csv
  - reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv
  - reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_raw_v2o.csv
  - reports/r4_evaluation/exploratory_detrending/r4_detrending_detector_contrasts_v2o.csv
  - reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2o.csv
  - reports/r4_evaluation/exploratory_detrending/r4_detrending_control_far_v2o.csv
  - reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv
"""

from __future__ import annotations

import datetime
import hashlib
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("generate_results_v2o")

REPO_ROOT = Path(__file__).resolve().parents[2]
SWEEP_DIR = REPO_ROOT / "reports" / "r4_evaluation" / "exploratory_detrending"
TABLES_V2_DIR = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2"
UNIFIED_CSV = REPO_ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
MANIFEST_CSV = SWEEP_DIR / "v2o_cache_manifest.csv"
LEDGER_V2M_CSV = TABLES_V2_DIR / "protocol_deviation_ledger_v2m.csv"

SETTING_ORDER = [
    "W03_unmasked",
    "W05_unmasked",
    "W10_unmasked",
    "W20_unmasked",
    "W05_masked",
    "W10_masked",
]
TARGET_FARS = [0.01, 0.025, 0.05, 0.10]
FROZEN_NOMINAL = {"BLS": 6.300236557065591, "TLS": 8.06325393144518, "ML-A v2": 0.7550724744796753}
T14_BINS = [
    ("<0.05 d", lambda d: d < 0.05),
    ("0.05-0.1 d", lambda d: (d >= 0.05) & (d < 0.10)),
    ("0.1-0.2 d", lambda d: (d >= 0.10) & (d <= 0.20)),
    (">0.2 d", lambda d: d > 0.20),
]
N_BOOT = 2000
BOOT_SEED = 20261108


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def cp_interval(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    ci = binomtest(int(k), int(n)).proportion_ci(confidence_level=1.0 - alpha, method="exact")
    return float(ci.low), float(ci.high)


def holm_adjust(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adj = [0.0] * m
    cum_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        val = min(1.0, (m - rank) * float(p_val))
        cum_max = max(cum_max, val)
        adj[orig_idx] = cum_max
    return adj


def cluster_boot_rate_ci(tic_ids: np.ndarray, hits: np.ndarray, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    df_tmp = pd.DataFrame({"tic": tic_ids, "hit": hits.astype(int)})
    groups = [(sub["hit"].sum(), len(sub)) for _, sub in df_tmp.groupby("tic", sort=True)]
    k_arr = np.array([g[0] for g in groups], dtype=float)
    n_arr = np.array([g[1] for g in groups], dtype=float)
    m = len(groups)
    idx = rng.integers(0, m, size=(n_boot, m))
    rates = k_arr[idx].sum(axis=1) / n_arr[idx].sum(axis=1)
    return float(np.percentile(rates, 2.5) * 100.0), float(np.percentile(rates, 97.5) * 100.0)


def cluster_boot_paired_diff_ci(tic_ids: np.ndarray, h1: np.ndarray, h2: np.ndarray, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    df_tmp = pd.DataFrame({"tic": tic_ids, "h1": h1.astype(int), "h2": h2.astype(int)})
    groups = [(sub["h1"].sum() - sub["h2"].sum(), len(sub)) for _, sub in df_tmp.groupby("tic", sort=True)]
    d_arr = np.array([g[0] for g in groups], dtype=float)
    n_arr = np.array([g[1] for g in groups], dtype=float)
    m = len(groups)
    idx = rng.integers(0, m, size=(n_boot, m))
    deltas = d_arr[idx].sum(axis=1) / n_arr[idx].sum(axis=1)
    return float(np.percentile(deltas, 2.5) * 100.0), float(np.percentile(deltas, 97.5) * 100.0)


def exact_mcnemar(h1: np.ndarray, h2: np.ndarray) -> tuple[int, int, float]:
    a1 = h1.astype(bool)
    a2 = h2.astype(bool)
    b = int((a1 & ~a2).sum())
    c = int((~a1 & a2).sum())
    p = float(binomtest(b, b + c, p=0.5, alternative="two-sided").pvalue) if (b + c) > 0 else 1.0
    return b, c, p


def det_cols(det: str) -> tuple[str, str]:
    if det == "BLS":
        return "bls_sde", "bls_strict_top1"
    if det == "TLS":
        return "tls_sde", "tls_strict_top1"
    return "mla_score", "mla_strict_top1"


def quantile_tau(scores_cal: np.ndarray, tf: float, rule: str) -> tuple[float, int]:
    s = np.sort(scores_cal)
    n = len(s)
    k = int(round(n * tf)) if rule == "protocol_round" else int(np.floor(n * tf))
    tau = float(s[-1] if k == 0 else s[n - k])
    k_fa = int((s >= tau).sum())
    return tau, k_fa


def main() -> None:
    caches: dict[str, pd.DataFrame] = {}
    cache_shas: dict[str, str] = {}
    for sname in SETTING_ORDER:
        p = SWEEP_DIR / f"v2o_cache_{sname}.csv"
        assert p.exists(), f"Missing cache file: {p}"
        caches[sname] = pd.read_csv(p)
        cache_shas[sname] = sha256_file(p)

    # 1. Baseline 0.5 d unmasked tolerance-0 parity check
    df_u = pd.read_csv(UNIFIED_CSV)
    acc_u = df_u[df_u["attempt_status"] == "ACCEPTED"].reset_index(drop=True)
    df05 = caches["W05_unmasked"]
    inj05 = df05[df05["cohort"] == "R4_INJECTION"].reset_index(drop=True)
    b2c05 = df05[df05["cohort"] == "B2_CAL"]

    tau_bls_05, _ = quantile_tau(b2c05["bls_sde"].to_numpy(float), 0.05, "protocol_round")
    bls_raw_05 = int(inj05["bls_strict_top1"].astype(bool).sum())
    bls_m5_05 = int((inj05["bls_strict_top1"].astype(bool) & (inj05["bls_sde"] >= tau_bls_05)).sum())
    tls_raw_05 = int(inj05["tls_strict_top1"].astype(bool).sum())
    mla_raw_05 = int(inj05["mla_strict_top1"].astype(bool).sum())

    parity_rows = [
        {"check": "W05_unmasked BLS Raw Top-1", "computed": bls_raw_05, "expected_frozen": int(acc_u["bls_strict_top1"].astype(bool).sum()), "abs_diff": abs(bls_raw_05 - int(acc_u["bls_strict_top1"].astype(bool).sum())), "tolerance": 0, "status": "PASS" if bls_raw_05 == 261 else "FAIL"},
        {"check": "W05_unmasked BLS Matched-5% (protocol_round)", "computed": bls_m5_05, "expected_frozen": 173, "abs_diff": abs(bls_m5_05 - 173), "tolerance": 0, "status": "PASS" if bls_m5_05 == 173 else "FAIL"},
        {"check": "W05_unmasked TLS Raw Top-1", "computed": tls_raw_05, "expected_frozen": int(acc_u["tls_strict_top1"].astype(bool).sum()), "abs_diff": abs(tls_raw_05 - int(acc_u["tls_strict_top1"].astype(bool).sum())), "tolerance": 0, "status": "PASS" if tls_raw_05 == 232 else "FAIL"},
        {"check": "W05_unmasked ML-A v2 Raw Top-1", "computed": mla_raw_05, "expected_frozen": int(acc_u["mla_strict_top1"].astype(bool).sum()), "abs_diff": abs(mla_raw_05 - int(acc_u["mla_strict_top1"].astype(bool).sum())), "tolerance": 0, "status": "PASS" if mla_raw_05 == 191 else "FAIL"},
    ]
    df_parity = pd.DataFrame(parity_rows)
    parity_path = SWEEP_DIR / "r4_detrending_baseline_parity_v2o.csv"
    df_parity.to_csv(parity_path, index=False)
    print("=== BASELINE 0.5d UNMASKED PARITY CHECK (TOLERANCE 0) ===")
    print(df_parity.to_string(index=False))
    assert all(r["status"] == "PASS" for r in parity_rows), "Baseline parity check FAILED!"

    # Precompute hit vectors per (setting, detector, tf)
    inj_by_set = {s: caches[s][caches[s]["cohort"] == "R4_INJECTION"].reset_index(drop=True) for s in SETTING_ORDER}
    b2c_by_set = {s: caches[s][caches[s]["cohort"] == "B2_CAL"].reset_index(drop=True) for s in SETTING_ORDER}
    b2e_by_set = {s: caches[s][caches[s]["cohort"] == "B2_EVAL"].reset_index(drop=True) for s in SETTING_ORDER}
    r4c_by_set = {s: caches[s][caches[s]["cohort"] == "R4_CAL"].reset_index(drop=True) for s in SETTING_ORDER}
    r4e_by_set = {s: caches[s][caches[s]["cohort"] == "R4_EVAL"].reset_index(drop=True) for s in SETTING_ORDER}

    # Check identical injection IDs across all 6 settings
    base_ids = inj_by_set["W05_unmasked"]["item_id"].tolist()
    base_tics = inj_by_set["W05_unmasked"]["tic_id"].to_numpy(int)
    for s in SETTING_ORDER:
        assert inj_by_set[s]["item_id"].tolist() == base_ids

    hits_pr: dict[tuple[str, str, float], np.ndarray] = {}
    taus_pr: dict[tuple[str, str, float], float] = {}
    hits_raw: dict[tuple[str, str], np.ndarray] = {}

    sweep_rows = []
    non_base_indices = []
    non_base_pvals = []

    for s in SETTING_ORDER:
        df_i = inj_by_set[s]
        df_bc = b2c_by_set[s]
        df_be = b2e_by_set[s]
        w_val = float(df_i["window_days"].iloc[0])
        m_val = bool(df_i["masked"].iloc[0])
        src_rel = f"reports/r4_evaluation/exploratory_detrending/v2o_cache_{s}.csv"
        src_sha = cache_shas[s]

        for det in ["BLS", "TLS", "ML-A v2"]:
            sc_col, top1_col = det_cols(det)
            raw_vec = df_i[top1_col].astype(bool).to_numpy()
            hits_raw[(s, det)] = raw_vec

            for tf in TARGET_FARS:
                tau_r, cal_k_r = quantile_tau(df_bc[sc_col].to_numpy(float), tf, "protocol_round")
                eval_k_r = int((df_be[sc_col].to_numpy(float) >= tau_r).sum())
                hit_vec = raw_vec & (df_i[sc_col].to_numpy(float) >= tau_r)
                hits_pr[(s, det, tf)] = hit_vec
                taus_pr[(s, det, tf)] = tau_r

                tau_f, _ = quantile_tau(df_bc[sc_col].to_numpy(float), tf, "v2h_floor")
                hit_vec_f = raw_vec & (df_i[sc_col].to_numpy(float) >= tau_f)

                k_hits = int(hit_vec.sum())
                n_tot = len(hit_vec)
                rate_pct = k_hits / n_tot * 100.0
                ci_lo, ci_hi = cluster_boot_rate_ci(base_tics, hit_vec)

                row_idx = len(sweep_rows)
                sweep_rows.append({
                    "setting": s,
                    "window_days": w_val,
                    "masked": m_val,
                    "detector": det,
                    "target_far": tf,
                    "target_far_pct": tf * 100.0,
                    "tau_protocol_round": tau_r,
                    "b2_cal_fa": cal_k_r,
                    "b2_cal_far_pct": cal_k_r / len(df_bc) * 100.0,
                    "b2_eval_fa": eval_k_r,
                    "b2_eval_far_pct": eval_k_r / len(df_be) * 100.0,
                    "k_hits": k_hits,
                    "n_total": n_tot,
                    "rate_pct": rate_pct,
                    "boot_ci_lo_pct": ci_lo,
                    "boot_ci_hi_pct": ci_hi,
                    "baseline_05u_k_hits": 0,
                    "baseline_05u_rate_pct": 0.0,
                    "delta_vs_05u_pp": 0.0,
                    "delta_ci_lo_pp": 0.0,
                    "delta_ci_hi_pp": 0.0,
                    "mcnemar_b": 0,
                    "mcnemar_c": 0,
                    "mcnemar_p": 1.0,
                    "holm_p": 1.0,
                    "holm_family_size": 0,
                    "tau_v2h_floor": tau_f,
                    "k_hits_v2h_floor": int(hit_vec_f.sum()),
                    "rate_v2h_floor_pct": float(hit_vec_f.sum() / n_tot * 100.0),
                    "analysis_type": "EXPLORATORY (post hoc; Protocol 4.2 specifies 0.5 d unmasked)",
                    "source_file": f"{src_rel}; reports/r4_evaluation/exploratory_detrending/v2o_cache_W05_unmasked.csv",
                    "source_sha256": f"{src_sha}; {cache_shas['W05_unmasked']}",
                })

    # Compute paired diffs vs W05_unmasked and Holm across all 60 non-baseline matched-FAR comparisons
    for idx, row in enumerate(sweep_rows):
        s, det, tf = row["setting"], row["detector"], row["target_far"]
        hv = hits_pr[(s, det, tf)]
        bv = hits_pr[("W05_unmasked", det, tf)]
        row["baseline_05u_k_hits"] = int(bv.sum())
        row["baseline_05u_rate_pct"] = float(bv.sum() / len(bv) * 100.0)
        row["delta_vs_05u_pp"] = row["rate_pct"] - row["baseline_05u_rate_pct"]
        if s == "W05_unmasked":
            row["delta_ci_lo_pp"], row["delta_ci_hi_pp"] = 0.0, 0.0
            row["mcnemar_b"], row["mcnemar_c"], row["mcnemar_p"] = 0, 0, 1.0
            row["holm_p"] = np.nan
            row["holm_family_size"] = 60
        else:
            d_lo, d_hi = cluster_boot_paired_diff_ci(base_tics, hv, bv)
            b, c, p = exact_mcnemar(hv, bv)
            row["delta_ci_lo_pp"], row["delta_ci_hi_pp"] = d_lo, d_hi
            row["mcnemar_b"], row["mcnemar_c"], row["mcnemar_p"] = b, c, p
            row["holm_family_size"] = 60
            non_base_indices.append(idx)
            non_base_pvals.append(p)

    holm_adj = holm_adjust(non_base_pvals)
    for idx, hp in zip(non_base_indices, holm_adj):
        sweep_rows[idx]["holm_p"] = hp

    df_sweep = pd.DataFrame(sweep_rows)
    sweep_path = SWEEP_DIR / "r4_detrending_sweep_recovery_v2o.csv"
    df_sweep.to_csv(sweep_path, index=False)
    logger.info(f"Saved {sweep_path} ({len(df_sweep)} rows, Holm family size={len(non_base_indices)})")

    # Raw Top-1 sweep summary (18 rows, Holm family size=15)
    raw_rows = []
    raw_idx_list, raw_p_list = [], []
    for s in SETTING_ORDER:
        df_i = inj_by_set[s]
        w_val, m_val = float(df_i["window_days"].iloc[0]), bool(df_i["masked"].iloc[0])
        for det in ["BLS", "TLS", "ML-A v2"]:
            hv = hits_raw[(s, det)]
            bv = hits_raw[("W05_unmasked", det)]
            ci_lo, ci_hi = cluster_boot_rate_ci(base_tics, hv)
            b, c, p = exact_mcnemar(hv, bv)
            d_lo, d_hi = (0.0, 0.0) if s == "W05_unmasked" else cluster_boot_paired_diff_ci(base_tics, hv, bv)
            r_idx = len(raw_rows)
            raw_rows.append({
                "setting": s, "window_days": w_val, "masked": m_val, "detector": det,
                "k_hits": int(hv.sum()), "n_total": len(hv), "rate_pct": float(hv.sum() / len(hv) * 100.0),
                "boot_ci_lo_pct": ci_lo, "boot_ci_hi_pct": ci_hi,
                "delta_vs_05u_pp": float((hv.sum() - bv.sum()) / len(hv) * 100.0),
                "delta_ci_lo_pp": d_lo, "delta_ci_hi_pp": d_hi,
                "mcnemar_b": b, "mcnemar_c": c, "mcnemar_p": p,
                "holm_p": np.nan if s == "W05_unmasked" else 0.0,
                "holm_family_size": 15,
                "analysis_type": "EXPLORATORY",
                "source_file": f"reports/r4_evaluation/exploratory_detrending/v2o_cache_{s}.csv",
                "source_sha256": cache_shas[s],
            })
            if s != "W05_unmasked":
                raw_idx_list.append(r_idx)
                raw_p_list.append(p)
    for r_idx, hp in zip(raw_idx_list, holm_adjust(raw_p_list)):
        raw_rows[r_idx]["holm_p"] = hp
    df_raw = pd.DataFrame(raw_rows)
    raw_path = SWEEP_DIR / "r4_detrending_sweep_raw_v2o.csv"
    df_raw.to_csv(raw_path, index=False)

    # 5a. Per-setting detector contrasts at matched 5% (protocol_round): BLS vs TLS, ML-A v2 vs BLS
    contrast_rows = []
    c_pvals = []
    for s in SETTING_ORDER:
        df_i = inj_by_set[s]
        w_val, m_val = float(df_i["window_days"].iloc[0]), bool(df_i["masked"].iloc[0])
        h_bls = hits_pr[(s, "BLS", 0.05)]
        h_tls = hits_pr[(s, "TLS", 0.05)]
        h_mla = hits_pr[(s, "ML-A v2", 0.05)]
        ranking_pairs = sorted(
            [("BLS", int(h_bls.sum())), ("TLS", int(h_tls.sum())), ("ML-A v2", int(h_mla.sum()))],
            key=lambda x: -x[1],
        )
        ranking_str = " > ".join(f"{d} ({k})" for d, k in ranking_pairs)

        for cname, d1, v1, d2, v2 in [
            ("BLS vs TLS", "BLS", h_bls, "TLS", h_tls),
            ("ML-A v2 vs BLS", "ML-A v2", h_mla, "BLS", h_bls),
        ]:
            k1, k2 = int(v1.sum()), int(v2.sum())
            d_lo, d_hi = cluster_boot_paired_diff_ci(base_tics, v1, v2)
            b, c, p = exact_mcnemar(v1, v2)
            c_pvals.append(p)
            contrast_rows.append({
                "setting": s, "window_days": w_val, "masked": m_val,
                "contrast": cname, "det1": d1, "det2": d2,
                "k_det1": k1, "k_det2": k2, "n_total": len(v1),
                "det1_rate_pct": k1 / len(v1) * 100.0,
                "det2_rate_pct": k2 / len(v2) * 100.0,
                "delta_pp": (k1 - k2) / len(v1) * 100.0,
                "boot_ci_lo_pp": d_lo, "boot_ci_hi_pp": d_hi,
                "mcnemar_b": b, "mcnemar_c": c, "mcnemar_p": p,
                "holm_p": 0.0, "holm_family_size": 12,
                "ranking_matched5": ranking_str,
                "analysis_type": "EXPLORATORY",
                "source_file": f"reports/r4_evaluation/exploratory_detrending/v2o_cache_{s}.csv",
                "source_sha256": cache_shas[s],
            })
    for row, hp in zip(contrast_rows, holm_adjust(c_pvals)):
        row["holm_p"] = hp
    df_contrasts = pd.DataFrame(contrast_rows)
    contrasts_path = SWEEP_DIR / "r4_detrending_detector_contrasts_v2o.csv"
    df_contrasts.to_csv(contrasts_path, index=False)

    # 5b. Recovery by T14 bin (<0.05, 0.05-0.1, 0.1-0.2, >0.2 d) for each setting x detector
    t14_rows = []
    for s in SETTING_ORDER:
        df_i = inj_by_set[s]
        w_val, m_val = float(df_i["window_days"].iloc[0]), bool(df_i["masked"].iloc[0])
        t14_vals = df_i["true_duration"].to_numpy(float)
        for b_label, pred in T14_BINS:
            mask_bin = pred(t14_vals)
            n_bin = int(mask_bin.sum())
            bin_tics = base_tics[mask_bin]
            for det in ["BLS", "TLS", "ML-A v2"]:
                hv5 = hits_pr[(s, det, 0.05)][mask_bin]
                hraw = hits_raw[(s, det)][mask_bin]
                ci_lo, ci_hi = cluster_boot_rate_ci(bin_tics, hv5)
                t14_rows.append({
                    "setting": s, "window_days": w_val, "masked": m_val,
                    "t14_bin": b_label, "n_injections": n_bin, "detector": det,
                    "tau_protocol_round_5pct": taus_pr[(s, det, 0.05)],
                    "matched5_k_hits": int(hv5.sum()),
                    "matched5_rate_pct": float(hv5.sum() / n_bin * 100.0) if n_bin else 0.0,
                    "matched5_ci_lo_pct": ci_lo, "matched5_ci_hi_pct": ci_hi,
                    "raw_top1_k_hits": int(hraw.sum()),
                    "raw_top1_rate_pct": float(hraw.sum() / n_bin * 100.0) if n_bin else 0.0,
                    "analysis_type": "EXPLORATORY",
                    "source_file": f"reports/r4_evaluation/exploratory_detrending/v2o_cache_{s}.csv",
                    "source_sha256": cache_shas[s],
                })
    df_t14 = pd.DataFrame(t14_rows)
    t14_path = SWEEP_DIR / "r4_detrending_t14_bins_v2o.csv"
    df_t14.to_csv(t14_path, index=False)

    # 6. Control FAR at each setting under frozen nominal thresholds
    ctrl_rows = []
    for s in SETTING_ORDER:
        w_val = float(inj_by_set[s]["window_days"].iloc[0])
        m_val = bool(inj_by_set[s]["masked"].iloc[0])
        for cohort_name, df_c in [
            ("B2_CAL", b2c_by_set[s]),
            ("B2_EVAL", b2e_by_set[s]),
            ("R4_CAL", r4c_by_set[s]),
            ("R4_EVAL", r4e_by_set[s]),
        ]:
            n_c = len(df_c)
            for det, tau_nom in FROZEN_NOMINAL.items():
                sc_col, _ = det_cols(det)
                k_fa = int((df_c[sc_col].to_numpy(float) >= tau_nom).sum())
                lo, hi = cp_interval(k_fa, n_c)
                ctrl_rows.append({
                    "setting": s, "window_days": w_val, "masked": m_val,
                    "control_cohort": cohort_name, "n_controls": n_c,
                    "detector": det, "frozen_nominal_tau": tau_nom,
                    "fa_count": k_fa,
                    "empirical_far_pct": k_fa / n_c * 100.0,
                    "cp_ci95_lo_pct": lo * 100.0, "cp_ci95_hi_pct": hi * 100.0,
                    "analysis_type": "EXPLORATORY (report only)",
                    "source_file": f"reports/r4_evaluation/exploratory_detrending/v2o_cache_{s}.csv",
                    "source_sha256": cache_shas[s],
                })
    df_ctrl = pd.DataFrame(ctrl_rows)
    ctrl_path = SWEEP_DIR / "r4_detrending_control_far_v2o.csv"
    df_ctrl.to_csv(ctrl_path, index=False)

    # 7. Append DEV-24 into new protocol_deviation_ledger_v2o.csv (leaving v2m untouched)
    df_v2m = pd.read_csv(LEDGER_V2M_CSV)
    mtime_dt = datetime.datetime.fromtimestamp(MANIFEST_CSV.stat().st_mtime, datetime.timezone.utc)
    mtime_utc = mtime_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    dev24 = {
        "id": "DEV-24",
        "category": "exploratory_analysis",
        "location": "protocols/R4_Protocol.md:L142-L144; scripts/r4_evaluation/r4_detrending_sweep_v2o.py; reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv",
        "verbatim_quote": "- **Algorithm:** Robust moving biweight filter via `wotan`. | - **Window Length:** Unmasked $0.5$-day window ($12.0$ hours).",
        "what_was_implemented": (
            "Post hoc exploratory biweight detrending sweep across W in {0.3, 0.5, 1.0, 2.0} d unmasked plus "
            "oracle-masked (half-width 0.6*T14) at W=0.5 d and W=1.0 d over 478 R4 injections, 1,039 B2 controls, "
            "and 160 R4 controls across BLS, TLS, and ML-A v2 (2fca85a5...)."
        ),
        "date_utc": mtime_utc,
        "date_type": "file_mtime",
        "date_source": f"reports/r4_evaluation/exploratory_detrending/v2o_cache_manifest.csv file mtime={mtime_utc}",
        "impact_on_confirmatory_results": "Labeled EXPLORATORY, post hoc, and oracle-masked at W=0.5/1.0 d; primary R4 confirmatory outcomes unchanged.",
        "disclosed_in_readme": "N",
    }
    df_v2o_ledger = pd.concat([df_v2m, pd.DataFrame([dev24])], ignore_index=True)
    ledger_v2o_path = TABLES_V2_DIR / "protocol_deviation_ledger_v2o.csv"
    df_v2o_ledger.to_csv(ledger_v2o_path, index=False)

    print(f"\nGenerated v2o deliverables (Holm matched-FAR family size={len(non_base_indices)}, raw family=15, contrasts family=12):")
    for p in [parity_path, sweep_path, raw_path, contrasts_path, t14_path, ctrl_path, ledger_v2o_path]:
        print(f"  {p.relative_to(REPO_ROOT).as_posix()} | rows={len(pd.read_csv(p))} | sha256={sha256_file(p)}")


if __name__ == "__main__":
    main()
