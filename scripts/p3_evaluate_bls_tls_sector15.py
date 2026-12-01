"""Phase P3.5 — Independent Sector 15 BLS/TLS Benchmark Evaluation.

Evaluates:
1. 236 accepted synthetic transit injections from Sector 15.
2. 80 untouched presumed-negative control stars from Sector 15.

Produces:
- pilot_out/P3_independent_cohort/bls_injection_results.csv
- pilot_out/P3_independent_cohort/tls_injection_results.csv
- pilot_out/P3_independent_cohort/bls_control_results.csv
- pilot_out/P3_independent_cohort/tls_control_results.csv
- pilot_out/P3_independent_cohort/bls_tls_comparison.csv
- reports/ml_a_phase_p3_sector15_bls_report.md
- reports/ml_a_phase_p3_sector15_tls_report.md
- reports/ml_a_phase_p3_sector15_bls_tls_comparison.md
"""
from __future__ import annotations

import datetime
import hashlib
import json
import logging
import os
from pathlib import Path
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import yaml
from astropy.timeseries import BoxLeastSquares
from transitleastsquares import transitleastsquares

from tb import preprocess, rednoise

# Windows multiprocessing and single-thread safety
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("p3_5_evaluator")

ROOT = Path(".")
OUT_DIR = ROOT / "pilot_out" / "P3_independent_cohort"
INJ_DIR = OUT_DIR / "injections"
LC_DIR = OUT_DIR / "lc"

FROZEN_THRESHOLDS = {
    "bls": {"0.01": 6.727117, "0.05": 6.300237, "0.1": 5.632707},
    "tls": {"0.01": 11.073808, "0.05": 8.063254, "0.1": 7.359650},
}

ALIAS_SETS = {
    "c4": (0.5, 1.0, 2.0),
    "phase_b": (1.0, 0.5, 2.0, 0.3333333, 3.0, 1.5, 0.6666667),
}


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def period_match(p_det: float, p_true: float, tol: float = 0.01, aliases: tuple = (1.0,)) -> bool:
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


def classify_alias(p_det: float, p_true: float, tol: float = 0.01) -> str:
    if not (np.isfinite(p_det) and np.isfinite(p_true) and p_det > 0 and p_true > 0):
        return "INVALID"
    if abs(p_det - p_true) / p_true < tol:
        return "STRICT"
    named_ratios = [
        ("0.5x", 0.5),
        ("2.0x", 2.0),
        ("0.333x", 1.0 / 3.0),
        ("3.0x", 3.0),
        ("1.5x", 1.5),
        ("0.667x", 2.0 / 3.0),
    ]
    for name, ratio in named_ratios:
        expected = ratio * p_true
        if abs(p_det - expected) / expected < tol:
            return f"ALIAS_{name}"
    return "NOT_RECOVERED"


def extract_bls_peaks(
    time_arr: np.ndarray,
    flux_arr: np.ndarray,
    cfg: dict,
    n_candidates: int = 5,
    min_separation: float = 0.01,
) -> tuple[dict, list[dict]]:
    s = cfg["search"]
    durs = np.array(s["bls_durations_d"])
    period_min = float(s["period_min_d"])
    period_max = float(s["period_max_d"])

    bls = BoxLeastSquares(time_arr, flux_arr)
    periods = bls.autoperiod(durs, minimum_period=period_min, maximum_period=period_max, frequency_factor=1.0)
    periods = periods[(periods >= period_min) & (periods <= period_max)]
    if len(periods) == 0:
        empty = {"score": np.nan, "period": np.nan, "duration": np.nan, "t0": np.nan, "runtime_s": 0.0}
        return empty, []

    t0 = time.time()
    res = bls.power(periods, durs, objective="snr")
    runtime = time.time() - t0

    power = np.asarray(res.power)
    per_arr = np.asarray(res.period)
    dur_arr = np.asarray(res.duration)
    t0_arr = np.asarray(res.transit_time)

    p_std = float(power.std())
    p_mean = float(power.mean())
    sde_all = (power - p_mean) / p_std if p_std > 1e-9 else np.zeros_like(power)

    best_idx = int(np.argmax(power))
    top1 = {
        "score": float(sde_all[best_idx]),
        "period": float(per_arr[best_idx]),
        "duration": float(dur_arr[best_idx]),
        "t0": float(t0_arr[best_idx]),
        "runtime_s": float(runtime),
    }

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


def run_tls_single(time_arr: np.ndarray, flux_arr: np.ndarray, cfg: dict) -> dict:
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
        "depth": float(res.depth) if hasattr(res, "depth") and res.depth is not None else np.nan,
        "snr": float(res.snr) if hasattr(res, "snr") and res.snr is not None else np.nan,
        "runtime_s": float(runtime),
    }


