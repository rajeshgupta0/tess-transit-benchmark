#!/usr/bin/env python3
"""
scripts/r4_evaluation/r4_detrending_sweep_v2o.py
================================================
Exploratory post hoc biweight detrending sweep on Phase R4 (478 accepted injections)
and control cohorts (B2 cal=539, B2 eval=500, R4 cal=80, R4 eval=80) across 6 settings:
  - W05_unmasked (W=0.5 d, unmasked — baseline; verified against frozen counts tol=0)
  - W05_masked   (W=0.5 d, oracle mask half-width 0.6*T14)
  - W10_unmasked (W=1.0 d, unmasked)
  - W10_masked   (W=1.0 d, oracle mask half-width 0.6*T14)
  - W03_unmasked (W=0.3 d, unmasked)
  - W20_unmasked (W=2.0 d, unmasked)

All 3 detectors (BLS, TLS, ML-A v2 with frozen weights 2fca85a5...) are evaluated
per setting. Per-setting caches are persisted incrementally in CSV and resumed if
interrupted, with SHA-256 recorded in v2o_cache_manifest.csv.

Label: EXPLORATORY (post hoc; Protocol Section 4.2 specifies 0.5 d unmasked only).
"""

from __future__ import annotations

import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["NUMBA_NUM_THREADS"] = "1"

import hashlib
import logging
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import torch

warnings.filterwarnings("ignore", category=UserWarning, module="transitleastsquares")

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("r4_detrending_sweep_v2o")

REPO_ROOT = Path(__file__).resolve().parents[2]
INJ_CSV = REPO_ROOT / "reports" / "r4_injection" / "r4_accepted_injections.csv"
UNIFIED_CSV = REPO_ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
B2_CAL_MANIFEST = REPO_ROOT / "reports" / "b2_calibration_manifest.csv"
B2_EVAL_MANIFEST = REPO_ROOT / "reports" / "b2_evaluation_manifest.csv"
R4_CAL_DIAG = REPO_ROOT / "reports" / "r4_evaluation" / "r4_cal_control_diagnostic.csv"
R4_EVAL_FAR = REPO_ROOT / "reports" / "r4_evaluation" / "r4_eval_control_far.csv"
INJ_DIR = REPO_ROOT / "pilot_out" / "R4" / "injections"
R4_LC_DIR = REPO_ROOT / "pilot_out" / "R4" / "lc"
MLA_V2_CKPT = REPO_ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin"
EXPECTED_MLA_V2_SHA256 = "2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2"

OUT_DIR = REPO_ROOT / "reports" / "r4_evaluation" / "exploratory_detrending"

BLS_DURS = [0.04, 0.06, 0.09, 0.13, 0.20, 0.30]
N_WORKERS = 14
FLUSH_EVERY = 56

SETTINGS = [
    {"name": "W05_unmasked", "window_days": 0.5, "masked": False, "reuse_ctrl_from": None},
    {"name": "W05_masked", "window_days": 0.5, "masked": True, "reuse_ctrl_from": "W05_unmasked"},
    {"name": "W10_unmasked", "window_days": 1.0, "masked": False, "reuse_ctrl_from": None},
    {"name": "W10_masked", "window_days": 1.0, "masked": True, "reuse_ctrl_from": "W10_unmasked"},
    {"name": "W03_unmasked", "window_days": 0.3, "masked": False, "reuse_ctrl_from": None},
    {"name": "W20_unmasked", "window_days": 2.0, "masked": False, "reuse_ctrl_from": None},
]

CACHE_COLS = [
    "setting",
    "window_days",
    "masked",
    "cohort",
    "item_id",
    "tic_id",
    "lc_path",
    "true_period",
    "true_duration",
    "bls_period",
    "bls_sde",
    "bls_strict_top1",
    "tls_period",
    "tls_sde",
    "tls_strict_top1",
    "mla_period",
    "mla_score",
    "mla_bls_rank",
    "mla_strict_top1",
    "mla_frontend_period",
    "mla_frontend_strict_top1",
]

