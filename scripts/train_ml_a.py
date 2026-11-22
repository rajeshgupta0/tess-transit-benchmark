"""Training Driver Skeleton for ML-A (Dual-Branch 1D Transit CNN).

This script implements the pre-registered Phase C training specification:
1. Positive training examples from injected train light curves.
2. Presumed-negative candidate distractors from top BLS candidate peaks mined on un-injected train light curves (unlabeled distractors, not confirmed astrophysical non-transiting systems).
3. Target-disjoint standardization and preprocessing.
4. Binary Cross-Entropy with normalized class balancing (Specification Section 5.2).
5. Validation-only model selection and early stopping.
6. Checkpoint persistence with provenance metadata.

SAFETY GUARD:
Execution is quarantined. This script will NOT train or save weights
unless --authorize-training is explicitly passed following researcher authorization.
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

from tb import evaluation, injection, preprocess, tracking
from tb.detectors.ml_a import MLA, TransitCNN, extract_bls_candidates, phase_fold_and_bin

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_ml_a")


def set_seed(seed: int, deterministic: bool = True) -> None:
    """Set seeds and determinism controls across all numerical and ML libraries."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if deterministic:
        torch.use_deterministic_algorithms(True, warn_only=True)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    logger.info(f"Initialized determinism controls with seed={seed} (deterministic={deterministic})")


def load_light_curve(lc_dir: Path, tic: int) -> tuple[np.ndarray, np.ndarray]:
    """Load authentic light curve from .npz file."""
    path = lc_dir / f"TIC{tic}.npz"
    if not path.exists():
        raise FileNotFoundError(f"Light curve missing for TIC {tic}: {path}")
    data = np.load(path)
    time = np.asarray(data["time"], dtype=float)
    flux = np.asarray(data["flux"], dtype=float)
    return time, flux


