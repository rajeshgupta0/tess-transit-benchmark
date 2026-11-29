#!/usr/bin/env python3
"""
scripts/train_ml_b_v2p.py
=========================
Stage 1 (R3 Train/Val + B2 Controls ONLY — ZERO R4 DATA READ):
  1. Verifies protocols/exploratory/ML_B_Preregistration_v2p.md is committed & unmodified.
  2. Extracts the 8 deterministic BLS candidate features on R3 train (4,765 rows) and R3 val (1,190 rows)
     with incremental resumable JSONL checkpointing and bit-exact parity check vs m3_candidates_{train,val}.csv.
  3. Extracts BLS top-5 candidates, folded views, and 8 raw features for B2_CAL (539) & B2_EVAL (500)
     with incremental resumable checkpointing.
  4. Fits z-score scaler strictly on R3 train (4,765 rows) and persists artifacts/ml_b/scaler_train_stats.json.
  5. Trains 5 seeds [42, 101, 202, 303, 404] each of ML-B1 and ML-B0.
  6. Selects winning ML-B1 seed and winning ML-B0 seed strictly on R3 validation (238 injections).
  7. Calibrates B2 matched-FAR thresholds (protocol_round & v2h_floor) on N=539 B2_CAL controls
     and logs untouched B2_EVAL (N=500) empirical FAR.
"""

from __future__ import annotations

import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["NUMBA_NUM_THREADS"] = "1"

import datetime
import json
import logging
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset

from tb.detectors.ml_b import (
    FEATURE_NAMES,
    PREREG_SEEDS,
    TransitCNNWithBLSFeatures,
    fit_feature_scaler,
    json_save,
    predict_mlb0_scores,
    predict_mlb1_scores,
    sha256_file,
    transform_features,
)
from tb.detectors.ml_b_worker import (
    init_bls_worker,
    worker_lc_views_features_task,
    worker_r3_task,
)

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("train_ml_b_v2p")

REPO_ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = REPO_ROOT / "protocols" / "exploratory" / "ML_B_Preregistration_v2p.md"
R3_DIR = REPO_ROOT / "pilot_out" / "R3"
M3_DIR = R3_DIR / "m3_candidate_data"
R3_LC_DIR = REPO_ROOT / "pilot_out" / "lc"
B2_CAL_MANIFEST = REPO_ROOT / "reports" / "b2_calibration_manifest.csv"
B2_EVAL_MANIFEST = REPO_ROOT / "reports" / "b2_evaluation_manifest.csv"
ARTIFACTS_DIR = REPO_ROOT / "artifacts" / "ml_b"
TABLES_V2_DIR = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2"

N_WORKERS = 14
TARGET_FARS = [0.01, 0.025, 0.05, 0.10]

CFG_B1 = {
    "loss_mode": "focal",
    "focal_gamma": 2.0,
    "focal_alpha": 0.25,
    "ranking_weight": 0.5,
    "margin": 1.0,
    "lr": 0.001,
    "dropout": 0.2,
    "weight_decay": 1e-4,
    "view_mode": "dual",
    "epochs": 25,
    "batch_size": 64,
    "patience": 10,
    "optimizer": "Adam",
}