_WORKER_MODS = None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _init_worker() -> None:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    os.environ["NUMBA_NUM_THREADS"] = "1"
    warnings.filterwarnings("ignore", category=UserWarning, module="transitleastsquares")
    global _WORKER_MODS
    from astropy.timeseries import BoxLeastSquares
    from transitleastsquares import transitleastsquares
    from tb import preprocess
    from tb.detectors.ml_a import extract_bls_candidates, phase_fold_and_bin

    _WORKER_MODS = (BoxLeastSquares, transitleastsquares, preprocess, extract_bls_candidates, phase_fold_and_bin)


def _eval_single_lc(task: dict) -> dict:
    BoxLeastSquares, transitleastsquares, preprocess, extract_bls_candidates, phase_fold_and_bin = _WORKER_MODS
    lc_path = REPO_ROOT / task["lc_path"]
    w = float(task["window_days"])
    masked = bool(task["masked"])
    is_inj = task["cohort"] == "R4_INJECTION"
    P = float(task["true_period"]) if is_inj else np.nan
    t0 = float(task["t0"]) if is_inj else np.nan
    T14 = float(task["true_duration"]) if is_inj else np.nan

    z = np.load(lc_path, allow_pickle=True)
    t_clean, f_clean = preprocess.clean(z["time"], z["flux"], upper_clip_sigma=5.0)
    mask = None
    if masked and is_inj:
        phase_diff = np.abs((t_clean - t0 + 0.5 * P) % P - 0.5 * P)
        mask = phase_diff <= 0.6 * T14

    cfg_det = {
        "detrend": {
            "method": "biweight",
            "window_days": w,
            "break_tolerance_days": 0.5,
            "edge_cutoff_days": 0.0,
        }
    }
    td, fd, _ = preprocess.detrend(
        t_clean, f_clean, cfg_det, transit_mask=mask, duration_days=T14 if is_inj else None
    )

    # 1. BLS Top-1
    bls = BoxLeastSquares(td, fd)
    periods = bls.autoperiod(BLS_DURS, minimum_period=0.5, maximum_period=13.0, frequency_factor=1.0)
    periods = periods[(periods >= 0.5) & (periods <= 13.0)]
    res_bls = bls.power(periods, BLS_DURS, objective="snr")
    power = np.asarray(res_bls.power)
    p_std = float(power.std())
    p_mean = float(power.mean())
    b_idx = int(np.argmax(power))
    bls_sde = float((power[b_idx] - p_mean) / p_std) if p_std > 1e-9 else 0.0
    bls_p = float(res_bls.period[b_idx])

    # 2. TLS Top-1
    tls_model = transitleastsquares(td, fd)
    res_tls = tls_model.power(
        period_min=0.5, period_max=13.0, use_threads=1, show_progress_bar=False, verbose=False
    )
    tls_sde = float(res_tls.SDE)
    tls_p = float(res_tls.period)

    # 3. ML-A Top-5 BLS candidate extraction
    cands = extract_bls_candidates(
        td, fd, n_candidates=5, period_min=0.5, period_max=13.0, durations=[0.04, 0.08, 0.12, 0.20]
    )
    vg, vl, cand_periods = [], [], []
    for c in cands:
        g, l = phase_fold_and_bin(
            td, fd, period=c["period"], t0=c["t0"], duration=c["duration"], global_bins=201, local_bins=61
        )
        vg.append(g)
        vl.append(l)
        cand_periods.append(float(c["period"]))

    return {
        "cohort": task["cohort"],
        "item_id": task["item_id"],
        "tic_id": int(task["tic_id"]),
        "lc_path": task["lc_path"],
        "true_period": P,
        "true_duration": T14,
        "bls_period": bls_p,
        "bls_sde": bls_sde,
        "tls_period": tls_p,
        "tls_sde": tls_sde,
        "cand_periods": cand_periods,
        "views_g": np.array(vg, dtype=np.float32) if vg else np.zeros((0, 201), dtype=np.float32),
        "views_l": np.array(vl, dtype=np.float32) if vl else np.zeros((0, 61), dtype=np.float32),
    }