def build_training_dataset(
    split_path: Path,
    injection_grid_path: Path,
    lc_dir: Path,
    window_days: float = 0.5,
    n_candidates_per_star: int = 5,
    global_bins: int = 201,
    local_bins: int = 61,
    cached_candidates_path: Path | None = None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, dict]:
    """Build train dataset with positive and mined negative candidate views."""
    split_df = pd.read_csv(split_path)
    train_tics = set(split_df[split_df["split"] == "train"]["tic_id"].astype(int))
    val_tics = set(split_df[split_df["split"] == "val"]["tic_id"].astype(int))
    test_tics = set(split_df[split_df["split"] == "test"]["tic_id"].astype(int))

    # Strict isolation assertions
    assert train_tics.isdisjoint(test_tics), "CRITICAL: Train and test overlap!"
    assert train_tics.isdisjoint(val_tics), "CRITICAL: Train and val overlap!"

    grid_df = pd.read_csv(injection_grid_path)
    train_grid = grid_df[grid_df["split"] == "train"]

    x_g_list: list[np.ndarray] = []
    x_l_list: list[np.ndarray] = []
    y_list: list[float] = []

    logger.info("Extracting positive training examples from injected train light curves...")
    pos_count = 0
    detrend_cfg = {"detrend": {"method": "biweight", "window_days": window_days}}
    for _, row in train_grid.iterrows():
        tic = int(row["tic"])
        assert tic in train_tics, f"Injection star {tic} not in train split!"
        time_raw, flux_raw = load_light_curve(lc_dir, tic)

        # Inject synthetic signal using authentic BATMAN injection API
        inj_params = {
            "P": float(row["true_period"]),
            "t0": float(row["t0"]),
            "b": float(row["b"]),
            "k": float(row["k"]),
            "a_rs": float(row["a_rs"]),
        }
        limb_dark = [float(row["u1"]), float(row["u2"])]
        inj_flux, _ = injection.inject(time_raw, flux_raw, inj_params, limb_dark)

        # Detrend with frozen baseline
        t_det, flux_detrend, _ = preprocess.detrend(time_raw, inj_flux, detrend_cfg)

        # Fold on true injection parameters
        g, l = phase_fold_and_bin(
            t_det,
            flux_detrend,
            period=inj_params["P"],
            t0=inj_params["t0"],
            duration=float(row["duration"]),
            global_bins=global_bins,
            local_bins=local_bins,
        )
        x_g_list.append(g)
        x_l_list.append(l)
        y_list.append(1.0)
        pos_count += 1

    logger.info(f"Generated {pos_count} positive training views.")

    # Negative candidate extraction: use cached candidate table if provided
    neg_count = 0
    if cached_candidates_path is not None and Path(cached_candidates_path).exists():
        logger.info(f"Loading cached negative candidate peaks from {cached_candidates_path}...")
        neg_df = pd.read_csv(cached_candidates_path)
        assert (neg_df["split"] == "train").all(), "Found non-train candidate in cache!"
        assert set(neg_df["tic"]).issubset(train_tics), "Found non-train star in candidate cache!"
        assert len(set(neg_df["tic"]) & test_tics) == 0, "CRITICAL: Test star in candidate cache!"

        for tic, group in neg_df.groupby("tic"):
            tic = int(tic)
            time_raw, flux_raw = load_light_curve(lc_dir, tic)
            t_det, flux_detrend, _ = preprocess.detrend(time_raw, flux_raw, detrend_cfg)
            for _, cand in group.iterrows():
                g, l = phase_fold_and_bin(
                    t_det,
                    flux_detrend,
                    period=float(cand["period"]),
                    t0=float(cand["t0"]),
                    duration=float(cand["duration"]),
                    global_bins=global_bins,
                    local_bins=local_bins,
                )
                x_g_list.append(g)
                x_l_list.append(l)
                y_list.append(0.0)
                neg_count += 1
        logger.info(f"Loaded {neg_count} cached negative candidate views across {neg_df['tic'].nunique()} train stars.")
    else:
        logger.info("Mining negative candidate examples on-the-fly from un-injected train light curves...")
        for tic in sorted(train_tics):
            time_raw, flux_raw = load_light_curve(lc_dir, tic)
            t_det, flux_detrend, _ = preprocess.detrend(time_raw, flux_raw, detrend_cfg)

            # Extract top BLS false-alarm candidate peaks
            candidates = extract_bls_candidates(
                t_det,
                flux_detrend,
                n_candidates=n_candidates_per_star,
                period_min=0.5,
                period_max=13.0,
                durations=[0.04, 0.08, 0.12, 0.2],
            )

            for cand in candidates:
                g, l = phase_fold_and_bin(
                    t_det,
                    flux_detrend,
                    period=cand["period"],
                    t0=cand["t0"],
                    duration=cand["duration"],
                    global_bins=global_bins,
                    local_bins=local_bins,
                )
                x_g_list.append(g)
                x_l_list.append(l)
                y_list.append(0.0)
                neg_count += 1
        logger.info(f"Mined {neg_count} negative candidate views across {len(train_tics)} train stars.")

    xg = torch.tensor(np.array(x_g_list), dtype=torch.float32)
    xl = torch.tensor(np.array(x_l_list), dtype=torch.float32)
    y = torch.tensor(np.array(y_list), dtype=torch.float32)

    meta = {
        "n_train_pos": pos_count,
        "n_train_neg": neg_count,
        "total_train_samples": len(y_list),
        "n_train_stars": len(train_tics),
    }
    return xg, xl, y, meta


