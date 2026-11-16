#!/usr/bin/env python3
"""
Compute BLS, TLS, and ML-A v2 scores on B2 Calibration (N=539) and Evaluation (N=500) controls.
Outputs:
  reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv
  reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv
"""

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
import torch

from tb import preprocess
from tb.detectors.ml_a import TransitCNN, extract_bls_candidates, phase_fold_and_bin
from astropy.timeseries import BoxLeastSquares
from transitleastsquares import transitleastsquares

ROOT = Path(__file__).resolve().parents[2]
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"
POSTHOC_DIR.mkdir(parents=True, exist_ok=True)

def score_single_control(task):
    lc_path_rel, tic = task
    lc_path = ROOT / lc_path_rel
    try:
        z = np.load(lc_path)
        t_clean, f_clean = preprocess.clean(z["time"], z["flux"], upper_clip_sigma=5.0)
        det_cfg = {"detrend": {"method": "biweight", "window_days": 0.5}}
        td, fd, _ = preprocess.detrend(t_clean, f_clean, det_cfg)

        # 1. BLS
        bls_durs = [0.04, 0.06, 0.09, 0.13, 0.20, 0.30]
        bls = BoxLeastSquares(td, fd)
        periods = bls.autoperiod(bls_durs, minimum_period=0.5, maximum_period=13.0, frequency_factor=1.0)
        periods = periods[(periods >= 0.5) & (periods <= 13.0)]
        res_bls = bls.power(periods, bls_durs, objective="snr")
        power = np.asarray(res_bls.power)
        p_std = float(power.std())
        p_mean = float(power.mean())
        bls_sde = float((np.max(power) - p_mean) / p_std) if p_std > 1e-9 else 0.0
        bls_period = float(periods[np.argmax(power)])

        # 2. TLS
        tls_model = transitleastsquares(td, fd)
        res_tls = tls_model.power(period_min=0.5, period_max=13.0, use_threads=1, show_progress_bar=False, verbose=False)
        tls_sde = float(res_tls.SDE)
        tls_period = float(res_tls.period)

        # 3. ML-A v2 views
        cands = extract_bls_candidates(td, fd, n_candidates=5)
        views_g, views_l = [], []
        for c in cands:
            g, l = phase_fold_and_bin(td, fd, c["period"], c["t0"], c["duration"])
            views_g.append(g)
            views_l.append(l)

        return tic, str(lc_path_rel), True, bls_sde, bls_period, tls_sde, tls_period, views_g, views_l, None
    except Exception as e:
        return tic, str(lc_path_rel), False, np.nan, np.nan, np.nan, np.nan, [], [], str(e)

def run_cohort(manifest_path, out_csv_path, model, n_workers=12):
    df_manifest = pd.read_csv(manifest_path)
    tasks = [(r["lc_path"], r["tic_id"]) for _, r in df_manifest.iterrows()]
    t0 = time.time()
    print(f"Starting {len(tasks)} controls from {manifest_path.name} with {n_workers} workers...")
    
    with ProcessPoolExecutor(max_workers=n_workers) as executor:
        results = list(executor.map(score_single_control, tasks))
    
    elapsed = time.time() - t0
    print(f"Extracted and evaluated {len(results)} controls in {elapsed:.1f}s.")

    # Batch forward pass for ML-A v2
    rows = []
    failures = 0
    for tic, lc_rel, ok, bsde, bper, tsde, tper, vg, vl, err in results:
        if not ok:
            failures += 1
            rows.append({
                "tic_id": tic,
                "lc_path": lc_rel,
                "status": "FAILED",
                "bls_sde": np.nan,
                "bls_period": np.nan,
                "tls_sde": np.nan,
                "tls_period": np.nan,
                "mla_v2_score": np.nan,
                "error": err
            })
            continue

        mla_max = np.nan
        if len(vg) > 0:
            with torch.no_grad():
                xg = torch.tensor(np.array(vg), dtype=torch.float32)
                xl = torch.tensor(np.array(vl), dtype=torch.float32)
                scores = model(xg, xl, return_logits=False).squeeze().numpy()
                if scores.ndim == 0:
                    scores = np.array([scores.item()])
                mla_max = float(np.max(scores))

        rows.append({
            "tic_id": tic,
            "lc_path": lc_rel,
            "status": "SUCCESS",
            "bls_sde": bsde,
            "bls_period": bper,
            "tls_sde": tsde,
            "tls_period": tper,
            "mla_v2_score": mla_max,
            "error": ""
        })

    df_out = pd.DataFrame(rows)
    df_out.to_csv(out_csv_path, index=False)
    print(f"Saved {len(df_out)} rows to {out_csv_path.name}. Failures: {failures}. Elapsed: {elapsed:.1f}s")
    return elapsed, failures

if __name__ == "__main__":
    t_start = time.time()
    n_workers = min(12, os.cpu_count() or 4)

    # Load ML-A v2 model
    ckpt_path = ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin"
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    model = TransitCNN(global_bins=201, local_bins=61)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    print(f"Loaded ML-A v2 from {ckpt_path.name}")

    # 1. B2 Calibration (N=539)
    cal_manifest = ROOT / "reports" / "b2_calibration_manifest_remediated.csv"
    cal_out = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
    t_cal, f_cal = run_cohort(cal_manifest, cal_out, model, n_workers=n_workers)

    # 2. B2 Evaluation (N=500)
    eval_manifest = ROOT / "reports" / "b2_evaluation_manifest_remediated.csv"
    eval_out = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"
    t_eval, f_eval = run_cohort(eval_manifest, eval_out, model, n_workers=n_workers)

    print(f"All scoring complete in {time.time() - t_start:.1f}s. Total failures: {f_cal + f_eval}.")