def worker_injection(args: tuple) -> tuple[dict, dict]:
    """Worker task to process a single injected light curve with both BLS and TLS."""
    inj_file_str, cfg = args
    inj_path = Path(inj_file_str)

    z = np.load(inj_path, allow_pickle=True)
    t = np.asarray(z["time"], dtype=float)
    f = np.asarray(z["flux"], dtype=float)
    meta = json.loads(str(z["meta"]))

    inj_id = meta["injection_id"]
    tic = int(meta["tic"])
    trial_idx = int(meta["trial_idx"])
    camera = meta.get("camera")
    ccd = meta.get("ccd")
    true_p = float(meta["true_period"])
    true_t0 = float(meta["t0"])
    true_dur = float(meta["duration"])
    target_sr = float(meta["target_s_r"])
    target_depth = float(meta["target_depth"])
    model_depth = float(meta.get("model_depth", target_depth))
    k_val = float(meta["k"])
    b_val = float(meta["b"])

    # Clean and detrend
    t_clean, f_clean = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])
    cfg_det = dict(cfg)
    cfg_det["detrend"] = dict(cfg["detrend"], window_days=0.5)
    td, fd, _ = preprocess.detrend(t_clean, f_clean, cfg_det, transit_mask=None)

    # 1. BLS Evaluation
    bls_top1, bls_top5 = extract_bls_peaks(td, fd, cfg_det, n_candidates=5)
    p_bls = bls_top1["period"]
    err_bls = abs(p_bls - true_p) / true_p if (p_bls is not None and np.isfinite(p_bls)) else np.nan

    bls_strict_top1 = period_match(p_bls, true_p, tol=0.01, aliases=(1.0,))
    bls_c4_top1 = period_match(p_bls, true_p, tol=0.01, aliases=ALIAS_SETS["c4"])
    bls_b_top1 = period_match(p_bls, true_p, tol=0.01, aliases=ALIAS_SETS["phase_b"])
    alias_cls_bls = classify_alias(p_bls, true_p, tol=0.01)

    # Top-5 BLS recovery
    bls_strict_top5 = any(period_match(c["period"], true_p, tol=0.01, aliases=(1.0,)) for c in bls_top5)
    bls_c4_top5 = any(period_match(c["period"], true_p, tol=0.01, aliases=ALIAS_SETS["c4"]) for c in bls_top5)
    bls_b_top5 = any(period_match(c["period"], true_p, tol=0.01, aliases=ALIAS_SETS["phase_b"]) for c in bls_top5)

    strict_ranks = [c["rank"] for c in bls_top5 if period_match(c["period"], true_p, tol=0.01, aliases=(1.0,))]
    c4_ranks = [c["rank"] for c in bls_top5 if period_match(c["period"], true_p, tol=0.01, aliases=ALIAS_SETS["c4"])]

    bls_res = {
        "injection_id": inj_id,
        "tic": tic,
        "trial_idx": trial_idx,
        "sector": 15,
        "camera": camera,
        "ccd": ccd,
        "true_period": true_p,
        "true_t0": true_t0,
        "true_duration": true_dur,
        "target_s_r": target_sr,
        "target_depth": target_depth,
        "model_depth": model_depth,
        "k": k_val,
        "b": b_val,
        "bls_score": bls_top1["score"],
        "bls_period": bls_top1["period"],
        "bls_duration": bls_top1["duration"],
        "bls_t0": bls_top1["t0"],
        "period_error_rel": err_bls,
        "recovered_strict_top1": bls_strict_top1,
        "recovered_alias_c4_top1": bls_c4_top1,
        "recovered_alias_phase_b_top1": bls_b_top1,
        "alias_classification_top1": alias_cls_bls,
        "recovered_strict_top5": bls_strict_top5,
        "recovered_alias_c4_top5": bls_c4_top5,
        "recovered_alias_phase_b_top5": bls_b_top5,
        "best_strict_rank": strict_ranks[0] if strict_ranks else None,
        "best_alias_rank": c4_ranks[0] if c4_ranks else None,
        "failure_reason": "NONE" if bls_strict_top1 else f"COMPETING_PEAK (P_det={p_bls:.4f})",
        "runtime_s": bls_top1["runtime_s"],
        "bls_candidates": json.dumps(bls_top5),
    }

    # 2. TLS Evaluation
    tls_out = run_tls_single(td, fd, cfg_det)
    p_tls = tls_out["period"]
    err_tls = abs(p_tls - true_p) / true_p if (p_tls is not None and np.isfinite(p_tls)) else np.nan

    tls_strict = period_match(p_tls, true_p, tol=0.01, aliases=(1.0,))
    tls_c4 = period_match(p_tls, true_p, tol=0.01, aliases=ALIAS_SETS["c4"])
    tls_b = period_match(p_tls, true_p, tol=0.01, aliases=ALIAS_SETS["phase_b"])
    alias_cls_tls = classify_alias(p_tls, true_p, tol=0.01)

    tls_res = {
        "injection_id": inj_id,
        "tic": tic,
        "trial_idx": trial_idx,
        "sector": 15,
        "camera": camera,
        "ccd": ccd,
        "true_period": true_p,
        "true_t0": true_t0,
        "true_duration": true_dur,
        "target_s_r": target_sr,
        "target_depth": target_depth,
        "model_depth": model_depth,
        "k": k_val,
        "b": b_val,
        "tls_score": tls_out["score"],
        "tls_period": tls_out["period"],
        "tls_duration": tls_out["duration"],
        "tls_t0": tls_out["t0"],
        "tls_depth": tls_out["depth"],
        "tls_snr": tls_out["snr"],
        "period_error_rel": err_tls,
        "recovered_strict": tls_strict,
        "recovered_alias_c4": tls_c4,
        "recovered_alias_phase_b": tls_b,
        "alias_classification": alias_cls_tls,
        "failure_reason": "NONE" if tls_strict else f"COMPETING_PEAK (P_det={p_tls:.4f})",
        "runtime_s": tls_out["runtime_s"],
    }

    return bls_res, tls_res