def load_mla_model():
    from tb.detectors.ml_a import TransitCNN

    actual_sha = sha256_file(MLA_V2_CKPT)
    assert actual_sha == EXPECTED_MLA_V2_SHA256, f"ML-A v2 checksum mismatch: {actual_sha}"
    model = TransitCNN(global_bins=201, local_bins=61)
    ckpt = torch.load(MLA_V2_CKPT, map_location="cpu", weights_only=True)
    state_dict = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
    model.load_state_dict(state_dict)
    model.eval()
    return model


def build_all_tasks() -> list[dict]:
    items = []
    df_inj = pd.read_csv(INJ_CSV)
    assert len(df_inj) == 478
    for _, r in df_inj.iterrows():
        items.append({
            "cohort": "R4_INJECTION",
            "item_id": str(r["injection_id"]),
            "tic_id": int(r["tic_id"]),
            "lc_path": f"pilot_out/R4/injections/{r['injected_lc_file']}",
            "true_period": float(r["true_period"]),
            "t0": float(r["t0"]),
            "true_duration": float(r["duration"]),
        })

    df_b2c = pd.read_csv(B2_CAL_MANIFEST)
    assert len(df_b2c) == 539
    for _, r in df_b2c.iterrows():
        items.append({
            "cohort": "B2_CAL",
            "item_id": str(int(r["tic_id"])),
            "tic_id": int(r["tic_id"]),
            "lc_path": str(r["lc_path"]),
            "true_period": np.nan,
            "t0": np.nan,
            "true_duration": np.nan,
        })

    df_b2e = pd.read_csv(B2_EVAL_MANIFEST)
    assert len(df_b2e) == 500
    for _, r in df_b2e.iterrows():
        items.append({
            "cohort": "B2_EVAL",
            "item_id": str(int(r["tic_id"])),
            "tic_id": int(r["tic_id"]),
            "lc_path": str(r["lc_path"]),
            "true_period": np.nan,
            "t0": np.nan,
            "true_duration": np.nan,
        })

    df_r4c = pd.read_csv(R4_CAL_DIAG)
    assert len(df_r4c) == 80
    for _, r in df_r4c.iterrows():
        tid = int(r["tic_id"])
        items.append({
            "cohort": "R4_CAL",
            "item_id": str(tid),
            "tic_id": tid,
            "lc_path": f"pilot_out/R4/lc/TIC{tid}.npz",
            "true_period": np.nan,
            "t0": np.nan,
            "true_duration": np.nan,
        })

    df_r4e = pd.read_csv(R4_EVAL_FAR)
    assert len(df_r4e) == 80
    for _, r in df_r4e.iterrows():
        tid = int(r["tic_id"])
        items.append({
            "cohort": "R4_EVAL",
            "item_id": str(tid),
            "tic_id": tid,
            "lc_path": f"pilot_out/R4/lc/TIC{tid}.npz",
            "true_period": np.nan,
            "t0": np.nan,
            "true_duration": np.nan,
        })

    assert len(items) == 1677
    return items


def score_batch(batch: list[dict], model, setting_name: str, window_days: float, masked: bool) -> list[dict]:
    rows = []
    all_g, all_l, map_idx = [], [], []
    for i, res in enumerate(batch):
        n_c = len(res["cand_periods"])
        for c_i in range(n_c):
            all_g.append(res["views_g"][c_i])
            all_l.append(res["views_l"][c_i])
            map_idx.append((i, c_i))

    scores_by_i: dict[int, list[float]] = {i: [] for i in range(len(batch))}
    if all_g:
        with torch.no_grad():
            tg = torch.tensor(np.array(all_g), dtype=torch.float32)
            tl = torch.tensor(np.array(all_l), dtype=torch.float32)
            logits = model(tg, tl, return_logits=True).squeeze(-1)
            probs = torch.sigmoid(logits).cpu().numpy().reshape(-1)
        for (i, _), sc in zip(map_idx, probs):
            scores_by_i[i].append(float(sc))

    for i, res in enumerate(batch):
        is_inj = res["cohort"] == "R4_INJECTION"
        P = res["true_period"]
        sc_list = scores_by_i[i]
        if sc_list:
            best_idx = int(np.argmax(sc_list))
            mla_score = float(sc_list[best_idx])
            mla_p = float(res["cand_periods"][best_idx])
            mla_rank = best_idx + 1
            fe_p = float(res["cand_periods"][0])
        else:
            mla_score = 0.0
            mla_p = np.nan
            mla_rank = 0
            fe_p = np.nan

        rows.append({
            "setting": setting_name,
            "window_days": window_days,
            "masked": masked,
            "cohort": res["cohort"],
            "item_id": res["item_id"],
            "tic_id": res["tic_id"],
            "lc_path": res["lc_path"],
            "true_period": P,
            "true_duration": res["true_duration"],
            "bls_period": res["bls_period"],
            "bls_sde": res["bls_sde"],
            "bls_strict_top1": bool(abs(res["bls_period"] - P) / P < 0.01) if is_inj else False,
            "tls_period": res["tls_period"],
            "tls_sde": res["tls_sde"],
            "tls_strict_top1": bool(abs(res["tls_period"] - P) / P < 0.01) if is_inj else False,
            "mla_period": mla_p,
            "mla_score": mla_score,
            "mla_bls_rank": mla_rank,
            "mla_strict_top1": bool(np.isfinite(mla_p) and abs(mla_p - P) / P < 0.01) if is_inj else False,
            "mla_frontend_period": fe_p,
            "mla_frontend_strict_top1": bool(np.isfinite(fe_p) and abs(fe_p - P) / P < 0.01) if is_inj else False,
        })
    return rows