def verify_prereg_committed() -> tuple[str, str]:
    r_track = subprocess.run(
        ["git", "ls-files", "--error-unmatch", str(PREREG_PATH.relative_to(REPO_ROOT))],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert r_track.returncode == 0, f"Pre-registration not tracked in Git: {r_track.stderr}"
    r_diff = subprocess.run(
        ["git", "diff", "HEAD", "--", str(PREREG_PATH.relative_to(REPO_ROOT))],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert r_diff.returncode == 0 and r_diff.stdout.strip() == "", "Pre-registration has uncommitted modifications!"
    r_log = subprocess.run(
        ["git", "log", "-1", "--format=%H|%cI", "--", str(PREREG_PATH.relative_to(REPO_ROOT))],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    commit_sha, commit_iso = r_log.stdout.strip().split("|", 1)
    logger.info(f"Pre-registration verified committed: {commit_sha} @ {commit_iso} | sha256={sha256_file(PREREG_PATH)}")
    return commit_sha, commit_iso


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def load_or_build_r3_features() -> dict[str, Any]:
    split_df = pd.read_csv(R3_DIR / "split.csv")
    train_tics = set(split_df[split_df["split"] == "train"]["tic_id"].astype(int))
    val_tics = set(split_df[split_df["split"] == "val"]["tic_id"].astype(int))
    test_tics = set(split_df[split_df["split"] == "test"]["tic_id"].astype(int))
    assert train_tics.isdisjoint(val_tics)
    assert train_tics.isdisjoint(test_tics)
    assert val_tics.isdisjoint(test_tics)
    assert len(train_tics) == 240 and len(val_tics) == 80 and len(test_tics) == 80

    tr_df = pd.read_csv(M3_DIR / "m3_candidates_train.csv")
    va_df = pd.read_csv(M3_DIR / "m3_candidates_val.csv")
    assert set(tr_df["split"].unique()) == {"train"}
    assert set(va_df["split"].unique()) == {"val"}
    assert set(tr_df["tic"].astype(int)).issubset(train_tics)
    assert set(va_df["tic"].astype(int)).issubset(val_tics)
    assert (set(tr_df["tic"].astype(int)) | set(va_df["tic"].astype(int))).isdisjoint(test_tics)

    tr_views = np.load(M3_DIR / "m3_views_train.npz")
    va_views = np.load(M3_DIR / "m3_views_val.npz")
    xg_tr, xl_tr = np.asarray(tr_views["xg"], np.float32), np.asarray(tr_views["xl"], np.float32)
    xg_va, xl_va = np.asarray(va_views["xg"], np.float32), np.asarray(va_views["xl"], np.float32)
    assert len(tr_df) == len(xg_tr) == 4765
    assert len(va_df) == len(xg_va) == 1190

    cache_path = ARTIFACTS_DIR / "r3_features_cache_v2p.npz"
    if cache_path.is_file():
        z = np.load(cache_path, allow_pickle=True)
        xf_tr = np.asarray(z["xf_train"], dtype=np.float32)
        xf_va = np.asarray(z["xf_val"], dtype=np.float32)
        logger.info(f"Loaded cached R3 features from {cache_path}: train={xf_tr.shape}, val={xf_va.shape}")
        return {
            "train_tics": train_tics,
            "val_tics": val_tics,
            "test_tics": test_tics,
            "tr_df": tr_df,
            "va_df": va_df,
            "xg_tr": xg_tr,
            "xl_tr": xl_tr,
            "xf_tr": xf_tr,
            "xg_va": xg_va,
            "xl_va": xl_va,
            "xf_va": xf_va,
            "r3_extract_seconds": 0.0,
        }

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    partial_jsonl = ARTIFACTS_DIR / "r3_partial_v2p.jsonl"
    by_key: dict[tuple[str, int, int], list[dict[str, float]]] = {}
    if partial_jsonl.is_file():
        for line in partial_jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            by_key[(rec["split"], int(rec["tic"]), int(rec["trial_idx"]))] = rec["cands"]
        logger.info(f"Resumed {len(by_key)} R3 items from {partial_jsonl}")

    grid_df = pd.read_csv(R3_DIR / "r3_injection_grid.csv")
    tasks: list[dict] = []
    for _, r in grid_df[grid_df["split"].isin(["train", "val"])].iterrows():
        key = (str(r["split"]), int(r["tic"]), int(r["trial_idx"]))
        if key in by_key:
            continue
        tasks.append({
            "tic": int(r["tic"]),
            "trial_idx": int(r["trial_idx"]),
            "split": str(r["split"]),
            "lc_path": str(R3_LC_DIR / f"TIC{int(r['tic'])}.npz"),
            "true_period": float(r["true_period"]),
            "t0": float(r["t0"]),
            "b": float(r["b"]),
            "k": float(r["k"]),
            "a_rs": float(r["a_rs"]),
            "u1": float(r["u1"]),
            "u2": float(r["u2"]),
        })
    for tic in sorted(train_tics):
        key = ("train", int(tic), -1)
        if key in by_key:
            continue
        tasks.append({
            "tic": int(tic),
            "trial_idx": -1,
            "split": "train",
            "lc_path": str(R3_LC_DIR / f"TIC{int(tic)}.npz"),
        })

    t0 = time.time()
    if tasks:
        logger.info(f"Extracting 8 BLS features for {len(tasks)} remaining R3 train/val LCs ({N_WORKERS} workers)...")
        sys.stdout.flush()
        buf: list[str] = []
        done = 0
        with ProcessPoolExecutor(max_workers=N_WORKERS, initializer=init_bls_worker) as ex:
            futs = [ex.submit(worker_r3_task, tk) for tk in tasks]
            for fut in as_completed(futs):
                res = fut.result()
                by_key[(res["split"], res["tic"], res["trial_idx"])] = res["cands"]
                buf.append(json.dumps(res))
                done += 1
                if len(buf) >= 56 or done == len(tasks):
                    with open(partial_jsonl, "a", encoding="utf-8") as f:
                        f.write("\n".join(buf) + "\n")
                    buf.clear()
                    logger.info(f"  [R3 features] {len(by_key)}/1191 total LCs ({time.time() - t0:.1f}s)")
                    sys.stdout.flush()

    def align_features(df_cand: pd.DataFrame, split_expected: str) -> np.ndarray:
        n_rows = len(df_cand)
        xf = np.zeros((n_rows, len(FEATURE_NAMES)), dtype=np.float32)
        max_p_err, max_pow_err = 0.0, 0.0
        for row_idx, row in df_cand.iterrows():
            v_idx = int(row["view_idx"])
            assert v_idx == row_idx
            cands = by_key[(split_expected, int(row["tic"]), int(row["trial_idx"]))]
            rk = int(row["candidate_rank"]) - 1
            c = cands[rk]
            max_p_err = max(max_p_err, abs(c["period"] - float(row["period"])))
            max_pow_err = max(max_pow_err, abs(c["peak_power"] - float(row["bls_power"])))
            xf[v_idx] = [float(c[nm]) for nm in FEATURE_NAMES]
        assert max_p_err < 1e-8, f"{split_expected} period mismatch: {max_p_err}"
        assert max_pow_err < 1e-8, f"{split_expected} bls_power mismatch: {max_pow_err}"
        logger.info(f"  Verified {split_expected} bit-exact BLS parity: max_dp={max_p_err:.2e}, max_dpow={max_pow_err:.2e}")
        return xf

    xf_tr = align_features(tr_df, "train")
    xf_va = align_features(va_df, "val")
    elapsed = time.time() - t0
    np.savez_compressed(cache_path, xf_train=xf_tr, xf_val=xf_va)
    logger.info(f"Saved {cache_path} in {elapsed:.1f}s")
    return {
        "train_tics": train_tics,
        "val_tics": val_tics,
        "test_tics": test_tics,
        "tr_df": tr_df,
        "va_df": va_df,
        "xg_tr": xg_tr,
        "xl_tr": xl_tr,
        "xf_tr": xf_tr,
        "xg_va": xg_va,
        "xl_va": xl_va,
        "xf_va": xf_va,
        "r3_extract_seconds": elapsed,
    }


def load_or_build_b2_cache(r3_all_tics: set[int]) -> dict[str, Any]:
    df_cal = pd.read_csv(B2_CAL_MANIFEST)
    df_eval = pd.read_csv(B2_EVAL_MANIFEST)
    assert len(df_cal) == 539 and len(df_eval) == 500
    b2_tics = set(df_cal["tic_id"].astype(int)) | set(df_eval["tic_id"].astype(int))
    assert b2_tics.isdisjoint(r3_all_tics), "Overlap between B2 and R3!"

    cache_path = ARTIFACTS_DIR / "b2_controls_cache_v2p.npz"
    if cache_path.is_file():
        z = np.load(cache_path, allow_pickle=True)
        logger.info(f"Loaded cached B2 controls from {cache_path}: n_cands={len(z['xf'])}")
        return {k: z[k] for k in z.files} | {"b2_extract_seconds": 0.0}

    shards_dir = ARTIFACTS_DIR / "b2_shards_tmp"
    shards_dir.mkdir(parents=True, exist_ok=True)
    existing_shards = sorted(shards_dir.glob("shard_*.npz"))
    done_keys: set[tuple[str, int]] = set()
    xg_parts, xl_parts, xf_parts = [], [], []
    cohort_parts, tic_parts, rank_parts, period_parts = [], [], [], []
    for sp in existing_shards:
        z = np.load(sp, allow_pickle=True)
        xg_parts.append(z["xg"])
        xl_parts.append(z["xl"])
        xf_parts.append(z["xf"])
        cohort_parts.append(z["cohort"])
        tic_parts.append(z["tic_id"])
        rank_parts.append(z["candidate_rank"])
        period_parts.append(z["period"])
        for c_i, t_i in zip(z["cohort"], z["tic_id"]):
            done_keys.add((str(c_i), int(t_i)))
    if done_keys:
        logger.info(f"Resumed {len(done_keys)} B2 stars from {len(existing_shards)} shards")

    tasks = []
    for cohort, df_m in [("B2_CAL", df_cal), ("B2_EVAL", df_eval)]:
        for _, r in df_m.iterrows():
            tid = int(r["tic_id"])
            if (cohort, tid) in done_keys:
                continue
            tasks.append({
                "cohort": cohort,
                "item_id": str(tid),
                "tic_id": tid,
                "lc_path": str(REPO_ROOT / str(r["lc_path"])),
                "rel_lc_path": str(r["lc_path"]),
            })

    t0 = time.time()
    shard_idx = len(existing_shards)
    if tasks:
        logger.info(f"Extracting B2 control pools + 8 BLS features for {len(tasks)} remaining LCs ({N_WORKERS} workers)...")
        sys.stdout.flush()
        batch_buf: list[dict] = []
        done = 0
        with ProcessPoolExecutor(max_workers=N_WORKERS, initializer=init_bls_worker) as ex:
            futs = [ex.submit(worker_lc_views_features_task, tk) for tk in tasks]
            for fut in as_completed(futs):
                batch_buf.append(fut.result())
                done += 1
                if len(batch_buf) >= 56 or done == len(tasks):
                    xg_b = np.concatenate([b["xg"] for b in batch_buf], axis=0).astype(np.float32)
                    xl_b = np.concatenate([b["xl"] for b in batch_buf], axis=0).astype(np.float32)
                    xf_b = np.concatenate([b["xf"] for b in batch_buf], axis=0).astype(np.float32)
                    coh_b, tic_b, rk_b, per_b = [], [], [], []
                    for b in batch_buf:
                        for ki, c in enumerate(b["cands"], 1):
                            coh_b.append(b["cohort"])
                            tic_b.append(b["tic_id"])
                            rk_b.append(ki)
                            per_b.append(float(c["period"]))
                    sp_path = shards_dir / f"shard_{shard_idx:04d}.npz"
                    np.savez_compressed(
                        sp_path,
                        xg=xg_b,
                        xl=xl_b,
                        xf=xf_b,
                        cohort=np.array(coh_b),
                        tic_id=np.array(tic_b, dtype=np.int64),
                        candidate_rank=np.array(rk_b, dtype=np.int64),
                        period=np.array(per_b, dtype=np.float64),
                    )
                    xg_parts.append(xg_b)
                    xl_parts.append(xl_b)
                    xf_parts.append(xf_b)
                    cohort_parts.append(np.array(coh_b))
                    tic_parts.append(np.array(tic_b, dtype=np.int64))
                    rank_parts.append(np.array(rk_b, dtype=np.int64))
                    period_parts.append(np.array(per_b, dtype=np.float64))
                    done_keys.update((b["cohort"], b["tic_id"]) for b in batch_buf)
                    batch_buf.clear()
                    shard_idx += 1
                    logger.info(f"  [B2 controls] {len(done_keys)}/1039 total LCs ({time.time() - t0:.1f}s)")
                    sys.stdout.flush()

    out = {
        "xg": np.concatenate(xg_parts, axis=0).astype(np.float32),
        "xl": np.concatenate(xl_parts, axis=0).astype(np.float32),
        "xf": np.concatenate(xf_parts, axis=0).astype(np.float32),
        "cohort": np.concatenate(cohort_parts, axis=0),
        "tic_id": np.concatenate(tic_parts, axis=0),
        "candidate_rank": np.concatenate(rank_parts, axis=0),
        "period": np.concatenate(period_parts, axis=0),
    }
    np.savez_compressed(cache_path, **out)
    elapsed = time.time() - t0
    logger.info(f"Saved {cache_path} ({len(out['xf'])} candidate rows) in {elapsed:.1f}s")
    return out | {"b2_extract_seconds": elapsed}


class CandidateBDataset(Dataset):
    def __init__(self, xg: np.ndarray, xl: np.ndarray, xf: np.ndarray, labels: np.ndarray, group_ids: np.ndarray):
        self.xg = torch.tensor(xg, dtype=torch.float32)
        self.xl = torch.tensor(xl, dtype=torch.float32)
        self.xf = torch.tensor(xf, dtype=torch.float32)
        self.y = torch.tensor(labels, dtype=torch.float32)
        self.group_ids = torch.tensor(group_ids, dtype=torch.long)

    def __len__(self) -> int:
        return len(self.y)

    def __getitem__(self, idx: int):
        return self.xg[idx], self.xl[idx], self.xf[idx], self.y[idx], self.group_ids[idx]


def compute_pairwise_ranking_loss(logits: torch.Tensor, labels: torch.Tensor, group_ids: torch.Tensor, margin: float = 1.0) -> torch.Tensor:
    loss = torch.tensor(0.0, device=logits.device)
    n_pairs = 0
    for gid in torch.unique(group_ids):
        if gid < 0:
            continue
        m = group_ids == gid
        g_logits = logits[m]
        g_labels = labels[m]
        pos_m = g_labels == 1.0
        neg_m = g_labels == 0.0
        if pos_m.any() and neg_m.any():
            diff = g_logits[pos_m].unsqueeze(1) - g_logits[neg_m].unsqueeze(0)
            pair_loss = torch.clamp(margin - diff, min=0.0)
            loss = loss + pair_loss.sum()
            n_pairs += pair_loss.numel()
    return loss / n_pairs if n_pairs > 0 else loss


def compute_binary_focal_loss(logits: torch.Tensor, labels: torch.Tensor, gamma: float = 2.0, alpha: float = 0.25) -> torch.Tensor:
    p = torch.sigmoid(logits)
    bce = nn.functional.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    p_t = p * labels + (1.0 - p) * (1.0 - labels)
    alpha_t = alpha * labels + (1.0 - alpha) * (1.0 - labels)
    return (alpha_t * torch.pow(1.0 - p_t, gamma) * bce).mean()


def evaluate_val_predictions(va_df: pd.DataFrame, scores: np.ndarray, val_loss: float) -> dict[str, Any]:
    df = va_df.copy()
    df["score"] = scores
    strict_01_top1 = 0
    strict_01_top5 = 0
    label_pos_top1 = 0
    fe_strict_01_top1 = 0
    fe_label_pos_top1 = 0
    promos_01 = 0
    demos_01 = 0

    for (_, _), grp in df.groupby(["tic", "trial_idx"], sort=True):
        fe_sorted = grp.sort_values("candidate_rank", ascending=True)
        fe_top1_s01 = bool(fe_sorted.iloc[0]["strict_match_01"])
        fe_top1_lbl = int(fe_sorted.iloc[0]["label"]) == 1
        fe_strict_01_top1 += int(fe_top1_s01)
        fe_label_pos_top1 += int(fe_top1_lbl)

        ml_sorted = grp.sort_values("score", ascending=False)
        ml_top1_s01 = bool(ml_sorted.iloc[0]["strict_match_01"])
        ml_top1_lbl = int(ml_sorted.iloc[0]["label"]) == 1
        strict_01_top1 += int(ml_top1_s01)
        label_pos_top1 += int(ml_top1_lbl)
        strict_01_top5 += int(bool(ml_sorted.head(5)["strict_match_01"].any()))

        if ml_top1_s01 and not fe_top1_s01:
            promos_01 += 1
        if fe_top1_s01 and not ml_top1_s01:
            demos_01 += 1

    y = df["label"].to_numpy(int)
    auc = float(roc_auc_score(y, scores))
    acc = float(((scores >= 0.5).astype(int) == y).mean())
    return {
        "n_val_injections": 238,
        "val_strict_01_top1": strict_01_top1,
        "val_strict_01_rate_pct": strict_01_top1 / 238.0 * 100.0,
        "val_label_pos_top1": label_pos_top1,
        "val_strict_01_top5": strict_01_top5,
        "fe_strict_01_top1": fe_strict_01_top1,
        "fe_label_pos_top1": fe_label_pos_top1,
        "promotions_01": promos_01,
        "demotions_01": demos_01,
        "net_vs_fe_01": promos_01 - demos_01,
        "val_candidate_auc": auc,
        "val_candidate_acc": acc,
        "val_loss": float(val_loss),
        "val_score_max": float(np.max(scores)),
        "val_score_p95": float(np.percentile(scores, 95)),
    }


def make_group_ids(df: pd.DataFrame) -> np.ndarray:
    group_map: dict[tuple[int, int], int] = {}
    gids = []
    nxt = 0
    for _, row in df.iterrows():
        tr = int(row["trial_idx"])
        if tr < 0:
            gids.append(-1)
        else:
            key = (int(row["tic"]), tr)
            if key not in group_map:
                group_map[key] = nxt
                nxt += 1
            gids.append(group_map[key])
    return np.array(gids, dtype=np.int64)


def train_mlb1_seed(
    seed: int,
    xg_tr: np.ndarray,
    xl_tr: np.ndarray,
    xf_tr_norm: np.ndarray,
    y_tr: np.ndarray,
    g_tr: np.ndarray,
    va_df: pd.DataFrame,
    xg_va: np.ndarray,
    xl_va: np.ndarray,
    xf_va_norm: np.ndarray,
    g_va: np.ndarray,
    scaler: dict[str, Any],
) -> tuple[dict[str, Any], TransitCNNWithBLSFeatures]:
    set_seed(seed)
    t0 = time.time()
    ds = CandidateBDataset(xg_tr, xl_tr, xf_tr_norm, y_tr, g_tr)
    g_cpu = torch.Generator().manual_seed(seed)
    dl = DataLoader(ds, batch_size=CFG_B1["batch_size"], shuffle=True, generator=g_cpu)

    model = TransitCNNWithBLSFeatures(global_bins=201, local_bins=61, n_bls_features=len(FEATURE_NAMES), dropout=CFG_B1["dropout"])
    optimizer = optim.Adam(model.parameters(), lr=CFG_B1["lr"], weight_decay=CFG_B1["weight_decay"])
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=CFG_B1["epochs"])

    xg_vt = torch.tensor(xg_va, dtype=torch.float32)
    xl_vt = torch.tensor(xl_va, dtype=torch.float32)
    xf_vt = torch.tensor(xf_va_norm, dtype=torch.float32)
    y_vt = torch.tensor(va_df["label"].to_numpy(np.float32), dtype=torch.float32)
    g_vt = torch.tensor(g_va, dtype=torch.long)

    best_key = (-1, -1, -1.0, 0)
    best_epoch = 0
    best_metrics: dict[str, Any] = {}
    best_ckpt: dict[str, Any] = {}
    history = []
    no_improve = 0

    for ep in range(1, CFG_B1["epochs"] + 1):
        model.train()
        loss_sum, nb = 0.0, 0
        for bg, bl, bf, by, bgid in dl:
            optimizer.zero_grad()
            logits = model(bg, bl, bf, return_logits=True)
            l_cls = compute_binary_focal_loss(logits, by, gamma=CFG_B1["focal_gamma"], alpha=CFG_B1["focal_alpha"])
            l_rnk = compute_pairwise_ranking_loss(logits, by, bgid, margin=CFG_B1["margin"])
            loss = l_cls + CFG_B1["ranking_weight"] * l_rnk
            loss.backward()
            optimizer.step()
            loss_sum += float(loss.item())
            nb += 1
        scheduler.step()

        model.eval()
        with torch.no_grad():
            val_logits = model(xg_vt, xl_vt, xf_vt, return_logits=True)
            v_cls = compute_binary_focal_loss(val_logits, y_vt, gamma=CFG_B1["focal_gamma"], alpha=CFG_B1["focal_alpha"])
            v_rnk = compute_pairwise_ranking_loss(val_logits, y_vt, g_vt, margin=CFG_B1["margin"])
            v_loss = float((v_cls + CFG_B1["ranking_weight"] * v_rnk).item())
            v_scores = torch.sigmoid(val_logits).cpu().numpy()

        vm = evaluate_val_predictions(va_df, v_scores, v_loss)
        history.append({"epoch": ep, "train_loss": loss_sum / max(nb, 1), **vm})
        key = (vm["val_strict_01_top1"], vm["val_label_pos_top1"], vm["val_candidate_auc"], -ep)
        if key > best_key:
            best_key = key
            best_epoch = ep
            best_metrics = vm
            best_ckpt = {
                "model_state_dict": {k: v.cpu().clone() for k, v in model.state_dict().items()},
                "epoch": ep,
                "seed": seed,
                "config": CFG_B1,
                "scaler": scaler,
                "val_metrics": vm,
            }
            no_improve = 0
        else:
            no_improve += 1
            if no_improve >= CFG_B1["patience"]:
                break

    model.load_state_dict(best_ckpt["model_state_dict"])
    model.eval()
    elapsed = time.time() - t0

    out_dir = ARTIFACTS_DIR / f"ml_b1_seed_{seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    bin_path = out_dir / "artifact.bin"
    torch.save(best_ckpt, bin_path)
    bin_sha = sha256_file(bin_path)
    meta = {
        "model_family": "ML-B1",
        "seed": seed,
        "best_epoch": best_epoch,
        "parameters": sum(p.numel() for p in model.parameters()),
        "artifact_bin_sha256": bin_sha,
        "training_time_seconds": elapsed,
        "config": CFG_B1,
        "val_metrics": best_metrics,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    json_save(out_dir / "meta.json", meta)
    json_save(out_dir / "training_history.json", history)
    logger.info(
        f"[ML-B1 seed={seed}] best_ep={best_epoch} | val_strict_01={best_metrics['val_strict_01_top1']}/238 "
        f"(fe={best_metrics['fe_strict_01_top1']}/238) | auc={best_metrics['val_candidate_auc']:.4f} | max_p={best_metrics['val_score_max']:.4f}"
    )
    return meta, model


def train_mlb0_seed(
    seed: int,
    xf_tr_norm: np.ndarray,
    y_tr: np.ndarray,
    va_df: pd.DataFrame,
    xf_va_norm: np.ndarray,
    scaler: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    t0 = time.time()
    clf = LogisticRegression(
        penalty="l2",
        C=1.0,
        class_weight="balanced",
        solver="lbfgs",
        max_iter=1000,
        random_state=seed,
    )
    clf.fit(xf_tr_norm, y_tr.astype(int))
    model_dict = {
        "model_family": "ML-B0",
        "seed": seed,
        "feature_names": list(FEATURE_NAMES),
        "coef": [float(v) for v in clf.coef_.reshape(-1)],
        "intercept": float(clf.intercept_[0]),
        "C": 1.0,
        "class_weight": "balanced",
        "solver": "lbfgs",
        "scaler": scaler,
    }
    v_scores = predict_mlb0_scores(model_dict, xf_va_norm)
    v_loss = float(log_loss(va_df["label"].to_numpy(int), np.clip(v_scores, 1e-7, 1.0 - 1e-7)))
    vm = evaluate_val_predictions(va_df, v_scores, v_loss)
    elapsed = time.time() - t0

    out_dir = ARTIFACTS_DIR / f"ml_b0_seed_{seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    m_path = out_dir / "ml_b0_model.json"
    json_save(m_path, model_dict)
    m_sha = sha256_file(m_path)
    meta = {
        "model_family": "ML-B0",
        "seed": seed,
        "artifact_json_sha256": m_sha,
        "training_time_seconds": elapsed,
        "val_metrics": vm,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    json_save(out_dir / "meta.json", meta)
    logger.info(
        f"[ML-B0 seed={seed}] val_strict_01={vm['val_strict_01_top1']}/238 "
        f"| auc={vm['val_candidate_auc']:.4f} | max_p={vm['val_score_max']:.4f}"
    )
    return meta, model_dict


def main() -> None:
    t_all = time.time()
    prereg_sha = sha256_file(PREREG_PATH)
    prereg_commit, prereg_commit_iso = verify_prereg_committed()

    r3 = load_or_build_r3_features()
    r3_all_tics = r3["train_tics"] | r3["val_tics"] | r3["test_tics"]
    b2 = load_or_build_b2_cache(r3_all_tics)

    scaler = fit_feature_scaler(r3["xf_tr"])
    scaler["source"] = "R3 train split ONLY (4,765 candidate rows across 240 train stars)"
    json_save(ARTIFACTS_DIR / "scaler_train_stats.json", scaler)

    xf_tr_norm = transform_features(r3["xf_tr"], scaler)
    xf_va_norm = transform_features(r3["xf_va"], scaler)
    y_tr = r3["tr_df"]["label"].to_numpy(np.float32)
    g_tr = make_group_ids(r3["tr_df"])
    g_va = make_group_ids(r3["va_df"])

    b1_metas: list[dict[str, Any]] = []
    b1_models: dict[int, TransitCNNWithBLSFeatures] = {}
    b0_metas: list[dict[str, Any]] = []
    b0_models: dict[int, dict[str, Any]] = {}

    for seed in PREREG_SEEDS:
        meta_b1, mod_b1 = train_mlb1_seed(
            seed, r3["xg_tr"], r3["xl_tr"], xf_tr_norm, y_tr, g_tr,
            r3["va_df"], r3["xg_va"], r3["xl_va"], xf_va_norm, g_va, scaler,
        )
        b1_metas.append(meta_b1)
        b1_models[seed] = mod_b1

        meta_b0, mod_b0 = train_mlb0_seed(
            seed, xf_tr_norm, y_tr, r3["va_df"], xf_va_norm, scaler,
        )
        b0_metas.append(meta_b0)
        b0_models[seed] = mod_b0

    def pick_best(metas: list[dict[str, Any]]) -> dict[str, Any]:
        return sorted(
            metas,
            key=lambda m: (
                -int(m["val_metrics"]["val_strict_01_top1"]),
                -float(m["val_metrics"]["val_candidate_auc"]),
                float(m["val_metrics"]["val_loss"]),
                int(m["seed"]),
            ),
        )[0]

    sel_b1 = pick_best(b1_metas)
    sel_b0 = pick_best(b0_metas)
    logger.info(
        f"SELECTED ML-B1: seed={sel_b1['seed']} (val_strict_01={sel_b1['val_metrics']['val_strict_01_top1']}/238, "
        f"H-B1 vs FE={sel_b1['val_metrics']['fe_strict_01_top1']}/238)"
    )
    logger.info(
        f"SELECTED ML-B0: seed={sel_b0['seed']} (val_strict_01={sel_b0['val_metrics']['val_strict_01_top1']}/238)"
    )

    sel_b1_dir = ARTIFACTS_DIR / "ml_b1_selected"
    sel_b1_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ARTIFACTS_DIR / f"ml_b1_seed_{sel_b1['seed']}" / "artifact.bin", sel_b1_dir / "artifact.bin")
    json_save(sel_b1_dir / "meta.json", sel_b1 | {"selected_from_seeds": list(PREREG_SEEDS), "prereg_commit": prereg_commit, "prereg_sha256": prereg_sha})

    sel_b0_dir = ARTIFACTS_DIR / "ml_b0_selected"
    sel_b0_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ARTIFACTS_DIR / f"ml_b0_seed_{sel_b0['seed']}" / "ml_b0_model.json", sel_b0_dir / "ml_b0_model.json")
    json_save(sel_b0_dir / "meta.json", sel_b0 | {"selected_from_seeds": list(PREREG_SEEDS), "prereg_commit": prereg_commit, "prereg_sha256": prereg_sha})

    TABLES_V2_DIR.mkdir(parents=True, exist_ok=True)
    val_rows = []
    fe_ref = sel_b1["val_metrics"]["fe_strict_01_top1"]
    fe_lbl_ref = sel_b1["val_metrics"]["fe_label_pos_top1"]
    val_rows.append({
        "model": "BLS Frontend (4-dur)",
        "seed": "deterministic",
        "selected": False,
        "best_epoch": 0,
        "val_injections_total": 238,
        "val_strict_01_top1": fe_ref,
        "val_strict_01_rate_pct": fe_ref / 238.0 * 100.0,
        "val_label_pos_top1": fe_lbl_ref,
        "hb1_delta_vs_frontend_k": 0,
        "hb1_ge_frontend": True,
        "val_candidate_auc": np.nan,
        "val_loss": np.nan,
        "val_score_max": np.nan,
        "artifact_sha256": "",
        "analysis_type": "EXPLORATORY (R3 val only)",
    })
    for m in b1_metas + b0_metas:
        fam = m["model_family"]
        sd = int(m["seed"])
        vm = m["val_metrics"]
        is_sel = (sd == int(sel_b1["seed"])) if fam == "ML-B1" else (sd == int(sel_b0["seed"]))
        val_rows.append({
            "model": fam,
            "seed": sd,
            "selected": bool(is_sel),
            "best_epoch": int(m.get("best_epoch", 0)),
            "val_injections_total": 238,
            "val_strict_01_top1": int(vm["val_strict_01_top1"]),
            "val_strict_01_rate_pct": float(vm["val_strict_01_rate_pct"]),
            "val_label_pos_top1": int(vm["val_label_pos_top1"]),
            "hb1_delta_vs_frontend_k": int(vm["val_strict_01_top1"]) - fe_ref,
            "hb1_ge_frontend": bool(int(vm["val_strict_01_top1"]) >= fe_ref),
            "val_candidate_auc": float(vm["val_candidate_auc"]),
            "val_loss": float(vm["val_loss"]),
            "val_score_max": float(vm["val_score_max"]),
            "artifact_sha256": m.get("artifact_bin_sha256", m.get("artifact_json_sha256", "")),
            "analysis_type": "EXPLORATORY (R3 val only)",
        })
    r3_val_csv = TABLES_V2_DIR / "ml_b_r3_val_per_seed_v2p.csv"
    pd.DataFrame(val_rows).to_csv(r3_val_csv, index=False)

    xf_b2_norm = transform_features(b2["xf"], scaler)
    b2_df = pd.DataFrame({
        "cohort": b2["cohort"],
        "tic_id": b2["tic_id"],
        "candidate_rank": b2["candidate_rank"],
    })
    b2_models_scores: dict[tuple[str, str], np.ndarray] = {}
    for seed in PREREG_SEEDS:
        b2_models_scores[("ML-B1", str(seed))] = predict_mlb1_scores(b1_models[seed], b2["xg"], b2["xl"], xf_b2_norm)
        b2_models_scores[("ML-B0", str(seed))] = predict_mlb0_scores(b0_models[seed], xf_b2_norm)

    thr_rows = []
    for (fam, sd_str), cand_scores in b2_models_scores.items():
        b2_df["score"] = cand_scores
        star_max = b2_df.groupby(["cohort", "tic_id"], sort=False)["score"].max().reset_index()
        cal_s = np.sort(star_max[star_max["cohort"] == "B2_CAL"]["score"].to_numpy(float))
        eval_s = star_max[star_max["cohort"] == "B2_EVAL"]["score"].to_numpy(float)
        assert len(cal_s) == 539 and len(eval_s) == 500
        is_sel = (sd_str == str(sel_b1["seed"])) if fam == "ML-B1" else (sd_str == str(sel_b0["seed"]))
        for tf in TARGET_FARS:
            k_pr = int(round(len(cal_s) * tf))
            k_vf = int(np.floor(len(cal_s) * tf))
            tau_pr = float(cal_s[len(cal_s) - k_pr])
            tau_vf = float(cal_s[len(cal_s) - k_vf])
            cal_fa_pr = int(np.sum(cal_s >= tau_pr))
            eval_fa_pr = int(np.sum(eval_s >= tau_pr))
            eval_fa_vf = int(np.sum(eval_s >= tau_vf))
            thr_rows.append({
                "model": fam,
                "seed": int(sd_str),
                "selected": bool(is_sel),
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "b2_cal_n": 539,
                "b2_eval_n": 500,
                "tau_protocol_round": tau_pr,
                "b2_cal_fa_pr": cal_fa_pr,
                "b2_cal_far_pr_pct": cal_fa_pr / 539.0 * 100.0,
                "b2_eval_fa_pr": eval_fa_pr,
                "b2_eval_far_pr_pct": eval_fa_pr / 500.0 * 100.0,
                "tau_v2h_floor": tau_vf,
                "b2_eval_fa_vf": eval_fa_vf,
                "b2_eval_far_vf_pct": eval_fa_vf / 500.0 * 100.0,
                "analysis_type": "EXPLORATORY (B2 calibration/eval only)",
            })
    b2_thr_csv = TABLES_V2_DIR / "ml_b_b2_thresholds_v2p.csv"
    pd.DataFrame(thr_rows).to_csv(b2_thr_csv, index=False)

    summary_stage1 = {
        "stage": "STAGE_1_R3_TRAIN_AND_B2_CALIBRATION",
        "prereg_path": str(PREREG_PATH.relative_to(REPO_ROOT)),
        "prereg_sha256": prereg_sha,
        "prereg_commit": prereg_commit,
        "prereg_commit_iso": prereg_commit_iso,
        "scaler_sha256": sha256_file(ARTIFACTS_DIR / "scaler_train_stats.json"),
        "selected_ml_b1_seed": int(sel_b1["seed"]),
        "selected_ml_b0_seed": int(sel_b0["seed"]),
        "r3_extract_seconds": float(r3["r3_extract_seconds"]),
        "b2_extract_seconds": float(b2["b2_extract_seconds"]),
        "total_stage1_seconds": float(time.time() - t_all),
        "r4_touched": False,
    }
    json_save(ARTIFACTS_DIR / "stage1_summary_v2p.json", summary_stage1)
    logger.info(f"Stage 1 COMPLETE in {summary_stage1['total_stage1_seconds']:.1f}s (r4_touched=False)")


if __name__ == "__main__":
    main()