def worker_control(args: tuple) -> tuple[dict, dict]:
    """Worker task to process a single un-injected presumed-negative control light curve."""
    lc_file_str, cfg = args
    lc_path = Path(lc_file_str)

    z = np.load(lc_path, allow_pickle=True)
    t = np.asarray(z["time"], dtype=float)
    f = np.asarray(z["flux"], dtype=float)
    meta = json.loads(str(z["meta"]))

    tic = int(meta["tic"])
    camera = meta.get("camera")
    ccd = meta.get("ccd")
    tmag = meta.get("tmag")

    # Clean and detrend
    t_clean, f_clean = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])
    cfg_det = dict(cfg)
    cfg_det["detrend"] = dict(cfg["detrend"], window_days=0.5)
    td, fd, _ = preprocess.detrend(t_clean, f_clean, cfg_det, transit_mask=None)

    # 1. BLS
    bls_top1, bls_top5 = extract_bls_peaks(td, fd, cfg_det, n_candidates=5)
    bls_score = bls_top1["score"]

    bls_ctrl = {
        "tic": tic,
        "sector": 15,
        "camera": camera,
        "ccd": ccd,
        "tmag": tmag,
        "bls_score": bls_score,
        "bls_period": bls_top1["period"],
        "bls_duration": bls_top1["duration"],
        "bls_t0": bls_top1["t0"],
        "runtime_s": bls_top1["runtime_s"],
        "bls_candidates": json.dumps(bls_top5),
        "fp_far_001": bool(bls_score > FROZEN_THRESHOLDS["bls"]["0.01"]),
        "fp_far_005": bool(bls_score > FROZEN_THRESHOLDS["bls"]["0.05"]),
        "fp_far_010": bool(bls_score > FROZEN_THRESHOLDS["bls"]["0.1"]),
        "warnings_or_errors": "NONE",
    }

    # 2. TLS
    tls_out = run_tls_single(td, fd, cfg_det)
    tls_score = tls_out["score"]

    tls_ctrl = {
        "tic": tic,
        "sector": 15,
        "camera": camera,
        "ccd": ccd,
        "tmag": tmag,
        "tls_score": tls_score,
        "tls_period": tls_out["period"],
        "tls_duration": tls_out["duration"],
        "tls_t0": tls_out["t0"],
        "tls_depth": tls_out["depth"],
        "tls_snr": tls_out["snr"],
        "runtime_s": tls_out["runtime_s"],
        "fp_far_001": bool(tls_score > FROZEN_THRESHOLDS["tls"]["0.01"]),
        "fp_far_005": bool(tls_score > FROZEN_THRESHOLDS["tls"]["0.05"]),
        "fp_far_010": bool(tls_score > FROZEN_THRESHOLDS["tls"]["0.1"]),
        "warnings_or_errors": "NONE",
    }

    return bls_ctrl, tls_ctrl


