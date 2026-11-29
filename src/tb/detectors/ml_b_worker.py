"""Lightweight multiprocessing workers for BLS candidate/view extraction (no torch/sklearn imports)."""

from __future__ import annotations

import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["NUMBA_NUM_THREADS"] = "1"

import warnings
from pathlib import Path
from typing import Any

import numpy as np

warnings.filterwarnings("ignore", category=UserWarning)

_MODS: Any = None


def init_bls_worker() -> None:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    os.environ["NUMBA_NUM_THREADS"] = "1"
    warnings.filterwarnings("ignore", category=UserWarning)
    global _MODS
    from astropy.timeseries import BoxLeastSquares
    from tb import injection, preprocess
    from tb.detectors.ml_a import phase_fold_and_bin
    from tb.detectors.ml_b import count_observed_transits, candidates_to_feature_matrix, FEATURE_NAMES

    _MODS = (
        BoxLeastSquares,
        injection,
        preprocess,
        phase_fold_and_bin,
        count_observed_transits,
        candidates_to_feature_matrix,
        FEATURE_NAMES,
    )


def _extract_cands(td: np.ndarray, fd: np.ndarray, n_candidates: int = 5) -> list[dict[str, float]]:
    BoxLeastSquares, _, _, _, count_observed_transits, _, _ = _MODS
    durs = [0.04, 0.08, 0.12, 0.2]
    bls = BoxLeastSquares(td, fd)
    periods = bls.autoperiod(durs, minimum_period=0.5, maximum_period=13.0, frequency_factor=1.0)
    periods = periods[(periods >= 0.5) & (periods <= 13.0)]
    if len(periods) == 0:
        return []
    res = bls.power(periods, durs, objective="snr")
    power = np.asarray(res.power, dtype=float)
    per_arr = np.asarray(res.period, dtype=float)
    dur_arr = np.asarray(res.duration, dtype=float)
    t0_arr = np.asarray(res.transit_time, dtype=float)
    depth_arr = np.asarray(res.depth, dtype=float)

    p_mean = float(np.mean(power))
    p_std = float(np.std(power))
    if not np.isfinite(p_std) or p_std <= 1e-12:
        p_std = 1.0

    sorted_indices = np.argsort(power)[::-1]
    selected: list[dict[str, float]] = []
    for idx in sorted_indices:
        p = float(per_arr[idx])
        if not (0.5 <= p <= 13.0):
            continue
        if any(abs(p - c["period"]) / c["period"] < 0.02 for c in selected):
            continue
        pk = float(power[idx])
        t0 = float(t0_arr[idx])
        dur = float(dur_arr[idx])
        depth = float(depth_arr[idx])
        top1_pow = selected[0]["peak_power"] if selected else pk
        selected.append(
            {
                "rank": float(len(selected) + 1),
                "period": p,
                "t0": t0,
                "duration": dur,
                "peak_power": pk,
                "sde": float((pk - p_mean) / p_std),
                "power_ratio_top1": float(pk / top1_pow) if top1_pow > 1e-12 else 0.0,
                "log_period": float(np.log(max(p, 1e-12))),
                "depth": depth if np.isfinite(depth) else 0.0,
                "n_transits": float(count_observed_transits(td, p, t0, dur)),
            }
        )
        if len(selected) >= n_candidates:
            break
    return selected


def worker_r3_task(task: dict) -> dict:
    np.seterr(all="ignore")
    _, injection, preprocess, _, _, _, _ = _MODS
    tic = int(task["tic"])
    trial_idx = int(task["trial_idx"])
    split = str(task["split"])
    lc_path = Path(task["lc_path"])
    z = np.load(lc_path, allow_pickle=True)
    t_raw = np.asarray(z["time"], dtype=float)
    f_raw = np.asarray(z["flux"], dtype=float)

    if trial_idx >= 0:
        inj_params = {
            "P": float(task["true_period"]),
            "t0": float(task["t0"]),
            "b": float(task["b"]),
            "k": float(task["k"]),
            "a_rs": float(task["a_rs"]),
        }
        ld = [float(task["u1"]), float(task["u2"])]
        f_work, _ = injection.inject(t_raw, f_raw, inj_params, ld)
    else:
        f_work = f_raw

    tc, fc = preprocess.clean(t_raw, f_work, upper_clip_sigma=5.0)
    td, fd, _ = preprocess.detrend(tc, fc, {"detrend": {"method": "biweight", "window_days": 0.5}})
    cands = _extract_cands(td, fd, n_candidates=5)
    return {"tic": tic, "trial_idx": trial_idx, "split": split, "cands": cands}


def worker_lc_views_features_task(task: dict) -> dict:
    np.seterr(all="ignore")
    _, _, preprocess, phase_fold_and_bin, _, candidates_to_feature_matrix, _ = _MODS
    lc_path = Path(task["lc_path"])
    z = np.load(lc_path, allow_pickle=True)
    t_raw = np.asarray(z["time"], dtype=float)
    f_raw = np.asarray(z["flux"], dtype=float)
    tc, fc = preprocess.clean(t_raw, f_raw, upper_clip_sigma=5.0)
    cfg_det = {
        "detrend": {
            "method": "biweight",
            "window_days": 0.5,
            "break_tolerance_days": 0.5,
            "edge_cutoff_days": 0.0,
        }
    }
    td, fd, _ = preprocess.detrend(tc, fc, cfg_det, transit_mask=None)
    cands = _extract_cands(td, fd, n_candidates=5)
    vg, lv = [], []
    for c in cands:
        g, l = phase_fold_and_bin(
            td, fd, period=c["period"], t0=c["t0"], duration=c["duration"], global_bins=201, local_bins=61
        )
        vg.append(g)
        lv.append(l)
    xg = np.array(vg, dtype=np.float32) if vg else np.zeros((0, 201), dtype=np.float32)
    xl = np.array(lv, dtype=np.float32) if lv else np.zeros((0, 61), dtype=np.float32)
    xf = candidates_to_feature_matrix(cands)
    return {
        "cohort": task["cohort"],
        "item_id": str(task["item_id"]),
        "tic_id": int(task["tic_id"]),
        "rel_lc_path": task["rel_lc_path"],
        "cands": cands,
        "xg": xg,
        "xl": xl,
        "xf": xf,
    }
