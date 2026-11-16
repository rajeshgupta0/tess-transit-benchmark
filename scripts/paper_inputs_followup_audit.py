#!/usr/bin/env python3
"""
scripts/paper_inputs_followup_audit.py

Read-only forensic audit and parity verification of ML-A v2 scores,
protocol specifications, preprocessing differences, and gated tables.
"""

import json
import logging
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tb.detectors.ml_a import TransitCNN, extract_bls_candidates, phase_fold_and_bin
import tb.preprocess as preprocess

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("followup_audit")

ROOT = Path(__file__).resolve().parent.parent

def compute_percentiles(scores):
    s = np.array(scores)
    return {
        "n": len(s),
        "min": float(np.min(s)),
        "median": float(np.median(s)),
        "mean": float(np.mean(s)),
        "p95": float(np.percentile(s, 95)),
        "max": float(np.max(s)),
    }

def main():
    logger.info("Starting Follow-up Audit Script (Command 368)...")

    # 1. Load ML-A v2 Checkpoint
    v2_ckpt = ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin"
    logger.info(f"Loading ML-A v2 checkpoint: {v2_ckpt}")
    ckpt_data = torch.load(v2_ckpt, map_location="cpu", weights_only=True)
    state_dict = ckpt_data["model_state_dict"] if isinstance(ckpt_data, dict) and "model_state_dict" in ckpt_data else ckpt_data
    model_v2 = TransitCNN(global_bins=201, local_bins=61)
    model_v2.load_state_dict(state_dict)
    model_v2.eval()

    # Preprocessing config (identical across R3, P3, R4)
    cfg_detrend = {
        "method": "biweight",
        "window_days": 0.5,
        "break_tolerance_days": 0.5,
        "edge_cutoff_days": 0.0,
    }

    # ---------------------------------------------------------
    # Cohort 1: R3 Validation Controls (N=80)
    # ---------------------------------------------------------
    logger.info("Scoring Cohort 1: R3 Validation Controls (N=80)...")
    split_df = pd.read_csv(ROOT / "targets_r3_split.csv")
    r3_val_tics = split_df[split_df["split"] == "val"]["tic"].tolist()
    assert len(r3_val_tics) == 80, f"Expected 80 val TICs, found {len(r3_val_tics)}"

    r3_val_max_scores = []
    r3_val_all_scores = []

    for tic in r3_val_tics:
        lc_path = ROOT / "pilot_out" / "lc" / f"TIC{tic}.npz"
        z = np.load(lc_path)
        t_raw, f_raw = z["time"], z["flux"]
        t_clean, f_clean = preprocess.clean(t_raw, f_raw, upper_clip_sigma=5.0)
        td, fd, _ = preprocess.detrend(t_clean, f_clean, cfg_detrend)

        cands = extract_bls_candidates(
            td, fd, n_candidates=5, period_min=0.5, period_max=13.0, durations=[0.04, 0.08, 0.12, 0.20]
        )
        views_g, views_l = [], []
        for c in cands:
            g, l = phase_fold_and_bin(
                td, fd, period=c["period"], t0=c["t0"], duration=c["duration"], global_bins=201, local_bins=61
            )
            views_g.append(g)
            views_l.append(l)

        with torch.no_grad():
            xg = torch.tensor(np.array(views_g), dtype=torch.float32)
            xl = torch.tensor(np.array(views_l), dtype=torch.float32)
            scs = torch.sigmoid(model_v2(xg, xl, return_logits=True)).cpu().numpy().flatten()

        r3_val_all_scores.extend(scs.tolist())
        r3_val_max_scores.append(float(np.max(scs)))

    # ---------------------------------------------------------
    # Cohort 2: Sector 15 Controls (N=80)
    # ---------------------------------------------------------
    logger.info("Scoring Cohort 2: Sector 15 Controls (N=80)...")
    s15_ctrl_df = pd.read_csv(ROOT / "pilot_out" / "P3_independent_cohort" / "ml_a_control_results.csv")
    s15_ctrl_tics = s15_ctrl_df["tic"].tolist()
    assert len(s15_ctrl_tics) == 80, f"Expected 80 S15 control TICs, found {len(s15_ctrl_tics)}"

    s15_ctrl_max_scores = []
    s15_ctrl_all_scores = []

    # Also test parity with cached views
    cache_path = ROOT / "pilot_out" / "P3_independent_cohort" / "ml_a_extracted_features_cache.pkl"
    import pickle
    with open(cache_path, "rb") as f:
        p3_cache = pickle.load(f)
    p3_ctrl_cache = {d["tic"]: d for d in p3_cache if not d["is_injection"]}

    parity_diffs = []
    for tic in s15_ctrl_tics:
        lc_path = ROOT / "pilot_out" / "P3_independent_cohort" / "lc" / f"TIC{tic}.npz"
        z = np.load(lc_path)
        t_raw, f_raw = z["time"], z["flux"]
        t_clean, f_clean = preprocess.clean(t_raw, f_raw, upper_clip_sigma=5.0)
        td, fd, _ = preprocess.detrend(t_clean, f_clean, cfg_detrend)

        cands = extract_bls_candidates(
            td, fd, n_candidates=5, period_min=0.5, period_max=13.0, durations=[0.04, 0.08, 0.12, 0.20]
        )
        views_g, views_l = [], []
        for c in cands:
            g, l = phase_fold_and_bin(
                td, fd, period=c["period"], t0=c["t0"], duration=c["duration"], global_bins=201, local_bins=61
            )
            views_g.append(g)
            views_l.append(l)

        with torch.no_grad():
            xg = torch.tensor(np.array(views_g), dtype=torch.float32)
            xl = torch.tensor(np.array(views_l), dtype=torch.float32)
            scs = torch.sigmoid(model_v2(xg, xl, return_logits=True)).cpu().numpy().flatten()

        s15_ctrl_all_scores.extend(scs.tolist())
        s15_ctrl_max_scores.append(float(np.max(scs)))

        # Compare with cached views for parity
        cached_item = p3_ctrl_cache.get(tic)
        if cached_item is not None:
            cg = np.array(cached_item["views_g"])
            cl = np.array(cached_item["views_l"])
            with torch.no_grad():
                c_scs = torch.sigmoid(model_v2(torch.tensor(cg, dtype=torch.float32), torch.tensor(cl, dtype=torch.float32), return_logits=True)).cpu().numpy().flatten()
            max_diff = np.max(np.abs(scs - c_scs))
            parity_diffs.append(max_diff)

    logger.info(f"Sector 15 Control Parity Check: max absolute score difference = {max(parity_diffs):.2e}")

    # ---------------------------------------------------------
    # Cohort 3: R4 Evaluation Controls (N=80)
    # ---------------------------------------------------------
    logger.info("Reading Cohort 3: R4 Evaluation Controls (N=80)...")
    r4_eval_df = pd.read_csv(ROOT / "reports" / "r4_evaluation" / "r4_eval_control_far.csv")
    r4_eval_max_scores = r4_eval_df["mla_max_score"].tolist()

    # ---------------------------------------------------------
    # Cohort 4: R4 Calibration Controls (N=80)
    # ---------------------------------------------------------
    logger.info("Reading Cohort 4: R4 Calibration Controls (N=80)...")
    r4_cal_df = pd.read_csv(ROOT / "reports" / "r4_evaluation" / "r4_cal_control_diagnostic.csv")
    r4_cal_max_scores = r4_cal_df["mla_max_score"].tolist()

    # ---------------------------------------------------------
    # Cohort 5: Sector 14 Val Injections (N=238)
    # ---------------------------------------------------------
    logger.info("Scoring Cohort 5: Sector 14 Val Injections (N=238)...")
    m3_val_views = np.load(ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_views_val.npz")
    xg_val, xl_val = m3_val_views["xg"], m3_val_views["xl"]
    with torch.no_grad():
        v2_val_scs = torch.sigmoid(model_v2(torch.tensor(xg_val, dtype=torch.float32), torch.tensor(xl_val, dtype=torch.float32), return_logits=True)).cpu().numpy().flatten()
    val_cands_df = pd.read_csv(ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv")
    val_cands_df["v2_score"] = v2_val_scs
    s14_val_inj_max_scores = val_cands_df.groupby(["tic", "trial_idx"])["v2_score"].max().tolist()

    # ---------------------------------------------------------
    # Cohort 6: Sector 15 Injections (N=236)
    # ---------------------------------------------------------
    logger.info("Scoring Cohort 6: Sector 15 Injections (N=236)...")
    p3_inj_cache = [d for d in p3_cache if d["is_injection"] and d["success"]]
    s15_inj_max_scores = []
    s15_inj_all_scores = []
    for item in p3_inj_cache:
        cg = np.array(item["views_g"])
        cl = np.array(item["views_l"])
        with torch.no_grad():
            scs = torch.sigmoid(model_v2(torch.tensor(cg, dtype=torch.float32), torch.tensor(cl, dtype=torch.float32), return_logits=True)).cpu().numpy().flatten()
        s15_inj_all_scores.extend(scs.tolist())
        s15_inj_max_scores.append(float(np.max(scs)))

    # ---------------------------------------------------------
    # Cohort 7: R4 Injections (N=478 accepted)
    # ---------------------------------------------------------
    logger.info("Reading Cohort 7: R4 Injections (N=478)...")
    r4_inj_df = pd.read_csv(ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv")
    r4_acc = r4_inj_df[r4_inj_df["attempt_status"] == "ACCEPTED"]
    r4_inj_max_scores = r4_acc["mla_score"].tolist()

    # Summarize results
    summary = {
        "r3_val_controls_max": compute_percentiles(r3_val_max_scores),
        "r3_val_controls_all": compute_percentiles(r3_val_all_scores),
        "s15_controls_max": compute_percentiles(s15_ctrl_max_scores),
        "s15_controls_all": compute_percentiles(s15_ctrl_all_scores),
        "r4_eval_controls_max": compute_percentiles(r4_eval_max_scores),
        "r4_cal_controls_max": compute_percentiles(r4_cal_max_scores),
        "s14_val_inj_max": compute_percentiles(s14_val_inj_max_scores),
        "s15_inj_max": compute_percentiles(s15_inj_max_scores),
        "r4_inj_max": compute_percentiles(r4_inj_max_scores),
    }

    out_file = ROOT / "reports" / "paper_inputs" / "mla_v2_cross_sector_scoring_audit.json"
    with open(out_file, "w") as f:
        json.dump(summary, f, indent=2)
    logger.info(f"Saved audit summary to {out_file}")

    print("=== SUMMARY OF ML-A V2 SCORES ===")
    for k, v in summary.items():
        print(f"{k:25s}: N={v['n']:4d}, min={v['min']:.6f}, median={v['median']:.6f}, mean={v['mean']:.6f}, p95={v['p95']:.6f}, max={v['max']:.6f}")

if __name__ == "__main__":
    main()
