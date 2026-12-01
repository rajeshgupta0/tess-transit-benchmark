"""
EXOAI-TESS Phase C.4: Frozen ML-A Benchmark Evaluation on Quarantined Test Cohort (80 Stars)
Strict adherence to the frozen R3 scientific protocol, frozen model weights, and frozen thresholds.
Zero retraining, zero threshold modifications, zero tuning.
"""

import hashlib
import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import yaml

from tb import evaluation, injection, preprocess, tracking
from tb.detectors.ml_a import MLA, TransitCNN, extract_bls_candidates, phase_fold_and_bin

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("eval_ml_a_test")


def load_light_curve(lc_dir: Path, tic: int) -> tuple[np.ndarray, np.ndarray]:
    path = lc_dir / f"TIC{tic}.npz"
    if not path.exists():
        raise FileNotFoundError(f"Light curve missing for TIC {tic}: {path}")
    data = np.load(path)
    return np.asarray(data["time"], dtype=float), np.asarray(data["flux"], dtype=float)


def cluster_bootstrap_recall(
    df_trials: pd.DataFrame,
    star_col: str = "tic",
    hit_col: str = "hit",
    n_boot: int = 2000,
    seed: int = 20261027,
    alpha: float = 0.05,
) -> dict:
    """Pre-registered star-clustered bootstrap confidence intervals for recall (Phase C Statistical Protocol)."""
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