def build_validation_dataset(
    split_path: Path,
    val_grid_path: Path,
    lc_dir: Path,
    window_days: float = 0.5,
    n_candidates_per_star: int = 5,
    global_bins: int = 201,
    local_bins: int = 61,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, dict]:
    """Build validation monitoring dataset from validation stars only."""
    split_df = pd.read_csv(split_path)
    val_tics = set(split_df[split_df["split"] == "val"]["tic_id"].astype(int))
    test_tics = set(split_df[split_df["split"] == "test"]["tic_id"].astype(int))
    assert val_tics.isdisjoint(test_tics), "CRITICAL: Validation and test overlap!"

    val_grid = pd.read_csv(val_grid_path)

    x_g_list: list[np.ndarray] = []
    x_l_list: list[np.ndarray] = []
    y_list: list[float] = []

    pos_count = 0
    detrend_cfg = {"detrend": {"method": "biweight", "window_days": window_days}}
    for _, row in val_grid.iterrows():
        tic = int(row["tic"])
        assert tic in val_tics, f"Validation star {tic} not in val split!"
        time_raw, flux_raw = load_light_curve(lc_dir, tic)

        inj_params = {
            "P": float(row["true_period"]),
            "t0": float(row["t0"]),
            "b": float(row["b"]),
            "k": float(row["k"]),
            "a_rs": float(row["a_rs"]),
        }
        limb_dark = [float(row["u1"]), float(row["u2"])]
        inj_flux, _ = injection.inject(time_raw, flux_raw, inj_params, limb_dark)
        t_det, flux_detrend, _ = preprocess.detrend(time_raw, inj_flux, detrend_cfg)

        g, l = phase_fold_and_bin(
            t_det,
            flux_detrend,
            period=inj_params["P"],
            t0=inj_params["t0"],
            duration=float(row["duration"]),
            global_bins=global_bins,
            local_bins=local_bins,
        )
        x_g_list.append(g)
        x_l_list.append(l)
        y_list.append(1.0)
        pos_count += 1

    neg_count = 0
    for tic in sorted(val_tics):
        time_raw, flux_raw = load_light_curve(lc_dir, tic)
        t_det, flux_detrend, _ = preprocess.detrend(time_raw, flux_raw, detrend_cfg)

        candidates = extract_bls_candidates(
            t_det,
            flux_detrend,
            n_candidates=n_candidates_per_star,
            period_min=0.5,
            period_max=13.0,
            durations=[0.04, 0.08, 0.12, 0.2],
        )

        for cand in candidates:
            g, l = phase_fold_and_bin(
                t_det,
                flux_detrend,
                period=cand["period"],
                t0=cand["t0"],
                duration=cand["duration"],
                global_bins=global_bins,
                local_bins=local_bins,
            )
            x_g_list.append(g)
            x_l_list.append(l)
            y_list.append(0.0)
            neg_count += 1

    xg = torch.tensor(np.array(x_g_list), dtype=torch.float32)
    xl = torch.tensor(np.array(x_l_list), dtype=torch.float32)
    y = torch.tensor(np.array(y_list), dtype=torch.float32)

    meta = {
        "n_val_pos": pos_count,
        "n_val_neg": neg_count,
        "total_val_samples": len(y_list),
        "n_val_stars": len(val_tics),
        "val_star_tics": list(sorted(val_tics)),
    }
    return xg, xl, y, meta