def verify_baseline_parity(cache_csv: Path) -> None:
    df_c = pd.read_csv(cache_csv)
    inj = df_c[df_c["cohort"] == "R4_INJECTION"]
    b2c = df_c[df_c["cohort"] == "B2_CAL"]

    bls_raw = int(inj["bls_strict_top1"].astype(bool).sum())
    tls_raw = int(inj["tls_strict_top1"].astype(bool).sum())
    mla_raw = int(inj["mla_strict_top1"].astype(bool).sum())

    s_bls = np.sort(b2c["bls_sde"].to_numpy(dtype=float))
    k_fa = int(round(len(s_bls) * 0.05))
    tau_bls_5 = float(s_bls[len(s_bls) - k_fa])
    bls_m5 = int((inj["bls_strict_top1"].astype(bool) & (inj["bls_sde"] >= tau_bls_5)).sum())

    df_u = pd.read_csv(UNIFIED_CSV)
    acc = df_u[df_u["attempt_status"] == "ACCEPTED"]
    exp_bls_raw = int(acc["bls_strict_top1"].astype(bool).sum())
    exp_tls_raw = int(acc["tls_strict_top1"].astype(bool).sum())
    exp_mla_raw = int(acc["mla_strict_top1"].astype(bool).sum())

    ok = (bls_raw == exp_bls_raw == 261) and (bls_m5 == 173) and (tls_raw == exp_tls_raw == 232) and (mla_raw == exp_mla_raw == 191)
    status = "PASS" if ok else "FAIL"
    logger.info(
        f"BASELINE 0.5d UNMASKED PARITY [{status}] (tolerance=0): "
        f"BLS raw={bls_raw} (exp 261), BLS matched-5%={bls_m5} (exp 173, tau={tau_bls_5:.6f}), "
        f"TLS raw={tls_raw} (exp 232), ML-A raw={mla_raw} (exp 191)"
    )
    assert ok, "0.5 d unmasked baseline failed tolerance-0 parity check!"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model = load_mla_model()
    base_items = build_all_tasks()
    order_map = {(it["cohort"], it["item_id"]): idx for idx, it in enumerate(base_items)}

    manifest_rows = []
    manifest_path = OUT_DIR / "v2o_cache_manifest.csv"
    prior_runtimes = {}
    if manifest_path.exists():
        df_m_prev = pd.read_csv(manifest_path)
        prior_runtimes = {str(r["setting"]): float(r["runtime_seconds"]) for _, r in df_m_prev.iterrows()}

    for st in SETTINGS:
        sname = st["name"]
        w = st["window_days"]
        masked = st["masked"]
        reuse_from = st["reuse_ctrl_from"]
        cache_csv = OUT_DIR / f"v2o_cache_{sname}.csv"

        t_setting_start = time.time()
        existing_rows = []
        done_keys = set()
        if cache_csv.exists():
            df_prev = pd.read_csv(cache_csv)
            existing_rows = df_prev.to_dict(orient="records")
            done_keys = {(str(r["cohort"]), str(r["item_id"])) for r in existing_rows}
            logger.info(f"[{sname}] Resuming from cache: {len(done_keys)}/1677 rows already cached.")

        # Reuse proven identical control scores for masked W=0.5 / W=1.0
        if reuse_from is not None:
            src_csv = OUT_DIR / f"v2o_cache_{reuse_from}.csv"
            assert src_csv.exists(), f"Missing unmasked control cache {src_csv} for {sname}"
            df_src_ctrl = pd.read_csv(src_csv)
            df_src_ctrl = df_src_ctrl[df_src_ctrl["cohort"] != "R4_INJECTION"].copy()
            reused_added = 0
            for rec in df_src_ctrl.to_dict(orient="records"):
                key = (str(rec["cohort"]), str(rec["item_id"]))
                if key not in done_keys:
                    rec["setting"] = sname
                    rec["window_days"] = w
                    rec["masked"] = masked
                    existing_rows.append(rec)
                    done_keys.add(key)
                    reused_added += 1
            if reused_added:
                pd.DataFrame(existing_rows, columns=CACHE_COLS).to_csv(cache_csv, index=False)
                logger.info(f"[{sname}] Reused {reused_added} empty-mask identical controls from {reuse_from}.")

        pending = []
        for it in base_items:
            key = (it["cohort"], it["item_id"])
            if key not in done_keys:
                t_copy = dict(it)
                t_copy["window_days"] = w
                t_copy["masked"] = masked
                pending.append(t_copy)

        logger.info(f"[{sname}] Running {len(pending)} pending LCs on {N_WORKERS} workers...")
        if pending:
            buf = []
            done_cnt = 0
            with ProcessPoolExecutor(max_workers=N_WORKERS, initializer=_init_worker) as executor:
                futures = [executor.submit(_eval_single_lc, task) for task in pending]
                for fut in as_completed(futures):
                    buf.append(fut.result())
                    done_cnt += 1
                    if len(buf) >= FLUSH_EVERY or done_cnt == len(pending):
                        new_rows = score_batch(buf, model, sname, w, masked)
                        existing_rows.extend(new_rows)
                        pd.DataFrame(existing_rows, columns=CACHE_COLS).to_csv(cache_csv, index=False)
                        buf.clear()
                        elapsed = time.time() - t_setting_start
                        logger.info(
                            f"[{sname}] Progress {len(existing_rows)}/1677 ({done_cnt}/{len(pending)} new in {elapsed:.1f}s)"
                        )

        # Sort canonically and persist final CSV
        df_final = pd.DataFrame(existing_rows, columns=CACHE_COLS)
        df_final["_ord"] = df_final.apply(lambda r: order_map[(str(r["cohort"]), str(r["item_id"]))], axis=1)
        df_final = df_final.sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)
        assert len(df_final) == 1677, f"[{sname}] Expected 1677 rows, got {len(df_final)}"
        df_final.to_csv(cache_csv, index=False)

        dt_setting = time.time() - t_setting_start
        total_setting_runtime = (prior_runtimes.get(sname, 0.0) if not pending else dt_setting)
        c_sha = sha256_file(cache_csv)
        logger.info(f"[{sname}] COMPLETE in {total_setting_runtime:.2f}s | rows={len(df_final)} | sha256={c_sha}")

        if sname == "W05_unmasked":
            verify_baseline_parity(cache_csv)

        manifest_rows.append({
            "setting": sname,
            "window_days": w,
            "masked": masked,
            "n_rows": len(df_final),
            "runtime_seconds": round(total_setting_runtime, 2),
            "control_source": f"reused_empty_mask_identical:{reuse_from}" if reuse_from else "evaluated_direct",
            "cache_csv": str(cache_csv.relative_to(REPO_ROOT).as_posix()),
            "sha256": c_sha,
        })
        pd.DataFrame(manifest_rows).to_csv(manifest_path, index=False)

    logger.info(f"ALL 6 SETTINGS COMPLETE. Manifest saved to {manifest_path} (sha256={sha256_file(manifest_path)})")


if __name__ == "__main__":
    main()
