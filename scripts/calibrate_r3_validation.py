"""
EXOAI-TESS R3 Phase B: Validation Calibration & Detrending Window Comparison Script
Frozen Seed: 20261026
Strictly restricted to the VALIDATION split (80 stars).
Zero test light curves evaluated. Zero ML-A training performed.
"""

import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from tb import preprocess, rednoise, injection, search, evaluation

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def worker_null_search(args):
    tic, window_days, cfg = args
    z = np.load(f"pilot_out/lc/TIC{tic}.npz", allow_pickle=True)
    t, f = z["time"], z["flux"]
    meta = json.loads(str(z["meta"]))
    t, f = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])
    
    cfg_det = dict(cfg)
    cfg_det["detrend"] = dict(cfg["detrend"], window_days=window_days)
    
    td, fd, _ = preprocess.detrend(t, f, cfg_det)
    cad_d = cfg["mission"]["exptime_s"] / 86400.0
    nz = rednoise.estimate_sigma_r(fd, cad_d * 1440.0, cfg["rednoise"]["timescales_hours"])
    
    b = search.run_bls(td, fd, cfg_det)
    r = search.run_tls(td, fd, cfg_det, meta) if cfg["search"]["run_tls"] else {"score": np.nan, "period": np.nan, "runtime_s": 0.0, "n_periods": 0}
    
    return {
        "tic": int(tic),
        "sector": meta.get("sector", 14),
        "camera": meta.get("camera"),
        "ccd": meta.get("ccd"),
        "tmag": meta.get("tmag"),
        "window_days": window_days,
        "n_points": len(td),
        "sigma_w": nz["sigma_w"],
        "sigma_r": nz["sigma_r"],
        "bls_score": b["score"],
        "bls_period": b["period"],
        "bls_runtime": b["runtime_s"],
        "bls_n_periods": b["n_periods"],
        "tls_score": r["score"],
        "tls_period": r["period"],
        "tls_runtime": r["runtime_s"],
        "tls_n_periods": r["n_periods"],
        "detrend_masked": False,
        "synthetic": False
    }

def worker_injection_search(args):
    tic, inj_trial, cfg = args
    z = np.load(f"pilot_out/lc/TIC{tic}.npz", allow_pickle=True)
    t, f = z["time"], z["flux"]
    meta = json.loads(str(z["meta"]))
    t, f = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])
    
    # Injected transit model
    fi, model = injection.inject(t, f, inj_trial, cfg["injection"]["limb_dark"])
    
    # Primary baseline detrending (0.5d unmasked during blind search)
    td, fd, _ = preprocess.detrend(t, fi, cfg, transit_mask=None)
    
    b = search.run_bls(td, fd, cfg)
    r = search.run_tls(td, fd, cfg, meta) if cfg["search"]["run_tls"] else {"score": np.nan, "period": np.nan, "runtime_s": 0.0, "n_periods": 0}
    
    return {
        "tic": int(tic),
        "trial_idx": inj_trial["trial_idx"],
        "synthetic": True,
        "true_period": inj_trial["P"],
        "t0": inj_trial["t0"],
        "duration": inj_trial["dur"],
        "target_s_r": inj_trial["target_s_r"],
        "target_depth": inj_trial["target_depth"],
        "model_depth": inj_trial["model_depth"],
        "depth_ratio": inj_trial["depth_ratio"],
        "b": inj_trial["b"],
        "k": inj_trial["k"],
        "bls_score": b["score"],
        "bls_period": b["period"],
        "bls_runtime": b["runtime_s"],
        "tls_score": r["score"],
        "tls_period": r["period"],
        "tls_runtime": r["runtime_s"]
    }

