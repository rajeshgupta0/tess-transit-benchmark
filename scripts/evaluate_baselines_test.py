"""
EXOAI-TESS R3 Phase D.4: Baseline Evaluator for Classical Detectors (BLS & TLS)
Frozen Seed: 20261027
Author: EXOAI-TESS Collaboration / Scientific Reproducibility Team
Designed in Phase D.4A for validation concordance and quarantined test evaluation.

Safety Guardrails:
1. --split is REQUIRED (no default value) to prevent accidental execution on test.
2. If --split test is specified, --authorize-test-run flag is MANDATORY.
3. Strict disjointness assertions between train, val, and test partitions.
4. Independent logging of Top-1 peak (classical baseline) and Top-5 candidates (pool sensitivity).
5. Star-clustered bootstrap confidence intervals (B=2,000, seed 20261027).
"""

import argparse
import hashlib
import json
import logging
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from tb import evaluation, injection, preprocess, rednoise, search

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("evaluate_baselines")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


LENIENT_POLICIES = {
    "c4": (0.5, 1.0, 2.0),
    "phase_b": (1.0, 0.5, 2.0, 0.3333333, 3.0, 1.5, 0.6666667),
}


def period_match(p_det: float, p_true: float, tol: float = 0.01, aliases: tuple = (1.0,)) -> bool:
    """Strict or alias-tolerant period matching within specified relative tolerance (< tol).

    Enforces strict relative error tolerance (< tol), matching src/tb/evaluation.py,
    Phase B calibration, and Phase C.4 ML-A evaluation. Fails safely on non-finite,
    missing, zero, or negative inputs.
    """
    if (
        p_det is None
        or p_true is None
        or not np.isfinite(p_det)
        or not np.isfinite(p_true)
        or p_det <= 0
        or p_true <= 0
    ):
        return False
    return any(abs(p_det - p_true * a) / (p_true * a) < tol for a in aliases)


def map_injection_params(row_dict: dict) -> tuple[dict, list[float]]:
    """Map ledger/grid row dictionary to exact parameter dictionary expected by
    src/tb/injection.py:transit_model, and extract limb darkening coefficients.

    Strictly validates required parameters: P, t0, b, k, a_rs.
    Fails closed if any required parameter is missing, non-finite, or unphysical.
    Does not guess or substitute default values for missing physical parameters.
    """
    # 1. Period mapping: check 'true_period' first, then fallback to 'P'
    if "true_period" in row_dict and row_dict["true_period"] is not None and not pd.isna(row_dict["true_period"]):
        p_val = float(row_dict["true_period"])
    elif "P" in row_dict and row_dict["P"] is not None and not pd.isna(row_dict["P"]):
        p_val = float(row_dict["P"])
    else:
        raise KeyError("Missing required period parameter ('true_period' or 'P')")

    if not np.isfinite(p_val) or p_val <= 0:
        raise ValueError(f"Invalid period parameter value: {p_val}")

    # 2. Required parameters for transit_model: t0, b, k, a_rs
    req_keys = ["t0", "b", "k", "a_rs"]
    params = {"P": p_val}
    for k in req_keys:
        if k not in row_dict or row_dict[k] is None or pd.isna(row_dict[k]):
            raise KeyError(f"Missing required injection parameter: '{k}'")
        v = float(row_dict[k])
        if not np.isfinite(v):
            raise ValueError(f"Non-finite value for injection parameter '{k}': {v}")
        params[k] = v

    # 3. Physical sanity checks
    if params["k"] <= 0:
        raise ValueError(f"Radius ratio k must be positive, got {params['k']}")
    if params["a_rs"] <= 0:
        raise ValueError(f"Scaled semi-major axis a_rs must be positive, got {params['a_rs']}")
    if params["b"] < 0:
        raise ValueError(f"Impact parameter b must be non-negative, got {params['b']}")
    if params["b"] >= params["a_rs"]:
        raise ValueError(f"Unphysical orbit: b >= a_rs (b={params['b']}, a_rs={params['a_rs']})")

    # 4. Limb darkening coefficients: use grid u1, u2 if present, else standard quadratic defaults [0.40, 0.25]
    u1 = float(row_dict.get("u1", 0.40)) if "u1" in row_dict and not pd.isna(row_dict.get("u1")) else 0.40
    u2 = float(row_dict.get("u2", 0.25)) if "u2" in row_dict and not pd.isna(row_dict.get("u2")) else 0.25
    limb_dark = [u1, u2]

    return params, limb_dark