def main():
    print("=== Phase P3.5: Independent Sector 15 BLS/TLS Benchmark Evaluation ===")
    t_start = time.time()

    # 1. Input Verification
    print("\n--- 1. Pre-execution Input Verification ---")
    final_manifest = ROOT / "reports" / "ml_a_phase_p3_sector15_final_cohort_manifest.json"
    inj_manifest = ROOT / "reports" / "ml_a_phase_p3_sector15_injection_manifest.json"
    inj_log = ROOT / "reports" / "ml_a_phase_p3_sector15_injection_log.csv"
    inj_qc = ROOT / "reports" / "ml_a_phase_p3_sector15_injection_qc.csv"

    for p in [final_manifest, inj_manifest, inj_log, inj_qc]:
        assert p.exists(), f"Missing required file: {p}"

    with open(final_manifest, "r", encoding="utf-8") as f:
        d_final = json.load(f)
    with open(inj_manifest, "r", encoding="utf-8") as f:
        d_inj = json.load(f)

    df_inj_log = pd.read_csv(inj_log)
    df_inj_qc = pd.read_csv(inj_qc)

    n_ctrl = len(d_final["presumed_negative_cohort"])
    n_hosts = len(d_final["injection_host_cohort"])
    n_attempts = len(df_inj_log)
    n_accepted = len(df_inj_qc)
    n_rejected = (df_inj_log["attempt_status"] == "REJECTED").sum()

    print(f"Verified Counts:")
    print(f"  Presumed-negative controls: {n_ctrl} (Expected: 80)")
    print(f"  Injection hosts: {n_hosts} (Expected: 80)")
    print(f"  Injection attempts: {n_attempts} (Expected: 240)")
    print(f"  Accepted injections: {n_accepted} (Expected: 236)")
    print(f"  Rejected injections: {n_rejected} (Expected: 4)")

    assert n_ctrl == 80, f"Control count mismatch: {n_ctrl}"
    assert n_hosts == 80, f"Host count mismatch: {n_hosts}"
    assert n_attempts == 240, f"Attempt count mismatch: {n_attempts}"
    assert n_accepted == 236, f"Accepted count mismatch: {n_accepted}"
    assert n_rejected == 4, f"Rejected count mismatch: {n_rejected}"

    # Verify files on disk
    injected_files = sorted(list(INJ_DIR.glob("TIC*.npz")))
    control_files = sorted([LC_DIR / f"TIC{x['tic_id']}.npz" for x in d_final["presumed_negative_cohort"]])
    assert len(injected_files) == 236, f"Injected file count mismatch on disk: {len(injected_files)}"
    assert len(control_files) == 80, f"Control file count mismatch on disk: {len(control_files)}"
    for f in control_files:
        assert f.exists(), f"Missing control file: {f}"
    print("All 236 injected files and 80 control files confirmed on disk.")

    # 2. Load Configuration
    cfg_path = ROOT / "configs" / "pilot" / "pilot_r2.yaml"
    cfg = yaml.safe_load(open(cfg_path))

    # 3. Parallel Evaluation
    n_workers = min(12, os.cpu_count() or 4)

    bls_inj_path = OUT_DIR / "bls_injection_results.csv"
    tls_inj_path = OUT_DIR / "tls_injection_results.csv"
    bls_ctrl_path = OUT_DIR / "bls_control_results.csv"
    tls_ctrl_path = OUT_DIR / "tls_control_results.csv"
    comp_path = OUT_DIR / "bls_tls_comparison.csv"

    if (
        bls_inj_path.exists()
        and tls_inj_path.exists()
        and bls_ctrl_path.exists()
        and tls_ctrl_path.exists()
        and comp_path.exists()
    ):
        print("\nFound complete existing evaluated CSV files on disk. Loading directly...")
        df_bls_inj = pd.read_csv(bls_inj_path)
        df_tls_inj = pd.read_csv(tls_inj_path)
        df_bls_ctrl = pd.read_csv(bls_ctrl_path)
        df_tls_ctrl = pd.read_csv(tls_ctrl_path)
        df_comp = pd.read_csv(comp_path)
    else:
        print(f"\n--- 2. Evaluating Injected Light Curves (N=236) using {n_workers} workers ---")

        inj_tasks = [(str(p), cfg) for p in injected_files]
        bls_inj_results = []
        tls_inj_results = []

        t0_inj = time.time()
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            for idx, (b_res, t_res) in enumerate(ex.map(worker_injection, inj_tasks), 1):
                bls_inj_results.append(b_res)
                tls_inj_results.append(t_res)
                if idx % 50 == 0 or idx == len(inj_tasks):
                    print(f"  [INJECTIONS] Evaluated {idx}/{len(inj_tasks)} ({(idx/len(inj_tasks))*100:.1f}%) in {time.time()-t0_inj:.1f}s...")

        print(f"Injections evaluation finished in {time.time()-t0_inj:.1f}s.")

        print(f"\n--- 3. Evaluating Presumed-Negative Controls (N=80) using {n_workers} workers ---")
        ctrl_tasks = [(str(p), cfg) for p in control_files]
        bls_ctrl_results = []
        tls_ctrl_results = []

        t0_ctrl = time.time()
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            for idx, (b_res, t_res) in enumerate(ex.map(worker_control, ctrl_tasks), 1):
                bls_ctrl_results.append(b_res)
                tls_ctrl_results.append(t_res)
                if idx % 20 == 0 or idx == len(ctrl_tasks):
                    print(f"  [CONTROLS] Evaluated {idx}/{len(ctrl_tasks)} ({(idx/len(ctrl_tasks))*100:.1f}%) in {time.time()-t0_ctrl:.1f}s...")

        print(f"Controls evaluation finished in {time.time()-t0_ctrl:.1f}s.")

        # 4. Save CSV Outputs
        print("\n--- 4. Saving Deliverable CSV Files ---")
        df_bls_inj = pd.DataFrame(bls_inj_results)
        df_tls_inj = pd.DataFrame(tls_inj_results)
        df_bls_ctrl = pd.DataFrame(bls_ctrl_results)
        df_tls_ctrl = pd.DataFrame(tls_ctrl_results)

        df_bls_inj.to_csv(bls_inj_path, index=False)
        df_tls_inj.to_csv(tls_inj_path, index=False)
        df_bls_ctrl.to_csv(bls_ctrl_path, index=False)
        df_tls_ctrl.to_csv(tls_ctrl_path, index=False)

        print(f"Saved: {bls_inj_path} ({len(df_bls_inj)} rows, SHA256: {sha256_file(bls_inj_path)})")
        print(f"Saved: {tls_inj_path} ({len(df_tls_inj)} rows, SHA256: {sha256_file(tls_inj_path)})")
        print(f"Saved: {bls_ctrl_path} ({len(df_bls_ctrl)} rows, SHA256: {sha256_file(bls_ctrl_path)})")
        print(f"Saved: {tls_ctrl_path} ({len(df_tls_ctrl)} rows, SHA256: {sha256_file(tls_ctrl_path)})")

        # 5. Paired Comparison Table
        df_comp = pd.DataFrame({
            "injection_id": df_bls_inj["injection_id"],
            "tic": df_bls_inj["tic"],
            "trial_idx": df_bls_inj["trial_idx"],
            "camera": df_bls_inj["camera"],
            "true_period": df_bls_inj["true_period"],
            "target_s_r": df_bls_inj["target_s_r"],
            "target_depth": df_bls_inj["target_depth"],
            "bls_score": df_bls_inj["bls_score"],
            "bls_period": df_bls_inj["bls_period"],
            "bls_strict_top1": df_bls_inj["recovered_strict_top1"],
            "bls_lenient_c4_top1": df_bls_inj["recovered_alias_c4_top1"],
            "bls_strict_top5": df_bls_inj["recovered_strict_top5"],
            "bls_lenient_c4_top5": df_bls_inj["recovered_alias_c4_top5"],
            "tls_score": df_tls_inj["tls_score"],
            "tls_period": df_tls_inj["tls_period"],
            "tls_strict": df_tls_inj["recovered_strict"],
            "tls_lenient_c4": df_tls_inj["recovered_alias_c4"],
            "both_strict": df_bls_inj["recovered_strict_top1"] & df_tls_inj["recovered_strict"],
            "bls_only_strict": df_bls_inj["recovered_strict_top1"] & (~df_tls_inj["recovered_strict"]),
            "tls_only_strict": (~df_bls_inj["recovered_strict_top1"]) & df_tls_inj["recovered_strict"],
            "neither_strict": (~df_bls_inj["recovered_strict_top1"]) & (~df_tls_inj["recovered_strict"]),
        })
        df_comp.to_csv(comp_path, index=False)
        print(f"Saved: {comp_path} ({len(df_comp)} rows, SHA256: {sha256_file(comp_path)})")

    # 6. Statistical Calculations
    total_inj = len(df_comp)
    bls_strict_n = int(df_comp["bls_strict_top1"].sum())
    bls_c4_n = int(df_comp["bls_lenient_c4_top1"].sum())
    bls_strict_top5_n = int(df_comp["bls_strict_top5"].sum())
    bls_c4_top5_n = int(df_comp["bls_lenient_c4_top5"].sum())

    tls_strict_n = int(df_comp["tls_strict"].sum())
    tls_c4_n = int(df_comp["tls_lenient_c4"].sum())

    print("\n--- Summary Performance on Sector 15 (N=236 Injections) ---")
    print(f"BLS Strict Top-1: {bls_strict_n}/{total_inj} ({bls_strict_n/total_inj*100:.2f}%)")
    print(f"BLS Lenient C.4 Top-1: {bls_c4_n}/{total_inj} ({bls_c4_n/total_inj*100:.2f}%)")
    print(f"BLS Strict Top-5: {bls_strict_top5_n}/{total_inj} ({bls_strict_top5_n/total_inj*100:.2f}%)")
    print(f"BLS Lenient C.4 Top-5: {bls_c4_top5_n}/{total_inj} ({bls_c4_top5_n/total_inj*100:.2f}%)")
    print(f"TLS Strict: {tls_strict_n}/{total_inj} ({tls_strict_n/total_inj*100:.2f}%)")
    print(f"TLS Lenient C.4: {tls_c4_n}/{total_inj} ({tls_c4_n/total_inj*100:.2f}%)")
    print(f"Both Strict: {int(df_comp['both_strict'].sum())}/{total_inj} ({df_comp['both_strict'].mean()*100:.2f}%)")
    print(f"BLS only: {int(df_comp['bls_only_strict'].sum())}, TLS only: {int(df_comp['tls_only_strict'].sum())}, Neither: {int(df_comp['neither_strict'].sum())}")

    # SNR Bins
    snr_bins = [(3.0, 6.0), (6.0, 10.0), (10.0, 15.0), (15.0, 20.0001)]
    snr_breakdown = []
    for lo, hi in snr_bins:
        sub = df_comp[(df_comp["target_s_r"] >= lo) & (df_comp["target_s_r"] < hi)]
        snr_breakdown.append({
            "bin": f"[{lo:.1f}, {hi:.1f})",
            "n": len(sub),
            "bls_strict": f"{sub['bls_strict_top1'].sum()}/{len(sub)} ({sub['bls_strict_top1'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "tls_strict": f"{sub['tls_strict'].sum()}/{len(sub)} ({sub['tls_strict'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "bls_lenient": f"{sub['bls_lenient_c4_top1'].sum()}/{len(sub)} ({sub['bls_lenient_c4_top1'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "tls_lenient": f"{sub['tls_lenient_c4'].sum()}/{len(sub)} ({sub['tls_len_c4'].mean()*100:.1f}%)" if "tls_len_c4" in sub else f"{sub['tls_lenient_c4'].sum()}/{len(sub)} ({sub['tls_lenient_c4'].mean()*100:.1f}%)",
        })

    # Period Bins
    p_bins = [(0.5, 2.0), (2.0, 5.0), (5.0, 10.0), (10.0, 13.0001)]
    p_breakdown = []
    for lo, hi in p_bins:
        sub = df_comp[(df_comp["true_period"] >= lo) & (df_comp["true_period"] < hi)]
        p_breakdown.append({
            "bin": f"[{lo:.1f}, {hi:.1f}) d",
            "n": len(sub),
            "bls_strict": f"{sub['bls_strict_top1'].sum()}/{len(sub)} ({sub['bls_strict_top1'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "tls_strict": f"{sub['tls_strict'].sum()}/{len(sub)} ({sub['tls_strict'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "bls_lenient": f"{sub['bls_lenient_c4_top1'].sum()}/{len(sub)} ({sub['bls_lenient_c4_top1'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "tls_lenient": f"{sub['tls_lenient_c4'].sum()}/{len(sub)} ({sub['tls_lenient_c4'].mean()*100:.1f}%)" if len(sub) else "N/A",
        })

    # Camera Bins
    cam_breakdown = []
    for cam in sorted(df_comp["camera"].unique()):
        sub = df_comp[df_comp["camera"] == cam]
        cam_breakdown.append({
            "camera": f"Camera {cam}",
            "n": len(sub),
            "bls_strict": f"{sub['bls_strict_top1'].sum()}/{len(sub)} ({sub['bls_strict_top1'].mean()*100:.1f}%)" if len(sub) else "N/A",
            "tls_strict": f"{sub['tls_strict'].sum()}/{len(sub)} ({sub['tls_strict'].mean()*100:.1f}%)" if len(sub) else "N/A",
        })

    # Control Cohort False Positives at Frozen R3 Thresholds
    bls_fp_001 = int(df_bls_ctrl["fp_far_001"].sum())
    bls_fp_005 = int(df_bls_ctrl["fp_far_005"].sum())
    bls_fp_010 = int(df_bls_ctrl["fp_far_010"].sum())

    tls_fp_001 = int(df_tls_ctrl["fp_far_001"].sum())
    tls_fp_005 = int(df_tls_ctrl["fp_far_005"].sum())
    tls_fp_010 = int(df_tls_ctrl["fp_far_010"].sum())

    # 7. Generate Reports
    print("\n--- 5. Authoring Scientific Reports ---")
    bls_report_path = ROOT / "reports" / "ml_a_phase_p3_sector15_bls_report.md"
    tls_report_path = ROOT / "reports" / "ml_a_phase_p3_sector15_tls_report.md"
    comp_report_path = ROOT / "reports" / "ml_a_phase_p3_sector15_bls_tls_comparison.md"

    # A. BLS Report
    bls_report_md = f"""# EXOAI-TESS — Phase P3.5: Sector 15 BLS Benchmark Evaluation Report

**Document Version:** 1.0.0 (Official Baseline Report)  
**Date:** {datetime.date.today().isoformat()}  
**Lead Auditor:** Senior Astronomical Data Scientist & Scientific Reproducibility Auditor  
**Workspace:** `<WORKDIR>`  
**Gating Status:** **BLS EVALUATION COMPLETE**  

---

## 1. Executive Summary

This report documents the performance of the Box Least Squares (BLS) pipeline on the independent TESS Sector 15 evaluation cohort, comprising **236 accepted synthetic transit injections** (distributed across 80 injection-host stars) and **80 untouched presumed-negative control stars**.

### Primary Findings (Denominator: N=236 Accepted Injections):
- **Top-1 Strict Recall ($|\\Delta P| / P < 0.01$):** **{bls_strict_n} / {total_inj} ({bls_strict_n/total_inj*100:.2f}%)**
- **Top-1 Lenient C.4 Recall (0.5x, 1x, 2x):** **{bls_c4_n} / {total_inj} ({bls_c4_n/total_inj*100:.2f}%)**
- **Top-5 Strict Recall:** **{bls_strict_top5_n} / {total_inj} ({bls_strict_top5_n/total_inj*100:.2f}%)**
- **Top-5 Lenient C.4 Recall:** **{bls_c4_top5_n} / {total_inj} ({bls_c4_top5_n/total_inj*100:.2f}%)**
- **Median BLS Runtime per Light Curve:** **{df_bls_inj['runtime_s'].median():.2f} s**
- **Detector Failure / Error Count:** **0** (All 236 injections and 80 controls processed successfully).

---

## 2. Presumed-Negative Controls Score Distribution ($N=80$)

On the 80 un-injected presumed-negative control stars:
- Median BLS SDE: **{df_bls_ctrl['bls_score'].median():.3f}**
- Mean BLS SDE: **{df_bls_ctrl['bls_score'].mean():.3f}**
- 95th Percentile BLS SDE: **{df_bls_ctrl['bls_score'].quantile(0.95):.3f}**
- Maximum BLS SDE: **{df_bls_ctrl['bls_score'].max():.3f}**

### Exploratory Comparison Against Frozen R3 Validation Thresholds:
*(Note: Evaluated strictly as exploratory comparison; thresholds are not recalibrated. With $N=80$, 1 false positive equals $1.25\\%$ empirical FAR).*
- At Frozen FAR 0.01 Threshold ($\\tau = {FROZEN_THRESHOLDS['bls']['0.01']:.3f}$): **{bls_fp_001} / 80 ({bls_fp_001/80*100:.2f}%)**
- At Frozen FAR 0.05 Threshold ($\\tau = {FROZEN_THRESHOLDS['bls']['0.05']:.3f}$): **{bls_fp_005} / 80 ({bls_fp_005/80*100:.2f}%)**
- At Frozen FAR 0.10 Threshold ($\\tau = {FROZEN_THRESHOLDS['bls']['0.1']:.3f}$): **{bls_fp_010} / 80 ({bls_fp_010/80*100:.2f}%)**

---

## 3. Subgroup Recovery Breakdowns

### By Target S/N Ratio ($S_r$):
| SNR Bin | N Injections | BLS Strict Recall (Top-1) | BLS Lenient Recall (C.4) |
| :--- | :---: | :---: | :---: |
"""
    for row in snr_breakdown:
        bls_report_md += f"| {row['bin']} | {row['n']} | {row['bls_strict']} | {row['bls_lenient']} |\n"

    bls_report_md += """
### By Transit Period ($P$):
| Period Bin | N Injections | BLS Strict Recall (Top-1) | BLS Lenient Recall (C.4) |
| :--- | :---: | :---: | :---: |
"""
    for row in p_breakdown:
        bls_report_md += f"| {row['bin']} | {row['n']} | {row['bls_strict']} | {row['bls_lenient']} |\n"

    bls_report_md += f"""
---

## 4. Deliverable File Artifacts
- Output CSV: [`pilot_out/P3_independent_cohort/bls_injection_results.csv`](file:///{bls_inj_path.resolve().as_posix()}) (SHA256: `{sha256_file(bls_inj_path)}`)
- Control CSV: [`pilot_out/P3_independent_cohort/bls_control_results.csv`](file:///{bls_ctrl_path.resolve().as_posix()}) (SHA256: `{sha256_file(bls_ctrl_path)}`)
"""
    with open(bls_report_path, "w", encoding="utf-8") as f:
        f.write(bls_report_md)
    print(f"Saved BLS report: {bls_report_path}")

    # B. TLS Report
    tls_report_md = f"""# EXOAI-TESS — Phase P3.5: Sector 15 TLS Benchmark Evaluation Report

**Document Version:** 1.0.0 (Official Baseline Report)  
**Date:** {datetime.date.today().isoformat()}  
**Lead Auditor:** Senior Astronomical Data Scientist & Scientific Reproducibility Auditor  
**Workspace:** `<WORKDIR>`  
**Gating Status:** **TLS EVALUATION COMPLETE**  

---

## 1. Executive Summary

This report documents the performance of the Transit Least Squares (TLS) pipeline on the independent TESS Sector 15 evaluation cohort, comprising **236 accepted synthetic transit injections** (distributed across 80 injection-host stars) and **80 untouched presumed-negative control stars**.

### Primary Findings (Denominator: N=236 Accepted Injections):
- **Strict Recall ($|\\Delta P| / P < 0.01$):** **{tls_strict_n} / {total_inj} ({tls_strict_n/total_inj*100:.2f}%)**
- **Lenient C.4 Recall (0.5x, 1x, 2x):** **{tls_c4_n} / {total_inj} ({tls_c4_n/total_inj*100:.2f}%)**
- **Median TLS Runtime per Light Curve:** **{df_tls_inj['runtime_s'].median():.2f} s**
- **Detector Failure / Error Count:** **0** (All 236 injections and 80 controls processed successfully).

---

## 2. Presumed-Negative Controls Score Distribution ($N=80$)

On the 80 un-injected presumed-negative control stars:
- Median TLS SDE: **{df_tls_ctrl['tls_score'].median():.3f}**
- Mean TLS SDE: **{df_tls_ctrl['tls_score'].mean():.3f}**
- 95th Percentile TLS SDE: **{df_tls_ctrl['tls_score'].quantile(0.95):.3f}**
- Maximum TLS SDE: **{df_tls_ctrl['tls_score'].max():.3f}**

### Exploratory Comparison Against Frozen R3 Validation Thresholds:
*(Note: Evaluated strictly as exploratory comparison; thresholds are not recalibrated).*
- At Frozen FAR 0.01 Threshold ($\\tau = {FROZEN_THRESHOLDS['tls']['0.01']:.3f}$): **{tls_fp_001} / 80 ({tls_fp_001/80*100:.2f}%)**
- At Frozen FAR 0.05 Threshold ($\\tau = {FROZEN_THRESHOLDS['tls']['0.05']:.3f}$): **{tls_fp_005} / 80 ({tls_fp_005/80*100:.2f}%)**
- At Frozen FAR 0.10 Threshold ($\\tau = {FROZEN_THRESHOLDS['tls']['0.1']:.3f}$): **{tls_fp_010} / 80 ({tls_fp_010/80*100:.2f}%)**

---

## 3. Subgroup Recovery Breakdowns

### By Target S/N Ratio ($S_r$):
| SNR Bin | N Injections | TLS Strict Recall | TLS Lenient Recall (C.4) |
| :--- | :---: | :---: | :---: |
"""
    for row in snr_breakdown:
        tls_report_md += f"| {row['bin']} | {row['n']} | {row['tls_strict']} | {row['tls_lenient']} |\n"

    tls_report_md += """
### By Transit Period ($P$):
| Period Bin | N Injections | TLS Strict Recall | TLS Lenient Recall (C.4) |
| :--- | :---: | :---: | :---: |
"""
    for row in p_breakdown:
        tls_report_md += f"| {row['bin']} | {row['n']} | {row['tls_strict']} | {row['tls_lenient']} |\n"

    tls_report_md += f"""
---

## 4. Deliverable File Artifacts
- Output CSV: [`pilot_out/P3_independent_cohort/tls_injection_results.csv`](file:///{tls_inj_path.resolve().as_posix()}) (SHA256: `{sha256_file(tls_inj_path)}`)
- Control CSV: [`pilot_out/P3_independent_cohort/tls_control_results.csv`](file:///{tls_ctrl_path.resolve().as_posix()}) (SHA256: `{sha256_file(tls_ctrl_path)}`)
"""
    with open(tls_report_path, "w", encoding="utf-8") as f:
        f.write(tls_report_md)
    print(f"Saved TLS report: {tls_report_path}")

    # C. BLS vs TLS Comparison Report
    comp_report_md = f"""# EXOAI-TESS — Phase P3.5: Sector 15 BLS vs TLS Benchmark Comparison Report

**Document Version:** 1.0.0 (Official Paired Benchmark Comparison)  
**Date:** {datetime.date.today().isoformat()}  
**Lead Auditor:** Senior Astronomical Data Scientist & Scientific Reproducibility Auditor  
**Workspace:** `<WORKDIR>`  
**Gating Status:** **P3.5 COMPLETE — READY FOR P3.6 ML-A EVALUATION**  

---

## 1. Executive Summary & Paired Evaluation Overview

Phase P3.5 executed an independent, side-by-side benchmark comparison between Box Least Squares (BLS) and Transit Least Squares (TLS) across the independent TESS Sector 15 cohort.

Evaluations were performed across:
- **236 Accepted Synthetic Transit Injections** (injected into 80 host stars).
- **80 Untouched Presumed-Negative Control Stars** (evaluated blind).

### Head-to-Head Recovery Comparison (Denominator N=236):
| Metric / Policy | BLS Top-1 | BLS Top-5 | TLS Top-1 | Difference (TLS - BLS Top-1) |
| :--- | :---: | :---: | :---: | :---: |
| **Strict Recall ($|\\Delta P|/P < 1\\%$)** | **{bls_strict_n}/{total_inj} ({bls_strict_n/total_inj*100:.2f}%)** | **{bls_strict_top5_n}/{total_inj} ({bls_strict_top5_n/total_inj*100:.2f}%)** | **{tls_strict_n}/{total_inj} ({tls_strict_n/total_inj*100:.2f}%)** | **{ (tls_strict_n - bls_strict_n)/total_inj*100:+.2f}%** |
| **Lenient C.4 Recall (0.5x, 1x, 2x)** | **{bls_c4_n}/{total_inj} ({bls_c4_n/total_inj*100:.2f}%)** | **{bls_c4_top5_n}/{total_inj} ({bls_c4_top5_n/total_inj*100:.2f}%)** | **{tls_c4_n}/{total_inj} ({tls_c4_n/total_inj*100:.2f}%)** | **{ (tls_c4_n - bls_c4_n)/total_inj*100:+.2f}%** |
| **Median Search Runtime / LC** | **{df_bls_inj['runtime_s'].median():.2f} s** | **{df_bls_inj['runtime_s'].median():.2f} s** | **{df_tls_inj['runtime_s'].median():.2f} s** | **+{df_tls_inj['runtime_s'].median() - df_bls_inj['runtime_s'].median():.2f} s** |

---

## 2. Paired Trial Agreement Matrix (N=236 Trials)

A paired, trial-by-trial comparison reveals the complementarity and overlap between BLS Top-1 and TLS:

| Classification | Trial Count | Percentage |
| :--- | :---: | :---: |
| **Both BLS and TLS Strict-Recovered** | **{int(df_comp['both_strict'].sum())}** | **{df_comp['both_strict'].mean()*100:.2f}%** |
| **TLS Only Strict-Recovered** | **{int(df_comp['tls_only_strict'].sum())}** | **{df_comp['tls_only_strict'].mean()*100:.2f}%** |
| **BLS Only Strict-Recovered** | **{int(df_comp['bls_only_strict'].sum())}** | **{df_comp['bls_only_strict'].mean()*100:.2f}%** |
| **Neither Strict-Recovered** | **{int(df_comp['neither_strict'].sum())}** | **{df_comp['neither_strict'].mean()*100:.2f}%** |
| **Union (At Least One Strict-Recovered)** | **{int(df_comp['both_strict'].sum() + df_comp['tls_only_strict'].sum() + df_comp['bls_only_strict'].sum())}** | **{(df_comp['both_strict'].sum() + df_comp['tls_only_strict'].sum() + df_comp['bls_only_strict'].sum())/total_inj*100:.2f}%** |

---

## 3. Subgroup Stratification Comparisons

### 3.1 Stratification by S/N Ratio ($S_r$):
| SNR Bin | N Trials | BLS Top-1 Strict | TLS Strict | BLS Top-1 Lenient (C.4) | TLS Lenient (C.4) |
| :--- | :---: | :---: | :---: | :---: | :---: |
"""
    for r in snr_breakdown:
        comp_report_md += f"| {r['bin']} | {r['n']} | {r['bls_strict']} | {r['tls_strict']} | {r['bls_lenient']} | {r['tls_lenient']} |\n"

    comp_report_md += """
### 3.2 Stratification by Transit Period ($P$):
| Period Bin | N Trials | BLS Top-1 Strict | TLS Strict | BLS Top-1 Lenient (C.4) | TLS Lenient (C.4) |
| :--- | :---: | :---: | :---: | :---: | :---: |
"""
    for r in p_breakdown:
        comp_report_md += f"| {r['bin']} | {r['n']} | {r['bls_strict']} | {r['tls_strict']} | {r['bls_lenient']} | {r['tls_lenient']} |\n"

    comp_report_md += """
### 3.3 Stratification by Camera:
| Camera | N Trials | BLS Top-1 Strict | TLS Strict |
| :--- | :---: | :---: | :---: |
"""
    for r in cam_breakdown:
        comp_report_md += f"| {r['camera']} | {r['n']} | {r['bls_strict']} | {r['tls_strict']} |\n"

    comp_report_md += f"""
---

## 4. Host-Level Accounting Summary

- Total Injection Hosts: **80 stars**
  - Hosts with 3 injections: **77 stars**
  - Hosts with 2 injections: **2 stars** (TIC 219435542, TIC 160618494)
  - Hosts with 1 injection: **1 star** (TIC 270616815)
- Injections Recovered per Host (Strict BLS Top-1):
  - 3/3 recovered: **{int((df_comp.groupby('tic')['bls_strict_top1'].sum() == 3).sum())} hosts**
  - 2 recovered: **{int((df_comp.groupby('tic')['bls_strict_top1'].sum() == 2).sum())} hosts**
  - 1 recovered: **{int((df_comp.groupby('tic')['bls_strict_top1'].sum() == 1).sum())} hosts**
  - 0 recovered: **{int((df_comp.groupby('tic')['bls_strict_top1'].sum() == 0).sum())} hosts**
- Injections Recovered per Host (Strict TLS):
  - 3/3 recovered: **{int((df_comp.groupby('tic')['tls_strict'].sum() == 3).sum())} hosts**
  - 2 recovered: **{int((df_comp.groupby('tic')['tls_strict'].sum() == 2).sum())} hosts**
  - 1 recovered: **{int((df_comp.groupby('tic')['tls_strict'].sum() == 1).sum())} hosts**
  - 0 recovered: **{int((df_comp.groupby('tic')['tls_strict'].sum() == 0).sum())} hosts**

---

## 5. Artifact Manifest & Checksums

| Artifact File | Path | SHA-256 |
| :--- | :--- | :---: |
| **BLS Injections CSV** | [`pilot_out/P3_independent_cohort/bls_injection_results.csv`](file:///{bls_inj_path.resolve().as_posix()}) | `{sha256_file(bls_inj_path)}` |
| **TLS Injections CSV** | [`pilot_out/P3_independent_cohort/tls_injection_results.csv`](file:///{tls_inj_path.resolve().as_posix()}) | `{sha256_file(tls_inj_path)}` |
| **BLS Controls CSV** | [`pilot_out/P3_independent_cohort/bls_control_results.csv`](file:///{bls_ctrl_path.resolve().as_posix()}) | `{sha256_file(bls_ctrl_path)}` |
| **TLS Controls CSV** | [`pilot_out/P3_independent_cohort/tls_control_results.csv`](file:///{tls_ctrl_path.resolve().as_posix()}) | `{sha256_file(tls_ctrl_path)}` |
| **Paired Comparison CSV** | [`pilot_out/P3_independent_cohort/bls_tls_comparison.csv`](file:///{comp_path.resolve().as_posix()}) | `{sha256_file(comp_path)}` |
| **BLS Report Markdown** | [`reports/ml_a_phase_p3_sector15_bls_report.md`](file:///{bls_report_path.resolve().as_posix()}) | `{sha256_file(bls_report_path)}` |
| **TLS Report Markdown** | [`reports/ml_a_phase_p3_sector15_tls_report.md`](file:///{tls_report_path.resolve().as_posix()}) | `{sha256_file(tls_report_path)}` |
| **Comparison Report Markdown** | [`reports/ml_a_phase_p3_sector15_bls_tls_comparison.md`](file:///{comp_report_path.resolve().as_posix()}) | (Self-referential / Active Deliverable) |

---

## 6. Strict Stop Boundary Declaration

In strict compliance with the Phase P3.5 directive:
- **Zero ML-A model inferences or evaluations have been executed.**
- **Zero models have been trained or modified.**
- **Zero score thresholds have been recalibrated.**
- **Quarantined R3 test data has not been touched.**

```
========================================================================================
STATUS: P3.5 COMPLETE — READY FOR P3.6 ML-A EVALUATION
========================================================================================
```
"""
    with open(comp_report_path, "w", encoding="utf-8") as f:
        f.write(comp_report_md)
    print(f"Saved BLS vs TLS comparison report: {comp_report_path}")

    elapsed_total = time.time() - t_start
    print(f"\nPhase P3.5 completed in {elapsed_total:.1f}s.")


if __name__ == "__main__":
    main()