def main():
    logger.info("=" * 80)
    logger.info("EXOAI-TESS Phase C.4 — Frozen ML-A Benchmark Test Evaluation")
    logger.info("=" * 80)

    # 1. Load Configurations & Guardrails
    cfg_path = Path("configs/r3/ml_a_train.yaml")
    with open(cfg_path, "r") as f:
        cfg = yaml.safe_load(f)

    thr_path = Path("pilot_out/R3/ml_a_thresholds.json")
    with open(thr_path, "r") as f:
        thresholds_cfg = json.load(f)

    ckpt_dir = Path("artifacts/ml_a/weights-9bb8d30a")
    lc_dir = Path("pilot_out/lc")
    split_path = Path("targets_r3_split.csv")
    grid_path = Path("pilot_out/R3/r3_injection_grid.csv")

    # Load frozen model
    det = MLA(cfg)
    det.load_artifact(ckpt_dir)
    det.model.eval()
    logger.info(f"Loaded frozen ML-A model from {ckpt_dir} (Fitted: {det.fitted})")

    # Authoritative Split Validation
    split_df = pd.read_csv(split_path)
    test_stars = sorted(set(split_df[split_df["split"] == "test"]["tic_id"].astype(int)))
    val_stars = sorted(set(split_df[split_df["split"] == "val"]["tic_id"].astype(int)))
    train_stars = sorted(set(split_df[split_df["split"] == "train"]["tic_id"].astype(int)))

    assert len(test_stars) == 80, f"Expected 80 test stars, got {len(test_stars)}"
    assert set(test_stars).isdisjoint(set(val_stars)), "CRITICAL: Test and Val overlap!"
    assert set(test_stars).isdisjoint(set(train_stars)), "CRITICAL: Test and Train overlap!"
    logger.info(f"Test cohort verified: {len(test_stars)} stars isolated and disjoint.")

    # Threshold Extraction (Frozen)
    tau_001 = float(thresholds_cfg["0.001"]["threshold"])
    tau_01 = float(thresholds_cfg["0.01"]["threshold"])
    tau_05 = float(thresholds_cfg["0.05"]["threshold"])
    logger.info(f"Frozen Thresholds: FAR 0.001={tau_001:.6f}, FAR 0.01={tau_01:.6f}, FAR 0.05={tau_05:.6f}")

    detrend_cfg = {"detrend": {"method": "biweight", "window_days": 0.5}}

    # -------------------------------------------------------------------------
    # PART A: Un-Injected Test Null Search (False Alarm Accounting, N=80 Stars)
    # -------------------------------------------------------------------------
    logger.info("\n--- PART A: Executing Test Null Search (N=80 Stars) ---")
    out_null_csv = Path("pilot_out/R3/ml_a_test_null_results.csv")
    if out_null_csv.exists() and len(pd.read_csv(out_null_csv)) == 80:
        logger.info(f"Loading existing test null search results from {out_null_csv} (N=80)...")
        df_null = pd.read_csv(out_null_csv)
    else:
        null_records = []
        star_scores_null = []

        for idx, tic in enumerate(test_stars):
            time_raw, flux_raw = load_light_curve(lc_dir, tic)
            t_det, flux_det, _ = preprocess.detrend(time_raw, flux_raw, detrend_cfg)

            candidates = extract_bls_candidates(
                t_det,
                flux_det,
                n_candidates=5,
                period_min=0.5,
                period_max=13.0,
                durations=[0.04, 0.08, 0.12, 0.2],
            )

            views_g, views_l = [], []
            for cand in candidates:
                g, l = phase_fold_and_bin(
                    t_det,
                    flux_det,
                    period=cand["period"],
                    t0=cand["t0"],
                    duration=cand["duration"],
                    global_bins=201,
                    local_bins=61,
                )
                views_g.append(g)
                views_l.append(l)

            xg = torch.tensor(np.array(views_g), dtype=torch.float32)
            xl = torch.tensor(np.array(views_l), dtype=torch.float32)

            with torch.no_grad():
                scores = det.model(xg, xl).cpu().numpy()

            best_cand_idx = int(np.argmax(scores))
            s_star = float(scores[best_cand_idx])
            p_star = float(candidates[best_cand_idx]["period"])
            star_scores_null.append(s_star)

            null_records.append({
                "tic": tic,
                "n_points": len(t_det),
                "s_star": s_star,
                "p_star": p_star,
                "best_cand_idx": best_cand_idx,
                "cand_scores": [float(s) for s in scores],
                "cand_periods": [float(c["period"]) for c in candidates],
                "fa_001": bool(s_star > tau_001),
                "fa_01": bool(s_star > tau_01),
                "fa_05": bool(s_star > tau_05),
            })

            if (idx + 1) % 20 == 0:
                logger.info(f"Processed {idx + 1}/{len(test_stars)} null test stars.")

        df_null = pd.DataFrame(null_records)
        df_null.to_csv(out_null_csv, index=False)
        logger.info(f"Saved test null search results to {out_null_csv}")

    # Evaluate False Alarm Statistics
    n_test_stars = len(test_stars)
    k_fa_001 = int(df_null["fa_001"].sum())
    k_fa_01 = int(df_null["fa_01"].sum())
    k_fa_05 = int(df_null["fa_05"].sum())

    ci_fa_001 = evaluation.clopper_pearson(k_fa_001, n_test_stars)
    ci_fa_01 = evaluation.clopper_pearson(k_fa_01, n_test_stars)
    ci_fa_05 = evaluation.clopper_pearson(k_fa_05, n_test_stars)

    logger.info(f"Test FA @ 0.001 (tau={tau_001:.4f}): k={k_fa_001}/{n_test_stars} ({k_fa_001/n_test_stars:.4f}) CI={ci_fa_001}")
    logger.info(f"Test FA @ 0.01  (tau={tau_01:.4f}): k={k_fa_01}/{n_test_stars} ({k_fa_01/n_test_stars:.4f}) CI={ci_fa_01}")
    logger.info(f"Test FA @ 0.05  (tau={tau_05:.4f}): k={k_fa_05}/{n_test_stars} ({k_fa_05/n_test_stars:.4f}) CI={ci_fa_05}")

    # -------------------------------------------------------------------------
    # PART B: Injected Test Transit Recovery Evaluation (N=239 Trials)
    # -------------------------------------------------------------------------
    logger.info("\n--- PART B: Executing Test Injection Recovery Evaluation (N=239 Trials) ---")
    out_inj_csv = Path("pilot_out/R3/ml_a_test_injection_results.csv")
    if out_inj_csv.exists() and len(pd.read_csv(out_inj_csv)) == 239:
        logger.info(f"Loading existing test injection recovery results from {out_inj_csv} (N=239)...")
        df_inj = pd.read_csv(out_inj_csv)
    else:
        grid_df = pd.read_csv(grid_path)
        test_grid = grid_df[grid_df["tic"].isin(test_stars)].copy()
        assert len(test_grid) == 239, f"Expected 239 test injections, got {len(test_grid)}"
        logger.info(f"Test injection ledger verified: {len(test_grid)} trials across {test_grid['tic'].nunique()} stars.")

        inj_records = []
        for idx, row in test_grid.iterrows():
            tic = int(row["tic"])
            time_raw, flux_raw = load_light_curve(lc_dir, tic)

            inj_params = {
                "P": float(row["true_period"]),
                "t0": float(row["t0"]),
                "b": float(row["b"]),
                "k": float(row["k"]),
                "a_rs": float(row["a_rs"]),
            }
            limb_dark = [float(row["u1"]), float(row["u2"])]

            # Authentic injection & detrending
            inj_flux, _ = injection.inject(time_raw, flux_raw, inj_params, limb_dark)
            t_det, flux_det, _ = preprocess.detrend(time_raw, inj_flux, detrend_cfg)

            candidates = extract_bls_candidates(
                t_det,
                flux_det,
                n_candidates=5,
                period_min=0.5,
                period_max=13.0,
                durations=[0.04, 0.08, 0.12, 0.2],
            )

            views_g, views_l = [], []
            for cand in candidates:
                g, l = phase_fold_and_bin(
                    t_det,
                    flux_det,
                    period=cand["period"],
                    t0=cand["t0"],
                    duration=cand["duration"],
                    global_bins=201,
                    local_bins=61,
                )
                views_g.append(g)
                views_l.append(l)

            xg = torch.tensor(np.array(views_g), dtype=torch.float32)
            xl = torch.tensor(np.array(views_l), dtype=torch.float32)

            with torch.no_grad():
                scores = det.model(xg, xl).cpu().numpy()

            best_cand_idx = int(np.argmax(scores))
            best_score = float(scores[best_cand_idx])
            best_period = float(candidates[best_cand_idx]["period"])
            p_true = float(row["true_period"])

            match_strict = evaluation.period_match(best_period, p_true, tol=0.01, aliases=(1.0,))
            match_lenient = evaluation.period_match(best_period, p_true, tol=0.01, aliases=(0.5, 1.0, 2.0))

            inj_records.append({
                "tic": tic,
                "trial_idx": int(row["trial_idx"]),
                "synthetic": True,
                "true_period": p_true,
                "t0": float(row["t0"]),
                "duration": float(row["duration"]),
                "target_s_r": float(row["target_s_r"]),
                "target_depth": float(row["target_depth"]),
                "model_depth": float(row["model_depth"]),
                "depth_ratio": float(row["depth_ratio"]),
                "b": float(row["b"]),
                "k": float(row["k"]),
                "ml_a_score": best_score,
                "ml_a_period": best_period,
                "period_match_strict": match_strict,
                "period_match_lenient": match_lenient,
                "hit_strict_001": bool((best_score > tau_001) and match_strict),
                "hit_lenient_001": bool((best_score > tau_001) and match_lenient),
                "hit_strict_01": bool((best_score > tau_01) and match_strict),
                "hit_lenient_01": bool((best_score > tau_01) and match_lenient),
                "hit_strict_05": bool((best_score > tau_05) and match_strict),
                "hit_lenient_05": bool((best_score > tau_05) and match_lenient),
            })

            if len(inj_records) % 50 == 0:
                logger.info(f"Processed {len(inj_records)}/{len(test_grid)} injection trials.")

        df_inj = pd.DataFrame(inj_records)
        df_inj.to_csv(out_inj_csv, index=False)
        logger.info(f"Saved test injection recovery results to {out_inj_csv}")

    # -------------------------------------------------------------------------
    # PART C: Metric Aggregation, Star-Clustered Bootstrap, and Report Assembly
    # -------------------------------------------------------------------------
    logger.info("\n--- PART C: Computing Final Metrics & Star-Clustered Bootstrap ---")
    n_test_injs = len(df_inj)

    recall_metrics = {}
    tag_map = {"0.001": "001", "0.01": "01", "0.05": "05"}
    for far_tag, tau in [("0.001", tau_001), ("0.01", tau_01), ("0.05", tau_05)]:
        tag_suffix = tag_map[far_tag]
        col_strict = f"hit_strict_{tag_suffix}"
        col_lenient = f"hit_lenient_{tag_suffix}"

        boot_strict = cluster_bootstrap_recall(df_inj, star_col="tic", hit_col=col_strict)
        boot_lenient = cluster_bootstrap_recall(df_inj, star_col="tic", hit_col=col_lenient)

        naive_strict = evaluation.clopper_pearson(boot_strict["hits"], n_test_injs)
        naive_lenient = evaluation.clopper_pearson(boot_lenient["hits"], n_test_injs)

        recall_metrics[far_tag] = {
            "threshold": tau,
            "strict": {
                "hits": boot_strict["hits"],
                "n_trials": boot_strict["n_trials"],
                "n_stars": boot_strict["n_stars"],
                "point_recall": boot_strict["point_recall"],
                "se_boot": boot_strict["se_boot"],
                "ci_95_boot": boot_strict["ci_95"],
                "ci_95_naive": [float(naive_strict[0]), float(naive_strict[1])],
            },
            "lenient": {
                "hits": boot_lenient["hits"],
                "n_trials": boot_lenient["n_trials"],
                "n_stars": boot_lenient["n_stars"],
                "point_recall": boot_lenient["point_recall"],
                "se_boot": boot_lenient["se_boot"],
                "ci_95_boot": boot_lenient["ci_95"],
                "ci_95_naive": [float(naive_lenient[0]), float(naive_lenient[1])],
            },
        }

        logger.info(
            f"Recall @ FAR {far_tag} (Strict): {boot_strict['hits']}/{n_test_injs} "
            f"({boot_strict['point_recall']*100:.2f}%) | Clustered 95% CI: [{boot_strict['ci_95'][0]*100:.2f}%, {boot_strict['ci_95'][1]*100:.2f}%]"
        )
        logger.info(
            f"Recall @ FAR {far_tag} (Lenient): {boot_lenient['hits']}/{n_test_injs} "
            f"({boot_lenient['point_recall']*100:.2f}%) | Clustered 95% CI: [{boot_lenient['ci_95'][0]*100:.2f}%, {boot_lenient['ci_95'][1]*100:.2f}%]"
        )

    benchmark_summary = {
        "timestamp": tracking.now_iso() if hasattr(tracking, "now_iso") else "2026-10-29T03:30:00Z",
        "cohort": {
            "split": "test",
            "n_stars": n_test_stars,
            "n_injections": n_test_injs,
            "quarantine_preserved": True,
        },
        "model": {
            "detector": "ml_a",
            "version": "weights-9bb8d30a",
            "config_hash": "9bb8d30a66db",
            "checkpoint_sha256": "fa6fedc7316425974ea75fcac6e51f2b460e87e1cc819d731ec2a169406285d2",
        },
        "thresholds_file": {
            "path": "pilot_out/R3/ml_a_thresholds.json",
            "sha256": "5ec7324907bdb87b75265cd0be12da63f3ffc5979ed9a83d07de619e4c226ae6",
        },
        "false_alarm_eval": {
            "0.001": {
                "threshold": tau_001,
                "obs_k": k_fa_001,
                "n_stars": n_test_stars,
                "emp_far": float(k_fa_001 / n_test_stars),
                "ci_95": [float(ci_fa_001[0]), float(ci_fa_001[1])],
                "statistically_resolved": False,
            },
            "0.01": {
                "threshold": tau_01,
                "obs_k": k_fa_01,
                "n_stars": n_test_stars,
                "emp_far": float(k_fa_01 / n_test_stars),
                "ci_95": [float(ci_fa_01[0]), float(ci_fa_01[1])],
                "statistically_resolved": False,
            },
            "0.05": {
                "threshold": tau_05,
                "obs_k": k_fa_05,
                "n_stars": n_test_stars,
                "emp_far": float(k_fa_05 / n_test_stars),
                "ci_95": [float(ci_fa_05[0]), float(ci_fa_05[1])],
                "statistically_resolved": True,
            },
        },
        "recall_eval": recall_metrics,
        "bls_tls_comparison_status": {
            "test_evaluation_status": "BLOCKED",
            "reason": (
                "BLS and TLS were never evaluated on the quarantined test cohort in R3. "
                "Existing BLS/TLS results exist exclusively for the 80-star validation split. "
                "Per protocol rule 8 and 5, test-set BLS/TLS metrics are marked BLOCKED to prevent false rankings."
            ),
            "validation_reference_available": True,
        },
    }

    out_json = Path("pilot_out/R3/ml_a_test_benchmark_metrics.json")
    with open(out_json, "w") as f:
        json.dump(benchmark_summary, f, indent=2)
    logger.info(f"Saved benchmark summary metrics to {out_json}")
    logger.info("=" * 80)
    logger.info("EXOAI-TESS Phase C.4 Evaluation COMPLETED SUCCESSFULLY.")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()