def validate_and_normalize_saved_results(
    df_null: pd.DataFrame,
    df_inj: pd.DataFrame,
    split: str,
    detectors: list[str],
    active_stars: list[int],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate and normalize saved null and injection DataFrames for --mode from_saved.

    Ensures strict partition isolation, required column presence, valid periods,
    and fails closed on missing files or invalid schemas.
    """
    df_null = df_null.copy()
    df_inj = df_inj.copy()

    # 1. Standardize TIC column
    if "tic" not in df_null.columns:
        if "tic_id" in df_null.columns:
            df_null["tic"] = df_null["tic_id"]
        else:
            raise KeyError("Saved null CSV missing 'tic' or 'tic_id' column")

    if "tic" not in df_inj.columns:
        if "tic_id" in df_inj.columns:
            df_inj["tic"] = df_inj["tic_id"]
        else:
            raise KeyError("Saved injection CSV missing 'tic' or 'tic_id' column")

    # 2. Row count verification
    expected_null_count = 80
    expected_inj_count = 238 if split == "val" else 239

    if len(df_null) != expected_null_count:
        raise ValueError(
            f"Saved null CSV row count mismatch for split '{split}': expected {expected_null_count}, found {len(df_null)}"
        )
    if len(df_inj) != expected_inj_count:
        raise ValueError(
            f"Saved injection CSV row count mismatch for split '{split}': expected {expected_inj_count}, found {len(df_inj)}"
        )

    # 3. Partition isolation and active star verification
    if "split" in df_null.columns:
        bad_null = df_null[df_null["split"] != split]
        if len(bad_null) > 0:
            raise ValueError(
                f"Saved null CSV contains rows belonging to wrong split: {bad_null['split'].unique().tolist()} (expected '{split}')"
            )

    if "split" in df_inj.columns:
        bad_inj = df_inj[df_inj["split"] != split]
        if len(bad_inj) > 0:
            raise ValueError(
                f"Saved injection CSV contains rows belonging to wrong split: {bad_inj['split'].unique().tolist()} (expected '{split}')"
            )

    null_tics = set(df_null["tic"].astype(int))
    active_set = set(active_stars)
    if null_tics != active_set:
        raise ValueError("Saved null CSV stars do not match active partition stars exactly")

    inj_tics = set(df_inj["tic"].astype(int))
    if not inj_tics.issubset(active_set):
        raise ValueError("Saved injection CSV contains stars not in active partition")

    # 4. Null detector score verification
    for det in detectors:
        sc_col = f"{det}_score"
        if sc_col not in df_null.columns:
            raise KeyError(f"Saved null CSV missing required detector score column: '{sc_col}'")
        if df_null[sc_col].dropna().empty:
            raise ValueError(f"Saved null CSV column '{sc_col}' contains zero non-null scores")

    # 5. Injection period and detector columns verification
    if "true_period" not in df_inj.columns:
        if "P" in df_inj.columns:
            df_inj["true_period"] = df_inj["P"]
        else:
            raise KeyError("Saved injection CSV missing required period column ('true_period' or 'P')")

    p_vals = pd.to_numeric(df_inj["true_period"], errors="coerce")
    if p_vals.isna().any() or (p_vals <= 0).any() or not np.isfinite(p_vals).all():
        raise ValueError("Saved injection CSV contains missing, non-positive, or non-finite true_period values")
    df_inj["true_period"] = p_vals

    for det in detectors:
        sc_col = f"{det}_score"
        p_col = f"{det}_period"
        if sc_col not in df_inj.columns:
            raise KeyError(f"Saved injection CSV missing required detector score column: '{sc_col}'")
        if p_col not in df_inj.columns:
            raise KeyError(f"Saved injection CSV missing required detector period column: '{p_col}'")
        if df_inj[sc_col].dropna().empty:
            raise ValueError(f"Saved injection CSV column '{sc_col}' contains zero non-null scores")
        if df_inj[p_col].dropna().empty:
            raise ValueError(f"Saved injection CSV column '{p_col}' contains zero non-null periods")

    # 6. Status column handling
    if "status" not in df_inj.columns:
        logger.info("Notice: 'status' column not present in saved injection CSV; initializing valid rows to 'OK'.")
        df_inj["status"] = "OK"

    return df_null, df_inj


def extract_bls_peaks(
    time: np.ndarray,
    flux: np.ndarray,
    cfg: dict,
    n_candidates: int = 5,
    min_separation: float = 0.02,
) -> tuple[dict, list[dict]]:
    """Execute BLS search and extract both Top-1 global peak and Top-N distinct candidate peaks."""
    from astropy.timeseries import BoxLeastSquares

    s = cfg["search"]
    durs = np.array(s["bls_durations_d"])
    period_min = float(s["period_min_d"])
    period_max = float(s["period_max_d"])

    bls = BoxLeastSquares(time, flux)
    periods = bls.autoperiod(durs, minimum_period=period_min, maximum_period=period_max, frequency_factor=1.0)
    periods = periods[(periods >= period_min) & (periods <= period_max)]
    if len(periods) == 0:
        empty_top1 = {"score": np.nan, "period": np.nan, "duration": np.nan, "t0": np.nan, "runtime_s": 0.0}
        return empty_top1, []

    t0 = time.time() if hasattr(time, "time") else time_module_time()
    res = bls.power(periods, durs, objective="snr")
    runtime = time_module_time() - t0

    power = np.asarray(res.power)
    per_arr = np.asarray(res.period)
    dur_arr = np.asarray(res.duration)
    t0_arr = np.asarray(res.transit_time)

    p_std = float(power.std())
    p_mean = float(power.mean())
    sde_all = (power - p_mean) / p_std if p_std > 1e-9 else np.zeros_like(power)

    # Top-1 global peak (standard Phase B definition)
    best_idx = int(np.argmax(power))
    top1 = {
        "score": float(sde_all[best_idx]),
        "period": float(per_arr[best_idx]),
        "duration": float(dur_arr[best_idx]),
        "t0": float(t0_arr[best_idx]),
        "runtime_s": float(runtime),
    }

    # Top-N distinct peaks (for search vs ranking fairness)
    sorted_indices = np.argsort(power)[::-1]
    candidates = []
    for idx in sorted_indices:
        p = float(per_arr[idx])
        if not (period_min <= p <= period_max):
            continue
        if any(abs(p - c["period"]) / c["period"] < min_separation for c in candidates):
            continue
        candidates.append(
            {
                "rank": len(candidates) + 1,
                "score": float(sde_all[idx]),
                "period": p,
                "duration": float(dur_arr[idx]),
                "t0": float(t0_arr[idx]),
            }
        )
        if len(candidates) >= n_candidates:
            break

    return top1, candidates


def time_module_time() -> float:
    return time.time()


def run_tls_single(time_arr: np.ndarray, flux_arr: np.ndarray, cfg: dict, meta: dict | None = None) -> dict:
    """Execute TLS search with single-thread deterministic configuration."""
    from transitleastsquares import transitleastsquares

    s = cfg["search"]
    period_min = float(s["period_min_d"])
    period_max = float(s["period_max_d"])

    t0 = time.time()
    model = transitleastsquares(time_arr, flux_arr)
    res = model.power(
        period_min=period_min,
        period_max=period_max,
        use_threads=1,
        show_progress_bar=False,
    )
    runtime = time.time() - t0

    return {
        "score": float(res.SDE),
        "period": float(res.period),
        "duration": float(res.duration),
        "t0": float(res.T0),
        "runtime_s": float(runtime),
    }


def worker_null_star(args):
    """Worker task for un-injected star null search."""
    tic, split, cfg, lc_dir_str, run_tls = args
    lc_path = Path(lc_dir_str) / f"TIC{tic}.npz"
    if not lc_path.exists():
        return {
            "tic": int(tic),
            "split": split,
            "status": f"ERROR: Missing LC file {lc_path}",
            "bls_score": np.nan,
            "bls_period": np.nan,
            "tls_score": np.nan,
            "tls_period": np.nan,
            "bls_candidates": [],
        }

    try:
        data = np.load(lc_path, allow_pickle=True)
        t, f = data["time"], data["flux"]
        meta = json.loads(str(data["meta"])) if "meta" in data else {}
        t, f = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])

        # 0.5-day moving biweight filter (unmasked)
        cfg_det = dict(cfg)
        cfg_det["detrend"] = dict(cfg["detrend"], window_days=0.5)
        td, fd, _ = preprocess.detrend(t, f, cfg_det)

        cad_d = cfg["mission"]["exptime_s"] / 86400.0
        nz = rednoise.estimate_sigma_r(fd, cad_d * 1440.0, cfg["rednoise"]["timescales_hours"])

        # BLS Top-1 and Top-5
        bls_top1, bls_top5 = extract_bls_peaks(td, fd, cfg_det, n_candidates=5)

        # TLS Top-1
        if run_tls:
            tls_res = run_tls_single(td, fd, cfg_det, meta)
        else:
            tls_res = {"score": np.nan, "period": np.nan, "duration": np.nan, "t0": np.nan, "runtime_s": 0.0}

        return {
            "tic": int(tic),
            "split": split,
            "status": "OK",
            "sigma_w": float(nz["sigma_w"]),
            "sigma_r": float(nz["sigma_r"]),
            "bls_score": bls_top1["score"],
            "bls_period": bls_top1["period"],
            "bls_duration": bls_top1["duration"],
            "bls_t0": bls_top1["t0"],
            "bls_runtime": bls_top1["runtime_s"],
            "tls_score": tls_res["score"],
            "tls_period": tls_res["period"],
            "tls_duration": tls_res["duration"],
            "tls_t0": tls_res["t0"],
            "tls_runtime": tls_res["runtime_s"],
            "bls_candidates": bls_top5,
        }
    except Exception as e:
        return {
            "tic": int(tic),
            "split": split,
            "status": f"EXCEPTION: {str(e)}",
            "bls_score": np.nan,
            "bls_period": np.nan,
            "tls_score": np.nan,
            "tls_period": np.nan,
            "bls_candidates": [],
        }


def worker_injection_trial(args):
    """Worker task for synthetic injection recovery search."""
    tic, trial_dict, split, cfg, lc_dir_str, run_tls = args

    # Pre-extract and validate true parameters safely
    try:
        inj_params, limb_dark = map_injection_params(trial_dict)
    except Exception as e:
        return {
            "trial_idx": trial_dict.get("trial_idx", -1),
            "tic": int(tic),
            "split": split,
            "status": f"PARAM_ERROR: {str(e)}",
            "true_period": np.nan,
            "true_t0": np.nan,
            "true_duration": np.nan,
            "target_s_r": np.nan,
            "k": np.nan,
            "bls_score": np.nan,
            "bls_period": np.nan,
            "tls_score": np.nan,
            "tls_period": np.nan,
            "bls_candidates": [],
        }

    true_p = float(inj_params["P"])
    true_t0 = float(inj_params["t0"])
    true_dur = float(trial_dict.get("duration", trial_dict.get("dur", np.nan)))
    target_sr = float(trial_dict.get("target_s_r", np.nan))
    k_val = float(inj_params["k"])

    lc_path = Path(lc_dir_str) / f"TIC{tic}.npz"
    if not lc_path.exists():
        return {
            "trial_idx": trial_dict.get("trial_idx", -1),
            "tic": int(tic),
            "split": split,
            "status": f"ERROR: Missing LC file {lc_path}",
            "true_period": true_p,
            "true_t0": true_t0,
            "true_duration": true_dur,
            "target_s_r": target_sr,
            "k": k_val,
            "bls_score": np.nan,
            "bls_period": np.nan,
            "tls_score": np.nan,
            "tls_period": np.nan,
            "bls_candidates": [],
        }

    try:
        data = np.load(lc_path, allow_pickle=True)
        t, f = data["time"], data["flux"]
        meta = json.loads(str(data["meta"])) if "meta" in data else {}
        t, f = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])

        # Inject transit model with strictly verified parameters
        fi, _ = injection.inject(t, f, inj_params, limb_dark)

        # 0.5-day moving biweight filter (unmasked during blind search)
        cfg_det = dict(cfg)
        cfg_det["detrend"] = dict(cfg["detrend"], window_days=0.5)
        td, fd, _ = preprocess.detrend(t, fi, cfg_det, transit_mask=None)

        # BLS Top-1 and Top-5
        bls_top1, bls_top5 = extract_bls_peaks(td, fd, cfg_det, n_candidates=5)

        # TLS Top-1
        if run_tls:
            tls_res = run_tls_single(td, fd, cfg_det, meta)
        else:
            tls_res = {"score": np.nan, "period": np.nan, "duration": np.nan, "t0": np.nan, "runtime_s": 0.0}

        return {
            "trial_idx": trial_dict.get("trial_idx", -1),
            "tic": int(tic),
            "split": split,
            "status": "OK",
            "true_period": true_p,
            "true_t0": true_t0,
            "true_duration": true_dur,
            "target_s_r": target_sr,
            "k": k_val,
            "bls_score": bls_top1["score"],
            "bls_period": bls_top1["period"],
            "bls_duration": bls_top1["duration"],
            "bls_t0": bls_top1["t0"],
            "bls_runtime": bls_top1["runtime_s"],
            "tls_score": tls_res["score"],
            "tls_period": tls_res["period"],
            "tls_duration": tls_res["duration"],
            "tls_t0": tls_res["t0"],
            "tls_runtime": tls_res["runtime_s"],
            "bls_candidates": bls_top5,
        }
    except Exception as e:
        return {
            "trial_idx": trial_dict.get("trial_idx", -1),
            "tic": int(tic),
            "split": split,
            "status": f"EXCEPTION: {str(e)}",
            "true_period": true_p,
            "true_t0": true_t0,
            "true_duration": true_dur,
            "target_s_r": target_sr,
            "k": k_val,
            "bls_score": np.nan,
            "bls_period": np.nan,
            "tls_score": np.nan,
            "tls_period": np.nan,
            "bls_candidates": [],
        }


def cluster_bootstrap_recall(
    df_trials: pd.DataFrame,
    star_col: str = "tic",
    hit_col: str = "hit",
    n_boot: int = 2000,
    seed: int = 20261027,
    alpha: float = 0.05,
) -> dict:
    """Pre-registered star-clustered bootstrap confidence intervals (resampling unit TIC)."""
    grouped = df_trials.groupby(star_col)[hit_col].agg(["sum", "count"]).reset_index()
    star_hits = grouped["sum"].to_numpy(dtype=np.float64)
    star_trials = grouped["count"].to_numpy(dtype=np.float64)
    n_stars = len(grouped)
    total_trials = int(np.sum(star_trials))
    total_hits = int(np.sum(star_hits))

    point_recall = total_hits / total_trials if total_trials > 0 else 0.0

    rng = np.random.default_rng(seed)
    boot_recalls = np.empty(n_boot, dtype=np.float64)

    for b in range(n_boot):
        sample_idx = rng.integers(0, n_stars, size=n_stars)
        b_hits = np.sum(star_hits[sample_idx])
        b_trials = np.sum(star_trials[sample_idx])
        boot_recalls[b] = b_hits / b_trials if b_trials > 0 else 0.0

    boot_recalls.sort()
    lo_idx = int(np.floor((alpha / 2.0) * n_boot))
    hi_idx = int(np.ceil((1.0 - alpha / 2.0) * n_boot)) - 1

    ci_lo = float(boot_recalls[lo_idx])
    ci_hi = float(boot_recalls[hi_idx])
    se_boot = float(np.std(boot_recalls, ddof=1))

    return {
        "n_stars": n_stars,
        "n_trials": total_trials,
        "hits": total_hits,
        "point_recall": float(point_recall),
        "se_boot": se_boot,
        "ci_95": [ci_lo, ci_hi],
        "seed": seed,
        "n_boot": n_boot,
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description="EXOAI-TESS R3 Phase D.4 Baseline Evaluator (BLS and TLS)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--split",
        type=str,
        required=True,
        choices=["val", "test"],
        help="Evaluation split to process: 'val' (80 validation stars) or 'test' (80 test stars). REQUIRED.",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="search",
        choices=["search", "from_saved"],
        help="Execution mode: 'search' to run periodograms, 'from_saved' to recompute metrics from existing outputs.",
    )
    parser.add_argument(
        "--saved-null-csv",
        type=str,
        default=None,
        help="Explicit path to saved null results CSV (used with --mode from_saved).",
    )
    parser.add_argument(
        "--saved-inj-csv",
        type=str,
        default=None,
        help="Explicit path to saved injection results CSV (used with --mode from_saved).",
    )
    parser.add_argument(
        "--authorize-test-run",
        action="store_true",
        default=False,
        help="Safety authorization gate required to execute on the quarantined 'test' split.",
    )
    parser.add_argument(
        "--lenient-policy",
        type=str,
        default="both",
        choices=["c4", "phase_b", "both"],
        help="Lenient alias policy: 'c4' (0.5, 1.0, 2.0) for ML-A test matching, "
        "'phase_b' (1.0, 0.5, 2.0, 0.3333333, 3.0, 1.5, 0.6666667) for Phase B validation reproduction, "
        "or 'both' (evaluates and reports both separately).",
    )
    parser.add_argument(
        "--detectors",
        type=str,
        default="both",
        choices=["bls", "tls", "both"],
        help="Detectors to evaluate: 'bls', 'tls', or 'both'.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="pilot_out/R3",
        help="Directory where output CSVs and metrics JSON will be saved.",
    )
    parser.add_argument(
        "--config-path",
        type=str,
        default="configs/pilot/pilot_r2.yaml",
        help="Path to master R2/R3 pipeline YAML configuration.",
    )
    parser.add_argument(
        "--manifest-path",
        type=str,
        default="reports/r3_phase_b/calibration_manifest.json",
        help="Path to frozen Phase B calibration manifest containing calibrated thresholds.",
    )
    parser.add_argument(
        "--split-path",
        type=str,
        default="pilot_out/R3/split.csv",
        help="Path to frozen cohort split CSV.",
    )
    parser.add_argument(
        "--grid-path",
        type=str,
        default="pilot_out/R3/r3_injection_grid.csv",
        help="Path to master pre-registered injection ledger.",
    )
    parser.add_argument(
        "--lc-dir",
        type=str,
        default="pilot_out/lc",
        help="Directory containing per-star light curves (TIC*.npz).",
    )
    parser.add_argument(
        "--n-workers",
        type=int,
        default=min(8, os.cpu_count() or 4),
        help="Number of parallel worker processes.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    logger.info("=" * 80)
    logger.info(f"EXOAI-TESS R3 Phase D.4 — Baseline Evaluator [{args.split.upper()} SPLIT]")
    logger.info("=" * 80)

    # 1. Quarantine & Safety Gate Enforcement
    if args.split == "test" and not args.authorize_test_run:
        logger.error(
            "EXECUTION HALTED: The test split is quarantined under the R3 scientific protocol. "
            "To evaluate the test cohort, you must pass the explicit '--authorize-test-run' flag "
            "following completion of Stage 4 PI authorization."
        )
        sys.exit(1)

    # 2. Path and Quarantine Validation
    split_path = Path(args.split_path)
    if not split_path.exists():
        split_path = Path("targets_r3_split.csv")
    if not split_path.exists():
        raise FileNotFoundError(f"Split file missing: {split_path}")

    split_df = pd.read_csv(split_path)
    tic_col = "tic_id" if "tic_id" in split_df.columns else "tic"

    val_stars = sorted(set(split_df[split_df["split"] == "val"][tic_col].astype(int)))
    test_stars = sorted(set(split_df[split_df["split"] == "test"][tic_col].astype(int)))
    train_stars = sorted(set(split_df[split_df["split"] == "train"][tic_col].astype(int)))

    # Strict isolation assertions
    assert len(val_stars) == 80, f"Expected 80 val stars, found {len(val_stars)}"
    assert len(test_stars) == 80, f"Expected 80 test stars, found {len(test_stars)}"
    assert len(train_stars) == 240, f"Expected 240 train stars, found {len(train_stars)}"
    assert set(val_stars).isdisjoint(set(test_stars)), "FATAL: Validation and Test partitions overlap!"
    assert set(train_stars).isdisjoint(set(test_stars)), "FATAL: Train and Test partitions overlap!"

    active_stars = val_stars if args.split == "val" else test_stars
    logger.info(f"Partition isolated: {len(active_stars)} stars selected for split '{args.split}'.")

    # 3. Load Frozen Calibration Thresholds
    manifest_path = Path(args.manifest_path)
    if not manifest_path.exists():
        raise FileNotFoundError(f"Calibration manifest missing: {manifest_path}")

    with open(manifest_path, "r") as f:
        manifest = json.load(f)

    cal_thr = manifest.get("calibrated_thresholds", {})
    bls_thr = cal_thr.get("bls", {})
    tls_thr = cal_thr.get("tls", {})

    logger.info(f"Loaded frozen BLS thresholds: {bls_thr}")
    logger.info(f"Loaded frozen TLS thresholds: {tls_thr}")

    # 4. Load Master Configuration
    cfg_path = Path(args.config_path)
    with open(cfg_path, "r") as f:
        cfg = yaml.safe_load(f)

    # 5. Load and Filter Injections Ledger
    grid_path = Path(args.grid_path)
    if not grid_path.exists():
        raise FileNotFoundError(f"Injection ledger missing: {grid_path}")

    grid_df = pd.read_csv(grid_path)
    split_inj_df = grid_df[grid_df["split"] == args.split].copy()
    expected_inj_count = 238 if args.split == "val" else 239
    assert len(split_inj_df) == expected_inj_count, (
        f"Expected {expected_inj_count} injections for split '{args.split}', got {len(split_inj_df)}"
    )
    logger.info(f"Injection ledger verified: {len(split_inj_df)} pre-registered trials for split '{args.split}'.")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    null_out_csv = out_dir / f"baselines_{args.split}_null_results.csv"
    inj_out_csv = out_dir / f"baselines_{args.split}_injection_results.csv"
    metrics_out_json = out_dir / f"baselines_{args.split}_benchmark_metrics.json"

    run_tls = args.detectors in ["tls", "both"]

    # 6. Execution / Loading
    if args.mode == "search":
        logger.info(f"\n--- PART A: Null Search ({len(active_stars)} Stars) ---")
        null_tasks = [(tic, args.split, cfg, args.lc_dir, run_tls) for tic in active_stars]
        t0 = time.time()
        with ProcessPoolExecutor(max_workers=args.n_workers) as ex:
            null_results = list(ex.map(worker_null_star, null_tasks))
        dt_null = time.time() - t0
        logger.info(f"Null search completed in {dt_null:.1f}s.")

        # Flatten null results for CSV
        df_null = pd.DataFrame(null_results)
        df_null.to_csv(null_out_csv, index=False)
        logger.info(f"Saved null search results to {null_out_csv} (SHA256: {sha256_file(null_out_csv)})")

        logger.info(f"\n--- PART B: Synthetic Injection Search ({len(split_inj_df)} Trials) ---")
        inj_tasks = []
        for _, row in split_inj_df.iterrows():
            trial_dict = row.to_dict()
            inj_tasks.append((int(row["tic"]), trial_dict, args.split, cfg, args.lc_dir, run_tls))

        t0 = time.time()
        with ProcessPoolExecutor(max_workers=args.n_workers) as ex:
            inj_results = list(ex.map(worker_injection_trial, inj_tasks))
        dt_inj = time.time() - t0
        logger.info(f"Injection search completed in {dt_inj:.1f}s.")

        df_inj = pd.DataFrame(inj_results)
        df_inj.to_csv(inj_out_csv, index=False)
        logger.info(f"Saved injection results to {inj_out_csv} (SHA256: {sha256_file(inj_out_csv)})")
    elif args.mode == "from_saved":
        logger.info("Loading existing search results (--mode from_saved)...")
        null_source_path = Path(args.saved_null_csv) if args.saved_null_csv else null_out_csv
        inj_source_path = Path(args.saved_inj_csv) if args.saved_inj_csv else inj_out_csv

        if not null_source_path.exists():
            raise FileNotFoundError(f"Saved null CSV missing: {null_source_path}")
        if not inj_source_path.exists():
            raise FileNotFoundError(f"Saved injection CSV missing: {inj_source_path}")

        logger.info(f"Reading saved null results from: {null_source_path}")
        logger.info(f"Reading saved injection results from: {inj_source_path}")
        raw_null = pd.read_csv(null_source_path)
        raw_inj = pd.read_csv(inj_source_path)

        detectors_to_eval = ["bls"] + (["tls"] if run_tls else [])
        df_null, df_inj = validate_and_normalize_saved_results(
            raw_null, raw_inj, split=args.split, detectors=detectors_to_eval, active_stars=active_stars
        )

        # Save normalized copies to output directory if sources are external
        if null_source_path.resolve() != null_out_csv.resolve():
            df_null.to_csv(null_out_csv, index=False)
            logger.info(f"Saved normalized null results to {null_out_csv} (SHA256: {sha256_file(null_out_csv)})")
        if inj_source_path.resolve() != inj_out_csv.resolve():
            df_inj.to_csv(inj_out_csv, index=False)
            logger.info(f"Saved normalized injection results to {inj_out_csv} (SHA256: {sha256_file(inj_out_csv)})")
    else:
        raise ValueError(f"Unsupported execution mode: {args.mode}")

    # 7. Evaluate Empirical False Alarm Rate (Test Nulls)
    logger.info("\n--- PART C: False Alarm Rate Evaluation ---")
    far_results = {}
    strict_aliases = (1.0,)

    detectors_to_eval = ["bls"] + (["tls"] if run_tls else [])
    for det in detectors_to_eval:
        far_results[det] = {}
        sc_col = f"{det}_score"
        scores = df_null[sc_col].dropna().to_numpy(dtype=float)
        n_null = len(scores)

        det_thresholds = bls_thr if det == "bls" else tls_thr
        for far_label, thr_info in det_thresholds.items():
            tau = float(thr_info["threshold"])
            k_fp = int(np.sum(scores > tau))
            emp_far = k_fp / n_null if n_null > 0 else 0.0
            ci_lo, ci_hi = evaluation.clopper_pearson(k_fp, n_null)
            far_results[det][far_label] = {
                "threshold": tau,
                "obs_k": k_fp,
                "n": n_null,
                "emp_far": float(emp_far),
                "ci_95": [float(ci_lo), float(ci_hi)],
            }
            logger.info(
                f"{det.upper()} @ FAR {far_label}: tau={tau:.4f} | FP={k_fp}/{n_null} ({emp_far*100:.2f}%) | 95% CI: [{ci_lo*100:.2f}%, {ci_hi*100:.2f}%]"
            )

    # 8. Evaluate Injection Recovery & Clustered Bootstrap
    logger.info("\n--- PART D: Injection Recovery & Clustered Bootstrap Evaluation ---")
    recovery_results = {}
    eval_c4 = args.lenient_policy in ["c4", "both"]
    eval_phase_b = args.lenient_policy in ["phase_b", "both"]

    for det in detectors_to_eval:
        recovery_results[det] = {}
        sc_col = f"{det}_score"
        p_col = f"{det}_period"

        det_thresholds = bls_thr if det == "bls" else tls_thr
        for far_label, thr_info in det_thresholds.items():
            tau = float(thr_info["threshold"])
            recovery_results[det][far_label] = {}

            # Strict mode (authoritative 1% tolerance, strict '<' operator)
            df_inj["hit_strict"] = [
                (np.isfinite(s) and float(s) > tau) and period_match(float(p), float(pt), tol=0.01, aliases=strict_aliases)
                if status == "OK"
                else False
                for s, p, pt, status in zip(
                    pd.to_numeric(df_inj[sc_col], errors="coerce"),
                    pd.to_numeric(df_inj[p_col], errors="coerce"),
                    pd.to_numeric(df_inj["true_period"], errors="coerce"),
                    df_inj["status"]
                )
            ]
            strict_boot = cluster_bootstrap_recall(df_inj, star_col="tic", hit_col="hit_strict", seed=20261027)
            recovery_results[det][far_label]["strict"] = {
                **strict_boot,
                "tol": 0.01,
                "comparator": "<",
                "aliases": list(strict_aliases),
            }
            logger.info(
                f"{det.upper()} Strict @ FAR {far_label}: Recall={strict_boot['point_recall']*100:.2f}% "
                f"({strict_boot['hits']}/{strict_boot['n_trials']}) | 95% CI: [{strict_boot['ci_95'][0]*100:.2f}%, {strict_boot['ci_95'][1]*100:.2f}%]"
            )

            # Lenient mode: Phase C.4 ML-A matched policy (0.5, 1.0, 2.0)
            if eval_c4:
                df_inj["hit_lenient_c4"] = [
                    (np.isfinite(s) and float(s) > tau) and period_match(float(p), float(pt), tol=0.01, aliases=LENIENT_POLICIES["c4"])
                    if status == "OK"
                    else False
                    for s, p, pt, status in zip(
                        pd.to_numeric(df_inj[sc_col], errors="coerce"),
                        pd.to_numeric(df_inj[p_col], errors="coerce"),
                        pd.to_numeric(df_inj["true_period"], errors="coerce"),
                        df_inj["status"]
                    )
                ]
                lenient_c4_boot = cluster_bootstrap_recall(df_inj, star_col="tic", hit_col="hit_lenient_c4", seed=20261027)
                recovery_results[det][far_label]["lenient_c4"] = {
                    **lenient_c4_boot,
                    "tol": 0.01,
                    "comparator": "<",
                    "aliases": list(LENIENT_POLICIES["c4"]),
                    "policy_description": "Phase C.4 ML-A test matched policy (0.5, 1.0, 2.0)",
                }
                logger.info(
                    f"{det.upper()} Lenient (C.4 Matched) @ FAR {far_label}: Recall={lenient_c4_boot['point_recall']*100:.2f}% "
                    f"({lenient_c4_boot['hits']}/{lenient_c4_boot['n_trials']}) | 95% CI: [{lenient_c4_boot['ci_95'][0]*100:.2f}%, {lenient_c4_boot['ci_95'][1]*100:.2f}%]"
                )

            # Lenient mode: Phase B validation reproduction policy (1.0, 0.5, 2.0, 0.3333333, 3.0, 1.5, 0.6666667)
            if eval_phase_b:
                df_inj["hit_lenient_phase_b"] = [
                    (np.isfinite(s) and float(s) > tau) and period_match(float(p), float(pt), tol=0.01, aliases=LENIENT_POLICIES["phase_b"])
                    if status == "OK"
                    else False
                    for s, p, pt, status in zip(
                        pd.to_numeric(df_inj[sc_col], errors="coerce"),
                        pd.to_numeric(df_inj[p_col], errors="coerce"),
                        pd.to_numeric(df_inj["true_period"], errors="coerce"),
                        df_inj["status"]
                    )
                ]
                lenient_b_boot = cluster_bootstrap_recall(df_inj, star_col="tic", hit_col="hit_lenient_phase_b", seed=20261027)
                recovery_results[det][far_label]["lenient_phase_b"] = {
                    **lenient_b_boot,
                    "tol": 0.01,
                    "comparator": "<",
                    "aliases": list(LENIENT_POLICIES["phase_b"]),
                    "policy_description": "Phase B validation reproduction policy (1.0, 0.5, 2.0, 0.3333333, 3.0, 1.5, 0.6666667)",
                }
                logger.info(
                    f"{det.upper()} Lenient (Phase B Repro) @ FAR {far_label}: Recall={lenient_b_boot['point_recall']*100:.2f}% "
                    f"({lenient_b_boot['hits']}/{lenient_b_boot['n_trials']}) | 95% CI: [{lenient_b_boot['ci_95'][0]*100:.2f}%, {lenient_b_boot['ci_95'][1]*100:.2f}%]"
                )

    # 9. Top-5 Candidate Pool Sensitivity (Search Sensitivity)
    logger.info("\n--- PART E: Top-5 Candidate Pool Sensitivity (BLS) ---")
    if "bls_candidates" in df_inj.columns and df_inj["bls_candidates"].notna().any():
        pool_hits = []
        for cands, pt in zip(df_inj["bls_candidates"], df_inj["true_period"]):
            if isinstance(cands, str):
                try:
                    cands = json.loads(cands)
                except Exception:
                    cands = []
            if isinstance(cands, list) and len(cands) > 0:
                hit = any(period_match(float(c["period"]), float(pt), tol=0.01, aliases=strict_aliases) for c in cands)
            else:
                hit = False
            pool_hits.append(hit)
        df_inj["pool_hit"] = pool_hits
        pool_boot = cluster_bootstrap_recall(df_inj, star_col="tic", hit_col="pool_hit", seed=20261027)
        logger.info(
            f"BLS Top-5 Candidate Pool Recall: {pool_boot['point_recall']*100:.2f}% "
            f"({pool_boot['hits']}/{pool_boot['n_trials']}) | 95% CI: [{pool_boot['ci_95'][0]*100:.2f}%, {pool_boot['ci_95'][1]*100:.2f}%]"
        )
    else:
        logger.info("Notice: 'bls_candidates' column absent or empty; skipping Top-5 pool sensitivity analysis.")
        pool_boot = {
            "status": "SKIPPED",
            "reason": "Top-5 candidates not available in dataset (single-candidate record)",
        }

    # 10. Summary Metrics JSON
    summary_metrics = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "split": args.split,
        "n_stars": len(active_stars),
        "n_injection_trials": len(df_inj),
        "detectors": detectors_to_eval,
        "strict_matching_protocol": {
            "tol": 0.01,
            "comparator": "<",
            "aliases": list(strict_aliases),
        },
        "lenient_matching_policies": {
            k: list(v) for k, v in LENIENT_POLICIES.items()
        },
        "empirical_far": far_results,
        "recovery": recovery_results,
        "candidate_pool_sensitivity": pool_boot,
        "provenance": {
            "split_file_sha256": sha256_file(split_path),
            "manifest_file_sha256": sha256_file(manifest_path),
            "grid_file_sha256": sha256_file(grid_path),
            "config_file_sha256": sha256_file(cfg_path),
        },
    }

    with open(metrics_out_json, "w") as f:
        json.dump(summary_metrics, f, indent=2)
    logger.info(f"Saved benchmark summary metrics to {metrics_out_json} (SHA256: {sha256_file(metrics_out_json)})")
    logger.info("Evaluation complete.")


if __name__ == "__main__":
    main()

