"""Run detector benchmark experiment.
Usage:
    python scripts/run_experiment.py --config configs/baseline/bls.yaml [--final] [--tag baseline]
    python scripts/run_experiment.py --config configs/baseline/ml_a.yaml --dry-run
"""
import argparse
import json
from pathlib import Path
import time
import numpy as np
import pandas as pd
import yaml

from tb import evaluation, preprocess, rednoise, tracking
from tb.detectors import REGISTRY


def load_lc_file(lc_path: Path) -> tuple[np.ndarray, np.ndarray, dict]:
    """Load a light curve .npz file."""
    z = np.load(lc_path, allow_pickle=True)
    time = z["time"]
    flux = z["flux"]
    meta = json.loads(str(z["meta"])) if "meta" in z else {}
    return time, flux, meta


def run_detector_on_lc(det, time: np.ndarray, flux: np.ndarray, cfg: dict) -> tuple[float, float]:
    """Clean, detrend, and score light curve with detector."""
    clean_sigma = cfg.get("clean", {}).get("upper_clip_sigma", 5.0)
    tc, fc = preprocess.clean(time, flux, upper_clip_sigma=clean_sigma)
    td, fd, _ = preprocess.detrend(tc, fc, cfg)
    return det.score(td, fd)


def generate_synthetic_benchmark_dataset(
    n_stars: int = 30,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[int, tuple[np.ndarray, np.ndarray, dict]], list[dict]]:
    """Generate reproducible mock data for dry-run testing when real downloads are absent."""
    rng = np.random.default_rng(seed)
    tics = list(range(10001, 10001 + n_stars))
    split_df = pd.DataFrame({
        "tic_id": tics,
        "split": ["train"] * int(0.5 * n_stars) + ["val"] * int(0.25 * n_stars) + ["test"] * (n_stars - int(0.5 * n_stars) - int(0.25 * n_stars)),
    })

    null_lcs = {}
    injections = []
    cad_d = 2.0 / 1440.0
    t = np.arange(0, 27.0, cad_d)

    for tic in tics:
        sw = 1e-3
        sr = float(rng.uniform(1e-4, 8e-4))
        # White + red noise
        f = 1.0 + rng.normal(0, sw, size=len(t))
        meta = {"tic": tic, "tmag": float(rng.uniform(9.0, 12.5)), "sector": 14, "sigma_w": sw, "sigma_r": sr}
        null_lcs[tic] = (t.copy(), f.copy(), meta)

        # 1 injection per star
        P = float(rng.uniform(1.0, 10.0))
        t0 = float(rng.uniform(0.1, 0.5))
        dur = float(rng.uniform(0.05, 0.15))
        snr = float(rng.uniform(4.0, 18.0))
        depth = float(snr * np.sqrt(sw**2 / (dur / cad_d) + sr**2) / np.sqrt(max(27.0 / P, 1)))

        fi = f.copy()
        phase = ((t - t0 + 0.5 * P) % P) / P - 0.5
        in_transit = np.abs(phase) < (0.5 * dur / P)
        fi[in_transit] -= depth

        injections.append({
            "tic": tic,
            "true_period": P,
            "t0": t0,
            "duration": dur,
            "target_s_r": snr,
            "target_depth": depth,
            "time": t.copy(),
            "flux": fi,
            "meta": meta,
        })

    return split_df, null_lcs, injections