def train_ml_a(
    cfg: dict,
    split_path: Path,
    injection_grid_path: Path,
    val_grid_path: Path,
    lc_dir: Path,
    cached_candidates_path: Path | None = None,
    dry_run: bool = False,
    authorize_training: bool = False,
    resume_from: Path | None = None,
    version_tag: str | None = None,
    output_dir: Path = Path("pilot_out/R3"),
    max_epochs_override: int | None = None,
) -> dict:
    """Execute training pipeline with strict validation monitoring and safety guard."""
    if not authorize_training:
        logger.warning("===================================================================")
        logger.warning("SAFETY GUARD: --authorize-training not set. Training is quarantined.")
        logger.warning("Dry-run inspection mode active. Zero models trained or saved.")
        logger.warning("===================================================================")
        return {"status": "QUARANTINED", "message": "Awaiting explicit researcher authorization"}

    seed = int(cfg.get("seed", 42))
    set_seed(seed, deterministic=True)

    detrend_window = float(cfg.get("detrend", {}).get("window_days", 0.5)) if isinstance(cfg.get("detrend"), dict) else 0.5
    train_cfg = cfg.get("train", {}) if isinstance(cfg.get("train"), dict) else {}
    lr = float(train_cfg.get("learning_rate", 1e-3))
    batch_size = int(train_cfg.get("batch_size", 32))
    max_epochs = int(train_cfg.get("max_epochs", 50))
    if max_epochs_override is not None:
        max_epochs = int(max_epochs_override)
    patience = int(train_cfg.get("early_stopping_patience", 10))

    if dry_run:
        logger.info("Executing pipeline in DRY-RUN mode: running 1 epoch smoke test without permanent persistence.")
        max_epochs = 1

    # 1. Build datasets
    xg_tr, xl_tr, y_tr, tr_meta = build_training_dataset(
        split_path,
        injection_grid_path,
        lc_dir,
        window_days=detrend_window,
        cached_candidates_path=cached_candidates_path,
    )
    xg_va, xl_va, y_va, va_meta = build_validation_dataset(
        split_path, val_grid_path, lc_dir
    )

    # Compute class weights for loss balancing matching frozen specification Section 5.2:
    # w1 = N / (2 * N_pos), w0 = N / (2 * N_neg)
    # The loss is scaled by w0 so that w0 * BCEWithLogitsLoss(pos_weight=N_neg/N_pos)
    # mathematically reproduces the specified normalized class-weighted objective:
    # L_spec = -1/N sum [ w1 * y * log(sigma(z)) + w0 * (1-y) * log(1-sigma(z)) ]
    n_pos = float(tr_meta["n_train_pos"])
    n_neg = float(tr_meta["n_train_neg"])
    n_total = n_pos + n_neg
    w1 = n_total / (2.0 * n_pos)
    w0 = n_total / (2.0 * n_neg)
    pos_weight = torch.tensor([n_neg / n_pos], dtype=torch.float32)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    model = TransitCNN(global_bins=201, local_bins=61)
    optimizer = optim.Adam(model.parameters(), lr=lr)

    start_epoch = 1
    best_val_loss = float("inf")
    best_state = None
    best_epoch = 0
    patience_counter = 0
    history: list[dict] = []

    # Checkpoint recovery / resume if requested
    if resume_from is not None and Path(resume_from).exists():
        logger.info(f"Resuming training from checkpoint: {resume_from}")
        ckpt_data = torch.load(resume_from, map_location="cpu", weights_only=True)
        if isinstance(ckpt_data, dict) and "model_state_dict" in ckpt_data:
            model.load_state_dict(ckpt_data["model_state_dict"])
            if "optimizer_state_dict" in ckpt_data:
                optimizer.load_state_dict(ckpt_data["optimizer_state_dict"])
            start_epoch = int(ckpt_data.get("epoch", 0)) + 1
            best_val_loss = float(ckpt_data.get("best_val_loss", float("inf")))
            best_epoch = int(ckpt_data.get("epoch", 0))
            history = list(ckpt_data.get("history", []))
            best_state = {
                "model_state_dict": {k: v.cpu().clone() for k, v in model.state_dict().items()},
                "optimizer_state_dict": optimizer.state_dict(),
                "best_val_loss": best_val_loss,
                "best_epoch": best_epoch,
            }
            logger.info(f"Resumed from epoch {start_epoch - 1} with best_val_loss={best_val_loss:.6f}")
        else:
            model.load_state_dict(ckpt_data)
            logger.info("Loaded legacy raw model weights.")

    train_ds = TensorDataset(xg_tr, xl_tr, y_tr)
    val_ds = TensorDataset(xg_va, xl_va, y_va)

    g_cpu = torch.Generator()
    g_cpu.manual_seed(seed)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, generator=g_cpu)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False)

    logger.info("Starting ML-A training loop...")
    for epoch in range(start_epoch, max_epochs + 1):
        model.train()
        total_loss = 0.0
        for bg, bl, by in train_loader:
            optimizer.zero_grad()
            # Clean logits call without fragile model.head[:-1] slicing
            logits = model(bg, bl, return_logits=True)
            loss = w0 * criterion(logits, by)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item()) * len(by)

        train_loss = total_loss / len(train_ds)

        # Validation evaluation: strictly consistent weighted BCEWithLogitsLoss
        model.eval()
        val_loss_tot = 0.0
        val_unw_tot = 0.0
        with torch.no_grad():
            for bg, bl, by in val_loader:
                vlogits = model(bg, bl, return_logits=True)
                vloss = w0 * criterion(vlogits, by)
                val_loss_tot += float(vloss.item()) * len(by)

                preds = torch.sigmoid(vlogits)
                vloss_unw = nn.BCELoss()(preds, by)
                val_unw_tot += float(vloss_unw.item()) * len(by)

        val_loss = val_loss_tot / len(val_ds)
        val_loss_unw = val_unw_tot / len(val_ds)

        epoch_metrics = {
            "epoch": epoch,
            "train_loss": float(train_loss),
            "val_loss": float(val_loss),
            "val_loss_unweighted": float(val_loss_unw),
            "lr": float(optimizer.param_groups[0]["lr"]),
        }
        history.append(epoch_metrics)
        logger.info(
            f"Epoch {epoch:02d}/{max_epochs:02d} | Train Loss: {train_loss:.6f} | "
            f"Val Loss (weighted): {val_loss:.6f} | Val Loss (unweighted): {val_loss_unw:.6f}"
        )

        # Validation-only best-checkpoint selection
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_epoch = epoch
            best_state = {
                "model_state_dict": {k: v.cpu().clone() for k, v in model.state_dict().items()},
                "optimizer_state_dict": optimizer.state_dict(),
                "best_val_loss": best_val_loss,
                "best_epoch": best_epoch,
            }
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= patience:
                logger.info(f"Early stopping triggered at epoch {epoch}. Best epoch: {best_epoch} (loss={best_val_loss:.6f})")
                break

    # Restore best weights
    if best_state is not None:
        model.load_state_dict(best_state["model_state_dict"])
    model.eval()

    # Star-level validation FAR threshold calibration
    # S_star = max(candidate_scores_for_that_star) across N=80 validation null stars
    val_neg_start = int(va_meta["n_val_pos"])
    val_xg_neg = xg_va[val_neg_start:]
    val_xl_neg = xl_va[val_neg_start:]
    with torch.no_grad():
        cand_scores = model(val_xg_neg, val_xl_neg).cpu().numpy()

    n_cands_per_star = 5
    val_stars = va_meta.get("val_star_tics")
    if not val_stars:
        split_df = pd.read_csv(split_path)
        val_stars = sorted(set(split_df[split_df["split"] == "val"]["tic_id"].astype(int)))
    n_val_stars = len(val_stars)
    assert n_val_stars > 0, "No validation stars found for threshold calibration"
    star_scores = []
    star_details = []
    for i in range(n_val_stars):
        chunk = cand_scores[i * n_cands_per_star : (i + 1) * n_cands_per_star]
        max_s = float(np.max(chunk))
        star_scores.append(max_s)
        star_details.append({
            "tic": int(val_stars[i]),
            "star_max_score": max_s,
            "candidate_scores": [float(s) for s in chunk],
        })

    far_targets = cfg.get("far_targets", [0.001, 0.01, 0.05])
    calibrated_thresholds = evaluation.calibrate_star_thresholds(star_scores, far_targets=far_targets)

    if dry_run:
        logger.info("DRY-RUN completed successfully. Skipping permanent artifact and threshold persistence.")
        return {
            "status": "DRY_RUN_COMPLETED",
            "best_epoch": best_epoch,
            "best_val_loss": best_val_loss,
            "calibrated_thresholds": calibrated_thresholds,
            "history": history,
            "train_meta": tr_meta,
            "val_meta": va_meta,
        }

    # Persist calibrated thresholds and validation score diagnostics
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    thr_path = out_dir / "ml_a_thresholds.json"
    with open(thr_path, "w") as f:
        json.dump(calibrated_thresholds, f, indent=2)
    logger.info(f"Saved star-level validation calibrated thresholds to {thr_path}")

    val_scores_path = out_dir / "validation_scores.json"
    with open(val_scores_path, "w") as f:
        json.dump({
            "n_val_stars": n_val_stars,
            "far_targets": far_targets,
            "calibrated_thresholds": calibrated_thresholds,
            "star_details": star_details,
        }, f, indent=2)
    logger.info(f"Saved validation score diagnostics to {val_scores_path}")

    # Package comprehensive hardened checkpoint bundle
    checkpoint_bundle = {
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": best_state["optimizer_state_dict"] if best_state else optimizer.state_dict(),
        "epoch": best_epoch,
        "max_epochs": max_epochs,
        "best_val_loss": float(best_val_loss),
        "history": history,
        "config": cfg,
        "seed": seed,
        "detrend_window_days": detrend_window,
        "calibrated_thresholds": calibrated_thresholds,
        "train_meta": tr_meta,
        "val_meta": va_meta,
        "format_version": "m2_hardened",
    }

    buffer = io.BytesIO()
    torch.save(checkpoint_bundle, buffer)
    cfg_hash = tracking.config_hash(cfg)
    base_version = f"weights-{cfg_hash[:8]}"
    if version_tag:
        version = version_tag
    else:
        version = base_version
        if (Path("artifacts/ml_a") / version).exists():
            version = f"{base_version}-m2"
            if (Path("artifacts/ml_a") / version).exists():
                version = f"{base_version}-m2-{int(time.time())}"

    saved_meta = tracking.save_artifact(
        buffer.getvalue(),
        name="ml_a",
        version=version,
        cfg_hash=cfg_hash,
        split_version="r3_phase_b",
    )
    artifact_dir = Path("artifacts/ml_a") / version

    # Save human-readable training history alongside artifact
    (artifact_dir / "training_history.json").write_text(json.dumps(history, indent=2))
    logger.info(f"Saved hardened ML-A checkpoint and history to {artifact_dir}")

    return {
        "status": "COMPLETED",
        "version": version,
        "artifact_dir": str(artifact_dir),
        "best_epoch": best_epoch,
        "best_val_loss": best_val_loss,
        "calibrated_thresholds": calibrated_thresholds,
        "history": history,
        "train_meta": tr_meta,
        "val_meta": va_meta,
        "artifact_meta": saved_meta,
    }