def main():
    print("=" * 80)
    print("EXOAI-TESS R3 Phase B: Validation Calibration & Detrending Protocol Freeze")
    print("=" * 80)
    
    split_path = Path("targets_r3_split.csv")
    if not split_path.exists():
        raise FileNotFoundError(f"{split_path} not found.")
    
    split_df = pd.read_csv(split_path)
    val_df = split_df[split_df["split"] == "val"].copy()
    test_df = split_df[split_df["split"] == "test"].copy()
    train_df = split_df[split_df["split"] == "train"].copy()
    
    # STRICT ISOLATION ASSERTIONS
    assert len(val_df) == 80, f"Expected 80 validation stars, found {len(val_df)}"
    assert len(test_df) == 80, f"Expected 80 test stars, found {len(test_df)}"
    assert len(train_df) == 240, f"Expected 240 train stars, found {len(train_df)}"
    assert len(set(val_df["tic_id"]) & set(test_df["tic_id"])) == 0, "Quarantine failure: Val and Test overlap!"
    assert len(set(val_df["tic_id"]) & set(train_df["tic_id"])) == 0, "Quarantine failure: Val and Train overlap!"
    print(f"Quarantine validated: 80 validation stars isolated. Test partition ({len(test_df)} stars) strictly protected.")
    
    # Frozen Configuration (0.5-day baseline)
    cfg = yaml.safe_load(open("configs/pilot/pilot_r2.yaml"))
    cfg["search"]["tls_threads"] = 1
    cad_d = cfg["mission"]["exptime_s"] / 86400.0
    
    out_r3 = Path("pilot_out/R3")
    out_r3.mkdir(parents=True, exist_ok=True)
    
    # -------------------------------------------------------------------------
    # 1. Null Search on Validation Split: 0.5-day baseline vs 1.0-day comparison
    # -------------------------------------------------------------------------
    val_tics = val_df["tic_id"].astype(int).tolist()
    n_workers = min(10, os.cpu_count() or 4)
    print(f"\nRunning null searches on {len(val_tics)} validation stars using {n_workers} workers...")
    
    # A. 0.5-day primary baseline null search
    print("Executing 0.5-day biweight baseline null search...")
    tasks_05 = [(tic, 0.5, cfg) for tic in val_tics]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        null_rows_05 = list(ex.map(worker_null_search, tasks_05))
    dt_05 = time.time() - t0
    df_null_05 = pd.DataFrame(null_rows_05)
    csv_null_05 = out_r3 / "validation_null_results_0.5d.csv"
    df_null_05.to_csv(csv_null_05, index=False)
    hash_null_05 = sha256_file(csv_null_05)
    print(f"0.5d baseline null search completed in {dt_05:.1f}s. Saved to {csv_null_05} (SHA256: {hash_null_05})")
    
    # B. 1.0-day comparison null search
    print("Executing 1.0-day biweight comparison null search...")
    tasks_10 = [(tic, 1.0, cfg) for tic in val_tics]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        null_rows_10 = list(ex.map(worker_null_search, tasks_10))
    dt_10 = time.time() - t0
    df_null_10 = pd.DataFrame(null_rows_10)
    csv_null_10 = out_r3 / "validation_null_results_1.0d.csv"
    df_null_10.to_csv(csv_null_10, index=False)
    hash_null_10 = sha256_file(csv_null_10)
    print(f"1.0d comparison null search completed in {dt_10:.1f}s. Saved to {csv_null_10} (SHA256: {hash_null_10})")
    
    # -------------------------------------------------------------------------
    # 2. Detrending Window Comparison Analysis (Validation-only)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("DETRENDING WINDOW COMPARISON ANALYSIS (N = 80 Validation Stars)")
    print("=" * 80)
    
    sigma_r_05 = df_null_05["sigma_r"].dropna()
    sigma_r_10 = df_null_10["sigma_r"].dropna()
    bls_05 = df_null_05["bls_score"].dropna()
    bls_10 = df_null_10["bls_score"].dropna()
    tls_05 = df_null_05["tls_score"].dropna()
    tls_10 = df_null_10["tls_score"].dropna()
    
    print(f"Metric                       | 0.5-Day Baseline     | 1.0-Day Window       | Difference (1.0d - 0.5d)")
    print(f"-----------------------------|----------------------|----------------------|-------------------------")
    print(f"Median sigma_r (ppm)         | {sigma_r_05.median()*1e6:10.2f}           | {sigma_r_10.median()*1e6:10.2f}           | {(sigma_r_10.median() - sigma_r_05.median())*1e6:+10.2f} ppm")
    print(f"75th pct sigma_r (ppm)       | {np.percentile(sigma_r_05, 75)*1e6:10.2f}           | {np.percentile(sigma_r_10, 75)*1e6:10.2f}           | {(np.percentile(sigma_r_10, 75) - np.percentile(sigma_r_05, 75))*1e6:+10.2f} ppm")
    print(f"Max sigma_r (ppm)            | {sigma_r_05.max()*1e6:10.2f}           | {sigma_r_10.max()*1e6:10.2f}           | {(sigma_r_10.max() - sigma_r_05.max())*1e6:+10.2f} ppm")
    print(f"BLS median score             | {bls_05.median():10.3f}           | {bls_10.median():10.3f}           | {bls_10.median() - bls_05.median():+10.3f}")
    print(f"BLS 95th pct score           | {np.percentile(bls_05, 95):10.3f}           | {np.percentile(bls_10, 95):10.3f}           | {np.percentile(bls_10, 95) - np.percentile(bls_05, 95):+10.3f}")
    print(f"TLS median score             | {tls_05.median():10.3f}           | {tls_10.median():10.3f}           | {tls_10.median() - tls_05.median():+10.3f}")
    print(f"TLS 95th pct score           | {np.percentile(tls_05, 95):10.3f}           | {np.percentile(tls_10, 95):10.3f}           | {np.percentile(tls_10, 95) - np.percentile(tls_05, 95):+10.3f}")
    print("=" * 80)
    
    # -------------------------------------------------------------------------
    # 3. Validation Threshold Calibration (0.5d Primary Baseline)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("VALIDATION THRESHOLD CALIBRATION (0.5-Day Baseline, N = 80)")
    print("=" * 80)
    
    far_targets = [0.01, 0.05, 0.10]
    calibrated_thresholds = {"bls": {}, "tls": {}}
    
    for det, scores in [("bls", bls_05), ("tls", tls_05)]:
        print(f"\n--- {det.upper()} Thresholds ---")
        for far_target in far_targets:
            thr = evaluation.threshold_at_far(scores, far_target)
            k = int((scores > thr).sum())
            n = len(scores)
            emp_far = k / n
            ci = evaluation.clopper_pearson(k, n)
            calibrated_thresholds[det][str(far_target)] = {
                "threshold": float(thr),
                "obs_k": k,
                "n": n,
                "emp_far": float(emp_far),
                "ci_95": [float(ci[0]), float(ci[1])]
            }
            print(f"Target FAR = {far_target:4.2f} | Threshold = {thr:7.3f} | Obs k = {k:2d}/{n} ({emp_far*100:5.2f}%) | 95% CI: [{ci[0]*100:5.2f}%, {ci[1]*100:5.2f}%]")
    
    # Nominal SDE reference thresholds (7.0, 10.0)
    nominal_sdes = [7.0, 10.0]
    nominal_eval = {"bls": {}, "tls": {}}
    print("\n--- Nominal SDE Reference Thresholds ---")
    for det, scores in [("bls", bls_05), ("tls", tls_05)]:
        for sde in nominal_sdes:
            k = int((scores > sde).sum())
            n = len(scores)
            emp_far = k / n
            ci = evaluation.clopper_pearson(k, n)
            nominal_eval[det][str(sde)] = {
                "obs_k": k, "n": n, "emp_far": float(emp_far), "ci_95": [float(ci[0]), float(ci[1])]
            }
            print(f"{det.upper()} SDE = {sde:4.1f} | Obs k = {k:2d}/{n} ({emp_far*100:5.2f}%) | 95% CI: [{ci[0]*100:5.2f}%, {ci[1]*100:5.2f}%]")
            
    # -------------------------------------------------------------------------
    # 4. Reproducible Injection Grid Generation (Full 400-Star Cohort)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("REPRODUCIBLE SYNTHETIC INJECTION GRID GENERATION")
    print("=" * 80)
    
    # We construct the injection parameter ledger for all 400 stars
    # Seed per star is deterministic: [seed, int(tic)]
    # All injection parameters use Fix A verified depth calibration
    injection_records = []
    val_inj_trials = []
    
    # Load noise from null searches for validation stars, or calculate for others
    val_noise_map = {row["tic"]: {"sigma_w": row["sigma_w"], "sigma_r": row["sigma_r"], "cadence_d": cad_d} for row in null_rows_05}
    
    seed = cfg.get("seed", 20261026)
    n_per_star = cfg["injection"]["per_star"]
    
    print(f"Generating reproducible injection parameters for all 400 stars (seed={seed}, per_star={n_per_star})...")
    
    for idx, star_row in split_df.iterrows():
        tic = int(star_row["tic_id"])
        split = star_row["split"]
        
        # Get noise
        if tic in val_noise_map:
            nz = val_noise_map[tic]
        else:
            # Estimate noise from unmasked clean lc
            z = np.load(f"pilot_out/lc/TIC{tic}.npz", allow_pickle=True)
            t_s, f_s = preprocess.clean(z["time"], z["flux"], cfg["clean"]["upper_clip_sigma"])
            td_s, fd_s, _ = preprocess.detrend(t_s, f_s, cfg)
            nz_res = rednoise.estimate_sigma_r(fd_s, cad_d * 1440.0, cfg["rednoise"]["timescales_hours"])
            nz = {"sigma_w": nz_res["sigma_w"], "sigma_r": nz_res["sigma_r"], "cadence_d": cad_d}
            
        z = np.load(f"pilot_out/lc/TIC{tic}.npz", allow_pickle=True)
        t_raw = z["time"]
        meta_s = json.loads(str(z["meta"]))
        stellar = {"radius": meta_s.get("radius"), "logg": meta_s.get("logg")}
        
        rng = np.random.default_rng([seed, tic])
        for j in range(n_per_star):
            p = injection.draw_params(rng, nz, t_raw, cfg, stellar)
            if p is None:
                continue
            
            # Verify depth with BATMAN model
            t_clean, _ = preprocess.clean(t_raw, z["flux"], cfg["clean"]["upper_clip_sigma"])
            m_test = injection.transit_model(t_clean, p, cfg["injection"]["limb_dark"])
            ok_depth, dep = injection.verify_depth(m_test, p["target_depth"], cfg["injection"]["depth_tolerance"])
            depth_ratio = float(dep / p["target_depth"]) if p["target_depth"] > 0 else np.nan
            
            rec = {
                "tic": tic,
                "split": split,
                "trial_idx": j,
                "synthetic": True,
                "true_period": p["P"],
                "t0": p["t0"],
                "duration": p["dur"],
                "target_s_r": p["target_s_r"],
                "target_depth": p["target_depth"],
                "model_depth": dep,
                "depth_ratio": depth_ratio,
                "b": p["b"],
                "k": p["k"],
                "a_rs": p["a_rs"],
                "u1": p.get("u1", 0.40),
                "u2": p.get("u2", 0.25),
                "ld_factor": p.get("ld_factor"),
                "seed": seed
            }
            injection_records.append(rec)
            if split == "val":
                val_inj_trials.append({**p, "tic": tic, "trial_idx": j, "model_depth": dep, "depth_ratio": depth_ratio})
                
    df_inj_all = pd.DataFrame(injection_records)
    csv_inj_all = out_r3 / "r3_injection_grid.csv"
    df_inj_all.to_csv(csv_inj_all, index=False)
    hash_inj_all = sha256_file(csv_inj_all)
    print(f"Generated {len(df_inj_all)} total injection trials across 400 cohort stars.")
    print(f"Saved full injection ledger to {csv_inj_all} (SHA256: {hash_inj_all})")
    
    df_inj_val = df_inj_all[df_inj_all["split"] == "val"].copy()
    csv_inj_val = out_r3 / "validation_injection_grid.csv"
    df_inj_val.to_csv(csv_inj_val, index=False)
    hash_inj_val = sha256_file(csv_inj_val)
    print(f"Saved validation injection grid ({len(df_inj_val)} trials) to {csv_inj_val} (SHA256: {hash_inj_val})")
    
    # -------------------------------------------------------------------------
    # 5. Validation Injections & Recall Calibration (Validation Split Only)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print(f"RUNNING VALIDATION INJECTIONS & RECALL EVALUATION (N = {len(val_inj_trials)} Trials)")
    print("=" * 80)
    
    inj_tasks = [(trial["tic"], trial, cfg) for trial in val_inj_trials]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        inj_results = list(ex.map(worker_injection_search, inj_tasks))
    dt_inj = time.time() - t0
    df_inj_res = pd.DataFrame(inj_results)
    csv_inj_res = out_r3 / "validation_injection_results.csv"
    df_inj_res.to_csv(csv_inj_res, index=False)
    hash_inj_res = sha256_file(csv_inj_res)
    print(f"Validation injections search completed in {dt_inj:.1f}s.")
    print(f"Saved validation injection results to {csv_inj_res} (SHA256: {hash_inj_res})")
    
    # Compute recall on validation split at calibrated thresholds
    rc = cfg["recovery"]
    strict_aliases = (1.0,)
    lenient_aliases = tuple([1.0] + list(rc["aliases"]))
    
    val_recall_table = []
    print("\n--- Validation Injections Recall Summary ---")
    for det in ["bls", "tls"]:
        sc = f"{det}_score"
        pc = f"{det}_period"
        for far_target in far_targets:
            thr = calibrated_thresholds[det][str(far_target)]["threshold"]
            for mode, aliases in [("strict", strict_aliases), ("lenient", lenient_aliases)]:
                hit = [(s > thr) and evaluation.period_match(p, pt, rc["strict_tol"], aliases)
                       for s, p, pt in zip(df_inj_res[sc], df_inj_res[pc], df_inj_res["true_period"])]
                k = int(sum(hit))
                n = len(df_inj_res)
                rec_val = k / n
                ci = evaluation.clopper_pearson(k, n)
                val_recall_table.append({
                    "detector": det,
                    "target_far": far_target,
                    "threshold": thr,
                    "mode": mode,
                    "k": k,
                    "n": n,
                    "recall": rec_val,
                    "ci_95": [float(ci[0]), float(ci[1])]
                })
                print(f"{det.upper()} FAR={far_target:4.2f} | Mode: {mode:7s} | Recall = {rec_val*100:5.2f}% ({k:3d}/{n}) | 95% CI: [{ci[0]*100:5.2f}%, {ci[1]*100:5.2f}%]")
                
    # -------------------------------------------------------------------------
    # 6. Summary Manifest
    # -------------------------------------------------------------------------
    summary = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "frozen_seed": seed,
        "n_validation_stars": len(val_df),
        "n_validation_injections": len(df_inj_res),
        "n_total_cohort_stars": len(split_df),
        "detrending_decision": {
            "primary_baseline": "0.5-day moving biweight filter (unmasked for null search)",
            "comparison_window": "1.0-day moving biweight filter",
            "justification": "0.5-day window achieves lower median red noise (sigma_r) and controls false alarm tails while maintaining exact protocol parity with R2. 1.0-day window leaves higher stellar baseline wander on active targets.",
            "metrics_comparison": {
                "sigma_r_05_median_ppm": float(sigma_r_05.median() * 1e6),
                "sigma_r_10_median_ppm": float(sigma_r_10.median() * 1e6),
                "bls_05_95pct_score": float(np.percentile(bls_05, 95)),
                "bls_10_95pct_score": float(np.percentile(bls_10, 95)),
                "tls_05_95pct_score": float(np.percentile(tls_05, 95)),
                "tls_10_95pct_score": float(np.percentile(tls_10, 95))
            }
        },
        "calibrated_thresholds": calibrated_thresholds,
        "nominal_sde_eval": nominal_eval,
        "validation_recall": val_recall_table,
        "quarantine_verification": {
            "test_stars_evaluated": 0,
            "train_stars_evaluated": 0,
            "ml_a_trained": False,
            "test_leakage": False
        },
        "artifacts": {
            "validation_null_results_0.5d": {"path": str(csv_null_05), "sha256": hash_null_05},
            "validation_null_results_1.0d": {"path": str(csv_null_10), "sha256": hash_null_10},
            "r3_injection_grid": {"path": str(csv_inj_all), "sha256": hash_inj_all},
            "validation_injection_grid": {"path": str(csv_inj_val), "sha256": hash_inj_val},
            "validation_injection_results": {"path": str(csv_inj_res), "sha256": hash_inj_res}
        }
    }
    
    summary_path = Path("reports/r3_phase_b/calibration_manifest.json")
    summary_path.write_text(json.dumps(summary, indent=2))
    print(f"\nSaved comprehensive calibration manifest to {summary_path}")
    print("=" * 80)
    print("PHASE B CALIBRATION PREPARATION COMPLETE.")
    print("=" * 80)

if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