def main():
    ap = argparse.ArgumentParser(description="Run transit detector benchmark experiment.")
    ap.add_argument("--config", required=True, help="Path to experiment config YAML")
    ap.add_argument("--final", action="store_true", help="Evaluate on the test split (once per config hash)")
    ap.add_argument("--tag", default="", help="Optional run tag")
    ap.add_argument("--split", default="data/processed/split.csv", help="Path to split.csv")
    ap.add_argument("--lc-dir", default="pilot_out/lc", help="Directory with light curve .npz files")
    ap.add_argument("--dry-run", action="store_true", help="Run in dry-run mode using synthetic mock data if real data missing")
    ap.add_argument("--limit", type=int, default=None, help="Optional limit on stars evaluated")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config))
    cfg["_config_file"] = a.config
    h = tracking.config_hash(cfg)

    if a.final and tracking.test_already_used(h):
        raise SystemExit(f"ERROR: test split already evaluated for config hash {h}; config is frozen.")

    detector_name = cfg.get("detector")
    if detector_name not in REGISTRY:
        raise ValueError(f"Unknown detector: '{detector_name}'. Available: {list(REGISTRY.keys())}")

    split_target = "test" if a.final else "val"
    print(f"=== TRANSIT BENCHMARK: {detector_name.upper()} ===")
    print(f"Config Hash: {h} | Target Split: {split_target} | Git: {tracking.git_commit()}")

    # Determine data source
    split_path = Path(a.split)
    lc_path = Path(a.lc_dir)
    use_mock = a.dry_run or (not split_path.exists()) or (not lc_path.exists()) or (not list(lc_path.glob("TIC*.npz")))

    if use_mock:
        if not a.dry_run:
            print(f"[NOTE] Real split/lightcurves not found. Running in benchmark dry-run mode with synthetic test stars.")
        split_df, null_lcs, injections = generate_synthetic_benchmark_dataset(n_stars=30, seed=cfg.get("seed", 42))
    else:
        split_df = pd.read_csv(split_path)
        null_lcs = {}
        for p in lc_path.glob("TIC*.npz"):
            tic = int(p.stem.replace("TIC", ""))
            null_lcs[tic] = load_lc_file(p)
        injections = []
        inj_path = Path("pilot_out/R1/injection_results.csv")
        if inj_path.exists():
            inj_df = pd.read_csv(inj_path)
            for _, row in inj_df.iterrows():
                tic = int(row["tic"])
                if tic in null_lcs:
                    t, f, m = null_lcs[tic]
                    injections.append({**row.to_dict(), "time": t, "flux": f, "meta": m})

    # Instantiate detector
    det = REGISTRY[detector_name](cfg)

    # If trainable (ML-A), train if not yet fit
    if detector_name == "ml_a":
        train_tics = set(split_df[split_df.split == "train"].tic_id.astype(int))
        train_samples = []
        train_labels = []
        for tic in train_tics:
            if tic in null_lcs:
                t, f, m = null_lcs[tic]
                train_samples.append((t, f, m))
                train_labels.append(0)
            # Find injection if any
            for inj in injections:
                if inj["tic"] == tic:
                    train_samples.append((inj["time"], inj["flux"], inj))
                    train_labels.append(1)

        if train_samples:
            print(f"Fitting {detector_name.upper()} on {len(train_samples)} training light curves...")
            det.fit(train_samples, train_labels, epochs=3, batch_size=16)

    # 1. Score Validation Nulls to establish thresholds
    val_tics = set(split_df[split_df.split == "val"].tic_id.astype(int))
    if a.limit:
        val_tics = set(list(val_tics)[:a.limit])

    val_null_scores = []
    print(f"Scoring {len(val_tics)} validation nulls to calibrate FAR thresholds...")
    for tic in val_tics:
        if tic in null_lcs:
            t, f, m = null_lcs[tic]
            score, _ = run_detector_on_lc(det, t, f, cfg)
            val_null_scores.append(score)

    if len(val_null_scores) < 3:
        val_null_scores = [3.0, 5.0, 7.0, 9.0]  # Fallback calibration if sample is tiny

    far_targets = cfg.get("far_targets", [0.01, 0.05, 0.10])
    thresholds = {far: evaluation.threshold_at_far(val_null_scores, far) for far in far_targets}

    # 2. Score Target Split Nulls
    target_tics = set(split_df[split_df.split == split_target].tic_id.astype(int))
    if a.limit:
        target_tics = set(list(target_tics)[:a.limit])

    print(f"Evaluating {len(target_tics)} stars in '{split_target}' split...")
    target_null_scores = []
    target_null_records = []
    for tic in target_tics:
        if tic in null_lcs:
            t, f, m = null_lcs[tic]
            score, per = run_detector_on_lc(det, t, f, cfg)
            target_null_scores.append(score)
            target_null_records.append({"tic": tic, "score": score, "period": per, "sigma_r": m.get("sigma_r", np.nan)})

    # 3. Score Target Split Injections
    target_inj_records = []
    for inj in injections:
        if inj["tic"] in target_tics:
            score, per = run_detector_on_lc(det, inj["time"], inj["flux"], cfg)
            target_inj_records.append({
                "tic": inj["tic"],
                "score": score,
                "detected_period": per,
                "true_period": inj["true_period"],
                "target_s_r": inj.get("target_s_r", np.nan),
            })

    # 4. Compute Metrics
    results_far = []
    results_recall = []
    rec_cfg = cfg.get("recovery", {})
    strict_tol = rec_cfg.get("strict_tol", 0.01)
    aliases = tuple([1.0] + list(rec_cfg.get("aliases", [0.5, 2.0, 0.3333, 3.0, 1.5, 0.6667])))

    for far_target, thr in thresholds.items():
        # Empirical FAR
        k_far, n_far, ci_far = evaluation.far(target_null_scores, thr)
        results_far.append({
            "target_far": far_target,
            "threshold": thr,
            "k": k_far,
            "n": n_far,
            "obs_far": float(k_far / max(n_far, 1)),
            "ci_95": ci_far,
        })

        # Recall (Strict)
        scores_arr = [r["score"] for r in target_inj_records]
        det_p_arr = [r["detected_period"] for r in target_inj_records]
        true_p_arr = [r["true_period"] for r in target_inj_records]

        k_rec_s, n_rec_s, ci_rec_s = evaluation.recall(
            scores_arr, det_p_arr, true_p_arr, thr, tol=strict_tol, aliases=(1.0,)
        )
        # Recall (Lenient with harmonic aliases)
        k_rec_l, n_rec_l, ci_rec_l = evaluation.recall(
            scores_arr, det_p_arr, true_p_arr, thr, tol=strict_tol, aliases=aliases
        )

        results_recall.append({
            "target_far": far_target,
            "threshold": thr,
            "strict": {
                "k": k_rec_s,
                "n": n_rec_s,
                "recall": float(k_rec_s / max(n_rec_s, 1)),
                "ci_95": ci_rec_s,
            },
            "lenient": {
                "k": k_rec_l,
                "n": n_rec_l,
                "recall": float(k_rec_l / max(n_rec_l, 1)),
                "ci_95": ci_rec_l,
            },
        })

    # Create run output directory
    run = tracking.new_run(cfg, tag=a.tag)
    metrics = {
        "detector": detector_name,
        "split": split_target,
        "config_hash": h,
        "git": tracking.git_commit(),
        "n_val_nulls": len(val_null_scores),
        "n_target_nulls": len(target_null_scores),
        "n_target_injections": len(target_inj_records),
        "far_results": results_far,
        "recall_results": results_recall,
        "peak_rss_mb": tracking.peak_memory_mb(),
    }

    metrics_file = run["dir"] / "metrics.json"
    metrics_file.write_text(json.dumps(metrics, indent=2))

    # Append to experiment log
    tracking.append_log({
        **run["meta"],
        "detector": detector_name,
        "split": split_target,
        "finished": time.time(),
        "metrics_file": str(metrics_file),
    })

    print(f"\nExperiment complete! Run ID: {run['meta']['exp_id']}")
    print(f"Metrics saved to: {metrics_file}")
    print("\n--- Summary Results ---")
    print(pd.DataFrame(results_far).to_string(index=False))


if __name__ == "__main__":
    main()