def main():
    parser = argparse.ArgumentParser(description="ML-A Training Pipeline Driver (Quarantined)")
    parser.add_argument(
        "--authorize-training",
        action="store_true",
        help="Explicitly authorize execution of model training (Quarantined by default)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Execute 1-epoch pipeline smoke test without permanent persistence",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/r3/ml_a_train.yaml"),
        help="Path to ML-A detector configuration (default: configs/r3/ml_a_train.yaml)",
    )
    parser.add_argument(
        "--split",
        type=Path,
        default=Path("targets_r3_split.csv"),
        help="Path to pre-registered target split CSV",
    )
    parser.add_argument(
        "--injection-grid",
        type=Path,
        default=Path("pilot_out/R3/r3_injection_grid.csv"),
        help="Path to cohort injection grid",
    )
    parser.add_argument(
        "--val-grid",
        type=Path,
        default=Path("pilot_out/R3/validation_injection_grid.csv"),
        help="Path to validation injection grid",
    )
    parser.add_argument(
        "--lc-dir",
        type=Path,
        default=Path("pilot_out/lc"),
        help="Path to authentic light curves directory",
    )
    parser.add_argument(
        "--cached-candidates",
        type=Path,
        default=Path("pilot_out/R3/train_negative_candidates_v2.csv")
        if Path("pilot_out/R3/train_negative_candidates_v2.csv").exists()
        else Path("pilot_out/R3/train_negative_candidates.csv"),
        help="Path to precomputed negative candidate cache CSV",
    )
    parser.add_argument(
        "--resume",
        type=Path,
        default=None,
        help="Path to existing checkpoint to resume training from",
    )
    parser.add_argument(
        "--version-tag",
        type=str,
        default=None,
        help="Custom version string for saved artifact directory",
    )
    parser.add_argument(
        "--max-epochs",
        type=int,
        default=None,
        help="Override max training epochs",
    )
    args = parser.parse_args()

    import yaml
    with open(args.config, "r") as f:
        cfg = yaml.safe_load(f)

    cached_cand_path = args.cached_candidates
    cfg_cache = cfg.get("candidates", {}).get("cache_path")
    if cfg_cache and Path(cfg_cache).exists():
        cached_cand_path = Path(cfg_cache)

    logger.info("Initializing ML-A training driver...")
    logger.info(f"Target split: {args.split}")
    logger.info(f"Cohort injection ledger: {args.injection_grid}")
    logger.info(f"Validation injection grid: {args.val_grid}")
    if cached_cand_path and cached_cand_path.exists():
        logger.info(f"Cached candidate table: {cached_cand_path}")

    if not args.authorize_training:
        print("\n===================================================================")
        print("EXOAI-TESS R3 Phase C Gate Guard:")
        print("ML-A training specification validated.")
        print("Pipeline driver initialized in quarantined state.")
        print("ZERO models trained. ZERO weights created or modified.")
        print("Status: STOPPED. Awaiting explicit researcher authorization.")
        print("===================================================================\n")
        sys.exit(0)

    result = train_ml_a(
        cfg=cfg,
        split_path=args.split,
        injection_grid_path=args.injection_grid,
        val_grid_path=args.val_grid,
        lc_dir=args.lc_dir,
        cached_candidates_path=cached_cand_path,
        dry_run=args.dry_run,
        authorize_training=args.authorize_training,
        resume_from=args.resume,
        version_tag=args.version_tag,
        max_epochs_override=args.max_epochs,
    )
    logger.info(f"Result: {result}")


if __name__ == "__main__":
    main()
