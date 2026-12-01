"""Candidate-Aligned ML-A Training Driver (Priority 3).

Trains the dual-branch 1D TransitCNN on M3 candidate-aligned data:
1. Resolves training-inference distribution shift by training on empirical BLS folds.
2. Directly optimizes candidate ranking via combined classification & pairwise ranking loss.
3. Learns to reject realistic hard negatives (competing BLS peaks, period aliases).
4. Strictly isolated: only training and validation splits are accessed; test split is QUARANTINED.
"""
from __future__ import annotations

import argparse
import json
import logging
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset

from tb.detectors.ml_a import TransitCNN

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_ml_a_m3")


def set_seed(seed: int, deterministic: bool = True) -> None:
    """Set random seed across all libraries for deterministic execution."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if deterministic:
        torch.use_deterministic_algorithms(True, warn_only=True)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


class CandidateDataset(Dataset):
    """Dataset of candidate views and group indices for ranking."""

    def __init__(self, xg: np.ndarray, xl: np.ndarray, labels: np.ndarray, group_ids: np.ndarray):
        self.xg = torch.tensor(xg, dtype=torch.float32)
        self.xl = torch.tensor(xl, dtype=torch.float32)
        self.y = torch.tensor(labels, dtype=torch.float32)
        self.group_ids = torch.tensor(group_ids, dtype=torch.long)

    def __len__(self) -> int:
        return len(self.y)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        return self.xg[idx], self.xl[idx], self.y[idx], self.group_ids[idx]


def compute_pairwise_ranking_loss(logits: torch.Tensor, labels: torch.Tensor, group_ids: torch.Tensor, margin: float = 1.0) -> torch.Tensor:
    """Compute pairwise margin ranking loss within injection groups in the batch."""
    loss = torch.tensor(0.0, device=logits.device)
    n_pairs = 0

    unique_groups = torch.unique(group_ids)
    for gid in unique_groups:
        if gid < 0:
            continue  # Skip un-grouped null distractors
        mask = group_ids == gid
        g_logits = logits[mask]
        g_labels = labels[mask]

        pos_mask = g_labels == 1.0
        neg_mask = g_labels == 0.0

        if pos_mask.any() and neg_mask.any():
            pos_logits = g_logits[pos_mask]
            neg_logits = g_logits[neg_mask]

            # All pairs: pos should be greater than neg by margin
            # pos_logits: (N_pos, 1), neg_logits: (1, N_neg)
            diff = pos_logits.unsqueeze(1) - neg_logits.unsqueeze(0)
            pair_loss = torch.clamp(margin - diff, min=0.0)
            loss = loss + pair_loss.sum()
            n_pairs += pair_loss.numel()

    if n_pairs > 0:
        return loss / n_pairs
    return loss


def evaluate_ranking(model: nn.Module, val_df: pd.DataFrame, xg_val: torch.Tensor, xl_val: torch.Tensor) -> dict:
    """Evaluate candidate ranking recall on the validation split."""
    model.eval()
    with torch.no_grad():
        logits = model(xg_val, xl_val, return_logits=True)
        scores = torch.sigmoid(logits).cpu().numpy()

    df = val_df.copy()
    df["score"] = scores

    # Injection-level ranking evaluation (238 injection trials)
    df_inj = df[df["trial_idx"] >= 0]
    total_injections = df_inj.groupby(["tic", "trial_idx"]).ngroups

    strict_hits = 0
    alias_hits = 0
    competing_hits = 0

    for (tic, trial), group in df_inj.groupby(["tic", "trial_idx"]):
        top_cand = group.sort_values("score", ascending=False).iloc[0]
        cat = top_cand["category"]
        if cat == "positive_strict":
            strict_hits += 1
        elif cat.startswith("hard_negative_alias"):
            alias_hits += 1
        else:
            competing_hits += 1

    # Candidate-level AUC / accuracy
    labels = df["label"].values
    preds = (scores >= 0.5).astype(int)
    acc = (preds == labels).mean()

    return {
        "val_injections_total": total_injections,
        "val_strict_ranked_top1": strict_hits,
        "val_strict_top1_rate": strict_hits / total_injections if total_injections > 0 else 0.0,
        "val_alias_ranked_top1": alias_hits,
        "val_alias_top1_rate": alias_hits / total_injections if total_injections > 0 else 0.0,
        "val_competing_ranked_top1": competing_hits,
        "val_candidate_accuracy": float(acc),
    }


def train_model(
    data_dir: Path,
    output_dir: Path,
    loss_mode: str = "combined",
    ranking_weight: float = 0.5,
    margin: float = 1.0,
    epochs: int = 25,
    lr: float = 0.001,
    batch_size: int = 64,
    seed: int = 42,
    patience: int = 8,
) -> dict:
    """Execute complete candidate-aligned ML-A training."""
    start_time = time.time()
    set_seed(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load M3 candidate-aligned datasets
    logger.info(f"Loading M3 candidate-aligned datasets from {data_dir}...")
    train_views = np.load(data_dir / "m3_views_train.npz")
    val_views = np.load(data_dir / "m3_views_val.npz")
    train_df = pd.read_csv(data_dir / "m3_candidates_train.csv")
    val_df = pd.read_csv(data_dir / "m3_candidates_val.csv")

    xg_train = train_views["xg"]
    xl_train = train_views["xl"]
    y_train = train_df["label"].values.astype(np.float32)

    xg_val = torch.tensor(val_views["xg"], dtype=torch.float32)
    xl_val = torch.tensor(val_views["xl"], dtype=torch.float32)
    y_val = torch.tensor(val_df["label"].values.astype(np.float32), dtype=torch.float32)

    # Group IDs for ranking (each (tic, trial_idx) is a unique group; null distractors = -1)
    train_groups = []
    group_map: dict[tuple[int, int], int] = {}
    current_gid = 0
    for _, row in train_df.iterrows():
        t = int(row["tic"])
        trial = int(row["trial_idx"])
        if trial < 0:
            train_groups.append(-1)
        else:
            key = (t, trial)
            if key not in group_map:
                group_map[key] = current_gid
                current_gid += 1
            train_groups.append(group_map[key])

    train_groups = np.array(train_groups, dtype=np.int64)

    logger.info(f"Train views: {len(xg_train)} ({int((y_train == 1).sum())} pos, {int((y_train == 0).sum())} neg, {current_gid} injection groups)")
    logger.info(f"Val views: {len(xg_val)} ({int((y_val == 1).sum())} pos, {int((y_val == 0).sum())} neg)")

    # 2. Setup DataLoader
    dataset = CandidateDataset(xg_train, xl_train, y_train, train_groups)
    dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    # 3. Model, Optimizer, Criterion
    model = TransitCNN(global_bins=201, local_bins=61)
    optimizer = optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    # Class weight for BCE (positives are ~10% of dataset)
    n_pos = (y_train == 1).sum()
    n_neg = (y_train == 0).sum()
    pos_weight = torch.tensor([n_neg / max(n_pos, 1.0)], dtype=torch.float32)
    bce_criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    logger.info(f"Initialized TransitCNN ({sum(p.numel() for p in model.parameters())} params). Pos weight: {pos_weight.item():.2f}")
    logger.info(f"Loss mode: {loss_mode} (ranking_weight={ranking_weight}, margin={margin})")

    # Baseline evaluation before training
    baseline_eval = evaluate_ranking(model, val_df, xg_val, xl_val)
    logger.info(f"Epoch 0 (Untrained) Val Strict Top-1: {baseline_eval['val_strict_ranked_top1']}/238 ({baseline_eval['val_strict_top1_rate']*100:.2f}%)")

    best_val_score = 0.0
    best_epoch = 0
    best_checkpoint = None
    best_metrics = {}
    history: list[dict] = []
    epochs_no_improve = 0

    # 4. Training loop
    for epoch in range(1, epochs + 1):
        model.train()
        train_loss_sum = 0.0
        bce_loss_sum = 0.0
        rank_loss_sum = 0.0
        n_batches = 0

        for batch_xg, batch_xl, batch_y, batch_gid in dataloader:
            optimizer.zero_grad()
            logits = model(batch_xg, batch_xl, return_logits=True)

            l_bce = bce_criterion(logits, batch_y)
            if loss_mode == "combined":
                l_rank = compute_pairwise_ranking_loss(logits, batch_y, batch_gid, margin=margin)
                loss = l_bce + ranking_weight * l_rank
                rank_loss_sum += float(l_rank.item())
            else:
                loss = l_bce

            loss.backward()
            optimizer.step()

            train_loss_sum += float(loss.item())
            bce_loss_sum += float(l_bce.item())
            n_batches += 1

        scheduler.step()
        train_loss_avg = train_loss_sum / max(n_batches, 1)

        # Validation evaluation
        val_eval = evaluate_ranking(model, val_df, xg_val, xl_val)
        val_strict_rate = val_eval["val_strict_top1_rate"]

        epoch_record = {
            "epoch": epoch,
            "train_loss": float(train_loss_avg),
            "lr": float(scheduler.get_last_lr()[0]),
            **val_eval,
        }
        history.append(epoch_record)

        logger.info(
            f"Epoch {epoch:2d}/{epochs}: Train Loss={train_loss_avg:.4f} | "
            f"Val Strict Top-1={val_eval['val_strict_ranked_top1']}/238 ({val_strict_rate*100:.2f}%) | "
            f"Alias Top-1={val_eval['val_alias_ranked_top1']}/238 ({val_eval['val_alias_top1_rate']*100:.2f}%) | "
            f"Cand Acc={val_eval['val_candidate_accuracy']*100:.2f}%"
        )

        # Track best model by validation strict ranking rate
        if val_strict_rate > best_val_score:
            best_val_score = val_strict_rate
            best_epoch = epoch
            best_metrics = val_eval
            best_checkpoint = {
                "model_state_dict": {k: v.cpu().clone() for k, v in model.state_dict().items()},
                "optimizer_state_dict": optimizer.state_dict(),
                "scheduler_state_dict": scheduler.state_dict(),
                "epoch": epoch,
                "best_val_strict_top1_rate": val_strict_rate,
                "config": {
                    "loss_mode": loss_mode,
                    "ranking_weight": ranking_weight,
                    "margin": margin,
                    "lr": lr,
                    "batch_size": batch_size,
                    "seed": seed,
                },
                "val_metrics": val_eval,
            }
            epochs_no_improve = 0
        else:
            epochs_no_improve += 1
            if epochs_no_improve >= patience:
                logger.info(f"Early stopping triggered at epoch {epoch} (no improvement for {patience} epochs).")
                break

    # 5. Save best checkpoint and metadata
    elapsed_sec = time.time() - start_time
    logger.info(f"\nTraining completed in {elapsed_sec:.1f}s. Best Epoch: {best_epoch} with Val Strict Top-1: {best_metrics.get('val_strict_ranked_top1')}/238 ({best_val_score*100:.2f}%)")

    # Save artifact.bin
    artifact_bin_path = output_dir / "artifact.bin"
    torch.save(best_checkpoint, artifact_bin_path)

    # Save meta.json
    meta_path = output_dir / "meta.json"
    with open(meta_path, "w") as f:
        json.dump({
            "version": "m3_candidate_aligned_v1",
            "model_type": "TransitCNN",
            "parameters": sum(p.numel() for p in model.parameters()),
            "best_epoch": best_epoch,
            "best_val_strict_top1_rate": best_val_score,
            "val_metrics": best_metrics,
            "training_time_seconds": float(elapsed_sec),
            "created_utc": datetime.now(timezone.utc).isoformat(),
        }, f, indent=2)

    # Save history
    history_path = output_dir / "training_history.json"
    with open(history_path, "w") as f:
        json.dump(history, f, indent=2)

    logger.info(f"Saved best checkpoint bundle to {output_dir}")
    return {
        "best_epoch": best_epoch,
        "best_val_strict_top1_rate": best_val_score,
        "val_metrics": best_metrics,
        "elapsed_seconds": elapsed_sec,
    }


def main():
    parser = argparse.ArgumentParser(description="Candidate-Aligned ML-A Training (Priority 3)")
    parser.add_argument("--data-dir", type=Path, default=Path("pilot_out/R3/m3_candidate_data"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/ml_a/m3_candidate_aligned_v1"))
    parser.add_argument("--loss-mode", choices=["bce", "combined"], default="combined")
    parser.add_argument("--ranking-weight", type=float, default=0.5)
    parser.add_argument("--margin", type=float, default=1.0)
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--patience", type=int, default=8)
    args = parser.parse_args()

    train_model(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        loss_mode=args.loss_mode,
        ranking_weight=args.ranking_weight,
        margin=args.margin,
        epochs=args.epochs,
        lr=args.lr,
        batch_size=args.batch_size,
        seed=args.seed,
        patience=args.patience,
    )


if __name__ == "__main__":
    main()

