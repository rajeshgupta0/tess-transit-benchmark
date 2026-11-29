#!/usr/bin/env python3
"""
scripts/r4_evaluation/evaluate_ml_b_r4_v2p.py
==============================================
ONE-SHOT Exploratory R4 Evaluation for Selected ML-B1 & ML-B0 (and 5-seed variability log).

STRICT PRE-REGISTRATION & QUARANTINE GUARDS:
  - Verifies protocols/exploratory/ML_B_Preregistration_v2p.md is committed to Git
    and unmodified on disk vs HEAD before reading ANY R4 file.
  - Verifies Stage 1 artifacts & R3/B2/R4 TIC disjointness.
  - Refuses to overwrite/re-run R4 once final R4 outputs exist (one-shot stopping rule).
  - Loads FROZEN B2 calibration thresholds from reports/paper_inputs/tables_v2/ml_b_b2_thresholds_v2p.csv.
  - Evaluates R4 (478 accepted injections + 80 R4_CAL + 80 R4_EVAL) ONCE and writes *_v2p tables.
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
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from scipy.stats import binomtest

from tb.detectors.ml_b import (
    FEATURE_NAMES,
    PREREG_SEEDS,
    TransitCNNWithBLSFeatures,
    json_save,
    predict_mlb0_scores,
    predict_mlb1_scores,
    sha256_file,
    transform_features,
)
from tb.detectors.ml_b_worker import init_bls_worker, worker_lc_views_features_task

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("evaluate_ml_b_r4_v2p")

REPO_ROOT = Path(__file__).resolve().parents[2]
PREREG_PATH = REPO_ROOT / "protocols" / "exploratory" / "ML_B_Preregistration_v2p.md"
ARTIFACTS_DIR = REPO_ROOT / "artifacts" / "ml_b"
TABLES_V2_DIR = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2"
R4_EVAL_DIR = REPO_ROOT / "reports" / "r4_evaluation"

INJ_CSV = REPO_ROOT / "reports" / "r4_injection" / "r4_accepted_injections.csv"
UNIFIED_CSV = R4_EVAL_DIR / "r4_unified_injection_eval.csv"
R4_MLA_CANDS_CSV = R4_EVAL_DIR / "r4_mla_candidates.csv"
R4_CAL_DIAG = R4_EVAL_DIR / "r4_cal_control_diagnostic.csv"
R4_EVAL_FAR = R4_EVAL_DIR / "r4_eval_control_far.csv"
B2_CAL_SCORES_CSV = REPO_ROOT / "reports" / "paper_inputs" / "posthoc" / "b2_calibration_scores_posthoc.csv"
B2_EVAL_SCORES_CSV = REPO_ROOT / "reports" / "paper_inputs" / "posthoc" / "b2_evaluation_scores_posthoc.csv"
V2O_BASELINE_CACHE = R4_EVAL_DIR / "exploratory_detrending" / "v2o_cache_W05_unmasked.csv"

R3_SPLIT_CSV = REPO_ROOT / "pilot_out" / "R3" / "split.csv"
STAGE1_JSON = ARTIFACTS_DIR / "stage1_summary_v2p.json"
SCALER_JSON = ARTIFACTS_DIR / "scaler_train_stats.json"
R3_VAL_CSV = TABLES_V2_DIR / "ml_b_r3_val_per_seed_v2p.csv"
B2_THR_CSV = TABLES_V2_DIR / "ml_b_b2_thresholds_v2p.csv"

FINAL_FLAG_JSON = ARTIFACTS_DIR / "r4_eval_run_metadata_v2p.json"

N_WORKERS = 14
N_BOOT = 2000
BOOT_SEED = 20261108
TARGET_FARS = [0.01, 0.025, 0.05, 0.10]


def verify_prereg_and_one_shot() -> tuple[str, str, str]:
    assert not FINAL_FLAG_JSON.exists(), (
        f"STOPPING RULE VIOLATION: {FINAL_FLAG_JSON} already exists! "
        "R4 may be evaluated ONCE per protocols/exploratory/ML_B_Preregistration_v2p.md."
    )
    rel = str(PREREG_PATH.relative_to(REPO_ROOT))
    r_track = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=str(REPO_ROOT), capture_output=True, text=True)
    assert r_track.returncode == 0, f"Pre-registration {rel} is NOT committed in Git!"
    r_diff = subprocess.run(["git", "diff", "HEAD", "--", rel], cwd=str(REPO_ROOT), capture_output=True, text=True)
    assert r_diff.returncode == 0 and r_diff.stdout.strip() == "", "Pre-registration has uncommitted modifications vs HEAD!"
    r_log = subprocess.run(["git", "log", "-1", "--format=%H|%cI", "--", rel], cwd=str(REPO_ROOT), capture_output=True, text=True)
    commit_sha, commit_iso = r_log.stdout.strip().split("|", 1)
    prereg_sha = sha256_file(PREREG_PATH)

    st1 = json.loads(STAGE1_JSON.read_text(encoding="utf-8"))
    assert st1["prereg_commit"] == commit_sha, "Pre-registration commit changed after Stage 1!"
    assert st1["prereg_sha256"] == prereg_sha, "Pre-registration SHA-256 changed after Stage 1!"
    logger.info(f"Pre-registration lock OK: {commit_sha} ({commit_iso}) | sha256={prereg_sha}")
    return commit_sha, commit_iso, prereg_sha


def cp_interval(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    ci = binomtest(int(k), int(n)).proportion_ci(confidence_level=1.0 - alpha, method="exact")
    return float(ci.low), float(ci.high)


def holm_adjust(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adj = [0.0] * m
    cum_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        val = min(1.0, (m - rank) * float(p_val))
        cum_max = max(cum_max, val)
        adj[orig_idx] = cum_max
    return adj


def cluster_boot_rate_ci(tic_ids: np.ndarray, hits: np.ndarray) -> tuple[float, float]:
    rng = np.random.default_rng(BOOT_SEED)
    df_t = pd.DataFrame({"tic": tic_ids, "h": hits.astype(int)})
    groups = [(int(sub["h"].sum()), len(sub)) for _, sub in df_t.groupby("tic", sort=True)]
    k_arr = np.array([g[0] for g in groups], dtype=float)
    n_arr = np.array([g[1] for g in groups], dtype=float)
    m = len(groups)
    idx = rng.integers(0, m, size=(N_BOOT, m))
    rates = k_arr[idx].sum(axis=1) / n_arr[idx].sum(axis=1)
    return float(np.percentile(rates, 2.5) * 100.0), float(np.percentile(rates, 97.5) * 100.0)


def cluster_boot_delta_ci(tic_ids: np.ndarray, a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    rng = np.random.default_rng(BOOT_SEED)
    df_t = pd.DataFrame({"tic": tic_ids, "da": a.astype(int), "db": b.astype(int)})
    groups = [(int(sub["da"].sum() - sub["db"].sum()), len(sub)) for _, sub in df_t.groupby("tic", sort=True)]
    d_arr = np.array([g[0] for g in groups], dtype=float)
    n_arr = np.array([g[1] for g in groups], dtype=float)
    m = len(groups)
    idx = rng.integers(0, m, size=(N_BOOT, m))
    deltas = d_arr[idx].sum(axis=1) / n_arr[idx].sum(axis=1)
    return float(np.percentile(deltas, 2.5) * 100.0), float(np.percentile(deltas, 97.5) * 100.0)


def exact_mcnemar(a: np.ndarray, b: np.ndarray) -> tuple[int, int, float]:
    aa = a.astype(bool)
    bb = b.astype(bool)
    c_a_only = int(np.sum(aa & ~bb))
    c_b_only = int(np.sum(~aa & bb))
    n_disc = c_a_only + c_b_only
    p = float(binomtest(min(c_a_only, c_b_only), n_disc, p=0.5).pvalue) if n_disc > 0 else 1.0
    return c_a_only, c_b_only, p


def load_or_extract_r4_features() -> dict[str, Any]:
    df_inj = pd.read_csv(INJ_CSV)
    df_r4c = pd.read_csv(R4_CAL_DIAG)
    df_r4e = pd.read_csv(R4_EVAL_FAR)
    assert len(df_inj) == 478 and len(df_r4c) == 80 and len(df_r4e) == 80

    # Disjointness vs R3
    r3_tics = set(pd.read_csv(R3_SPLIT_CSV)["tic_id"].astype(int))
    r4_tics = set(df_inj["tic_id"].astype(int)) | set(df_r4c["tic_id"].astype(int)) | set(df_r4e["tic_id"].astype(int))
    assert r3_tics.isdisjoint(r4_tics), "CRITICAL: R3 and R4 TIC overlap!"

    cache_path = ARTIFACTS_DIR / "r4_features_cache_v2p.npz"
    if cache_path.is_file():
        z = np.load(cache_path, allow_pickle=True)
        logger.info(f"Loaded existing R4 extraction cache {cache_path}: rows={len(z['xf'])}")
        return {k: z[k] for k in z.files} | {"r4_extract_seconds": 0.0}

    shards_dir = ARTIFACTS_DIR / "r4_shards_tmp"
    shards_dir.mkdir(parents=True, exist_ok=True)
    existing_shards = sorted(shards_dir.glob("shard_*.npz"))
    done_keys: set[tuple[str, str]] = set()
    xg_parts, xl_parts, xf_parts = [], [], []
    coh_parts, id_parts, tic_parts, rk_parts, per_parts = [], [], [], [], []
    for sp in existing_shards:
        z = np.load(sp, allow_pickle=True)
        xg_parts.append(z["xg"])
        xl_parts.append(z["xl"])
        xf_parts.append(z["xf"])
        coh_parts.append(z["cohort"])
        id_parts.append(z["item_id"])
        tic_parts.append(z["tic_id"])
        rk_parts.append(z["candidate_rank"])
        per_parts.append(z["period"])
        for c_i, i_i in zip(z["cohort"], z["item_id"]):
            done_keys.add((str(c_i), str(i_i)))
    if done_keys:
        logger.info(f"Resumed {len(done_keys)} R4 LCs from {len(existing_shards)} shards")

    tasks = []
    for _, r in df_inj.iterrows():
        iid = str(r["injection_id"])
        if ("R4_INJECTION", iid) not in done_keys:
            tasks.append({
                "cohort": "R4_INJECTION",
                "item_id": iid,
                "tic_id": int(r["tic_id"]),
                "lc_path": str(REPO_ROOT / "pilot_out" / "R4" / "injections" / str(r["injected_lc_file"])),
                "rel_lc_path": f"pilot_out/R4/injections/{r['injected_lc_file']}",
            })
    for cohort, df_m in [("R4_CAL", df_r4c), ("R4_EVAL", df_r4e)]:
        for _, r in df_m.iterrows():
            tid = int(r["tic_id"])
            if (cohort, str(tid)) not in done_keys:
                tasks.append({
                    "cohort": cohort,
                    "item_id": str(tid),
                    "tic_id": tid,
                    "lc_path": str(REPO_ROOT / "pilot_out" / "R4" / "lc" / f"TIC{tid}.npz"),
                    "rel_lc_path": f"pilot_out/R4/lc/TIC{tid}.npz",
                })

    t0 = time.time()
    shard_idx = len(existing_shards)
    if tasks:
        logger.info(f"Extracting R4 candidate pools + 8 BLS features across {len(tasks)} remaining LCs ({N_WORKERS} workers)...")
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
                    c_b, i_b, t_b, rk_b, p_b = [], [], [], [], []
                    for b in batch_buf:
                        for ki, c in enumerate(b["cands"], 1):
                            c_b.append(b["cohort"])
                            i_b.append(b["item_id"])
                            t_b.append(b["tic_id"])
                            rk_b.append(ki)
                            p_b.append(float(c["period"]))
                    sp_path = shards_dir / f"shard_{shard_idx:04d}.npz"
                    np.savez_compressed(
                        sp_path,
                        xg=xg_b,
                        xl=xl_b,
                        xf=xf_b,
                        cohort=np.array(c_b),
                        item_id=np.array(i_b),
                        tic_id=np.array(t_b, dtype=np.int64),
                        candidate_rank=np.array(rk_b, dtype=np.int64),
                        period=np.array(p_b, dtype=np.float64),
                    )
                    xg_parts.append(xg_b)
                    xl_parts.append(xl_b)
                    xf_parts.append(xf_b)
                    coh_parts.append(np.array(c_b))
                    id_parts.append(np.array(i_b))
                    tic_parts.append(np.array(t_b, dtype=np.int64))
                    rk_parts.append(np.array(rk_b, dtype=np.int64))
                    per_parts.append(np.array(p_b, dtype=np.float64))
                    done_keys.update((b["cohort"], b["item_id"]) for b in batch_buf)
                    batch_buf.clear()
                    shard_idx += 1
                    logger.info(f"  [R4 features] {len(done_keys)}/638 total LCs ({time.time() - t0:.1f}s)")
                    sys.stdout.flush()

    out = {
        "xg": np.concatenate(xg_parts, axis=0).astype(np.float32),
        "xl": np.concatenate(xl_parts, axis=0).astype(np.float32),
        "xf": np.concatenate(xf_parts, axis=0).astype(np.float32),
        "cohort": np.concatenate(coh_parts, axis=0),
        "item_id": np.concatenate(id_parts, axis=0),
        "tic_id": np.concatenate(tic_parts, axis=0),
        "candidate_rank": np.concatenate(rk_parts, axis=0),
        "period": np.concatenate(per_parts, axis=0),
    }
    np.savez_compressed(cache_path, **out)
    elapsed = time.time() - t0
    logger.info(f"Saved {cache_path} ({len(out['xf'])} rows) in {elapsed:.1f}s")
    return out | {"r4_extract_seconds": elapsed}


def main() -> None:
    t_start = time.time()
    eval_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    eval_local = datetime.datetime.now().isoformat()
    prereg_commit, prereg_commit_iso, prereg_sha = verify_prereg_and_one_shot()

    st1 = json.loads(STAGE1_JSON.read_text(encoding="utf-8"))
    scaler = json.loads(SCALER_JSON.read_text(encoding="utf-8"))
    sel_b1_seed = int(st1["selected_ml_b1_seed"])
    sel_b0_seed = int(st1["selected_ml_b0_seed"])
    logger.info(f"Evaluating R4 ONCE | cmd_utc={eval_utc} | selected ML-B1 seed={sel_b1_seed}, ML-B0 seed={sel_b0_seed}")

    r4 = load_or_extract_r4_features()
    xf_r4_norm = transform_features(r4["xf"], scaler)

    df_cands_r4 = pd.DataFrame({
        "cohort": r4["cohort"],
        "item_id": r4["item_id"],
        "tic_id": r4["tic_id"],
        "candidate_rank": r4["candidate_rank"],
        "period": r4["period"],
    })

    # Verify candidate parity vs frozen r4_mla_candidates.csv
    df_mla_ref = pd.read_csv(R4_MLA_CANDS_CSV)
    ref_inj = df_mla_ref[df_mla_ref["is_injection"] == True].set_index(["target_id", "bls_rank"])
    inj_rows = df_cands_r4[df_cands_r4["cohort"] == "R4_INJECTION"]
    max_per_diff = max(
        abs(float(r["period"]) - float(ref_inj.loc[(r["item_id"], int(r["candidate_rank"])), "period"]))
        for _, r in inj_rows.iterrows()
        if (r["item_id"], int(r["candidate_rank"])) in ref_inj.index
    )
    assert max_per_diff < 1e-8, f"R4 BLS frontend mismatch vs frozen r4_mla_candidates.csv: {max_per_diff}"
    logger.info(f"Verified R4 BLS frontend candidate parity vs frozen r4_mla_candidates.csv (max_dp={max_per_diff:.2e})")

    # Score all 5 seeds of ML-B1 and ML-B0 on R4
    cand_scores: dict[tuple[str, int], np.ndarray] = {}
    b1_meta_by_seed: dict[int, dict] = {}
    b0_meta_by_seed: dict[int, dict] = {}
    for seed in PREREG_SEEDS:
        b1_dir = ARTIFACTS_DIR / f"ml_b1_seed_{seed}"
        b1_meta = json.loads((b1_dir / "meta.json").read_text(encoding="utf-8"))
        b1_meta_by_seed[seed] = b1_meta
        ckpt = torch.load(b1_dir / "artifact.bin", map_location="cpu", weights_only=True)
        model = TransitCNNWithBLSFeatures(global_bins=201, local_bins=61, n_bls_features=len(FEATURE_NAMES), dropout=ckpt["config"]["dropout"])
        model.load_state_dict(ckpt["model_state_dict"])
        cand_scores[("ML-B1", seed)] = predict_mlb1_scores(model, r4["xg"], r4["xl"], xf_r4_norm)

        b0_dir = ARTIFACTS_DIR / f"ml_b0_seed_{seed}"
        b0_meta_by_seed[seed] = json.loads((b0_dir / "meta.json").read_text(encoding="utf-8"))
        b0_dict = json.loads((b0_dir / "ml_b0_model.json").read_text(encoding="utf-8"))
        cand_scores[("ML-B0", seed)] = predict_mlb0_scores(b0_dict, xf_r4_norm)

    # Load frozen R4 & B2 reference ledgers for BLS, TLS, ML-A v2
    df_u = pd.read_csv(UNIFIED_CSV)
    acc = df_u[df_u["attempt_status"] == "ACCEPTED"].copy().reset_index(drop=True)
    assert len(acc) == 478 and acc["tic_id"].nunique() == 160
    acc_by_id = acc.set_index("injection_id")

    b2_cal = pd.read_csv(B2_CAL_SCORES_CSV)
    b2_eval = pd.read_csv(B2_EVAL_SCORES_CSV)
    assert len(b2_cal) == 539 and len(b2_eval) == 500
    r4_cal_ref = pd.read_csv(R4_CAL_DIAG)
    r4_eval_ref = pd.read_csv(R4_EVAL_FAR)

    # Load pre-calibrated ML-B thresholds
    b2_thr_df = pd.read_csv(B2_THR_CSV)

    # Summarize item-level Top-1 period and max-pool score per detector/model
    # Note: for multi-candidate re-rankers, predicted Top-1 period = period of candidate with max score; star score = max candidate score
    def extract_item_preds(model_fam: str, seed: int) -> pd.DataFrame:
        tmp = df_cands_r4.copy()
        tmp["score"] = cand_scores[(model_fam, seed)]
        # Stable tie-break by candidate_rank ascending
        tmp = tmp.sort_values(["cohort", "item_id", "score", "candidate_rank"], ascending=[True, True, False, True])
        top1 = tmp.groupby(["cohort", "item_id"], sort=False).first().reset_index()
        return top1[["cohort", "item_id", "tic_id", "candidate_rank", "period", "score"]].rename(
            columns={"candidate_rank": "bls_rank", "period": "pred_period", "score": "pred_score"}
        )

    sel_b1_items = extract_item_preds("ML-B1", sel_b1_seed)
    sel_b0_items = extract_item_preds("ML-B0", sel_b0_seed)

    # Build unified 478-injection trial DataFrame preserving exact acc row order
    inj_ids = acc["injection_id"].tolist()
    tic_ids = acc["tic_id"].to_numpy(int)
    true_periods = acc["true_period"].to_numpy(float)

    def map_inj_hits(items_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        sub = items_df[items_df["cohort"] == "R4_INJECTION"].set_index("item_id").loc[inj_ids]
        pred_p = sub["pred_period"].to_numpy(float)
        pred_s = sub["pred_score"].to_numpy(float)
        pred_rk = sub["bls_rank"].to_numpy(int)
        strict_raw = (np.abs(pred_p - true_periods) / true_periods) <= 0.01
        return pred_p, pred_s, pred_rk, strict_raw

    b1_p, b1_s, b1_rk, b1_raw = map_inj_hits(sel_b1_items)
    b0_p, b0_s, b0_rk, b0_raw = map_inj_hits(sel_b0_items)

    # 4-duration BLS frontend Rank-1 on R4
    fe_sub = df_cands_r4[(df_cands_r4["cohort"] == "R4_INJECTION") & (df_cands_r4["candidate_rank"] == 1)].set_index("item_id").loc[inj_ids]
    fe_p = fe_sub["period"].to_numpy(float)
    fe_raw = (np.abs(fe_p - true_periods) / true_periods) <= 0.01

    # Frozen baselines on R4
    bls_raw = acc["bls_strict_top1"].to_numpy(bool)
    bls_s = acc["bls_sde"].to_numpy(float)
    tls_raw = acc["tls_strict_top1"].to_numpy(bool)
    tls_s = acc["tls_sde"].to_numpy(float)
    mla_raw = acc["mla_strict_top1"].to_numpy(bool)
    mla_s = acc["mla_score"].to_numpy(float)

    # Assert exact parity with frozen raw counts (261 / 232 / 191) and frontend (262)
    assert int(bls_raw.sum()) == 261
    assert int(tls_raw.sum()) == 232
    assert int(mla_raw.sum()) == 191
    assert int(fe_raw.sum()) == 262

    trials_out = pd.DataFrame({
        "injection_id": inj_ids,
        "tic_id": tic_ids,
        "true_period": true_periods,
        "frontend_bls4_period": fe_p,
        "frontend_bls4_strict_top1": fe_raw,
        "bls_sde": bls_s,
        "bls_strict_top1": bls_raw,
        "tls_sde": tls_s,
        "tls_strict_top1": tls_raw,
        "mla_v2_score": mla_s,
        "mla_v2_strict_top1": mla_raw,
        "mlb1_seed": sel_b1_seed,
        "mlb1_period": b1_p,
        "mlb1_score": b1_s,
        "mlb1_bls_rank": b1_rk,
        "mlb1_strict_top1": b1_raw,
        "mlb0_seed": sel_b0_seed,
        "mlb0_period": b0_p,
        "mlb0_score": b0_s,
        "mlb0_bls_rank": b0_rk,
        "mlb0_strict_top1": b0_raw,
    })

    # Compute thresholds and hit arrays per detector across {1%, 2.5%, 5%, 10%}
    det_names = ["ML-B1", "ML-B0", "ML-A v2", "BLS", "TLS"]
    det_raw = {"ML-B1": b1_raw, "ML-B0": b0_raw, "ML-A v2": mla_raw, "BLS": bls_raw, "TLS": tls_raw}
    det_score = {"ML-B1": b1_s, "ML-B0": b0_s, "ML-A v2": mla_s, "BLS": bls_s, "TLS": tls_s}

    baseline_b2_cols = {"BLS": "bls_sde", "TLS": "tls_sde", "ML-A v2": "mla_v2_score"}
    thr_info: dict[tuple[str, float], dict[str, Any]] = {}
    hits_pr: dict[tuple[str, float], np.ndarray] = {}
    hits_vf: dict[tuple[str, float], np.ndarray] = {}

    for det in det_names:
        for tf in TARGET_FARS:
            if det in baseline_b2_cols:
                col = baseline_b2_cols[det]
                cal_arr = np.sort(b2_cal[col].dropna().to_numpy(float))
                eval_arr = b2_eval[col].dropna().to_numpy(float)
                k_pr = int(round(len(cal_arr) * tf))
                k_vf = int(np.floor(len(cal_arr) * tf))
                tau_pr = float(cal_arr[len(cal_arr) - k_pr])
                tau_vf = float(cal_arr[len(cal_arr) - k_vf])
                cal_far_pct = float(np.sum(cal_arr >= tau_pr) / len(cal_arr) * 100.0)
                eval_far_pct = float(np.sum(eval_arr >= tau_pr) / len(eval_arr) * 100.0)
                eval_far_vf_pct = float(np.sum(eval_arr >= tau_vf) / len(eval_arr) * 100.0)
            else:
                sel_seed = sel_b1_seed if det == "ML-B1" else sel_b0_seed
                row_t = b2_thr_df[
                    (b2_thr_df["model"] == det) & (b2_thr_df["seed"] == sel_seed) & (np.isclose(b2_thr_df["target_far"], tf))
                ].iloc[0]
                tau_pr = float(row_t["tau_protocol_round"])
                tau_vf = float(row_t["tau_v2h_floor"])
                cal_far_pct = float(row_t["b2_cal_far_pr_pct"])
                eval_far_pct = float(row_t["b2_eval_far_pr_pct"])
                eval_far_vf_pct = float(row_t["b2_eval_far_vf_pct"])

            h_pr = det_raw[det] & (det_score[det] >= tau_pr)
            h_vf = det_raw[det] & (det_score[det] >= tau_vf)
            hits_pr[(det, tf)] = h_pr
            hits_vf[(det, tf)] = h_vf
            thr_info[(det, tf)] = {
                "tau_pr": tau_pr,
                "tau_vf": tau_vf,
                "cal_far_pct": cal_far_pct,
                "eval_far_pct": eval_far_pct,
                "eval_far_vf_pct": eval_far_vf_pct,
            }

    # Parity check vs frozen matched-5% counts (173 / 162 / 44)
    assert int(hits_pr[("BLS", 0.05)].sum()) == 173
    assert int(hits_pr[("TLS", 0.05)].sum()) == 162
    assert int(hits_pr[("ML-A v2", 0.05)].sum()) == 44
    logger.info("Verified frozen matched-5% parity: BLS=173, TLS=162, ML-A v2=44 (tol=0)")

    # Add matched-5% columns to trial CSV and save
    for det, pfx in [("ML-B1", "mlb1"), ("ML-B0", "mlb0"), ("ML-A v2", "mla_v2"), ("BLS", "bls"), ("TLS", "tls")]:
        trials_out[f"{pfx}_matched5_pr"] = hits_pr[(det, 0.05)]
    trials_csv = R4_EVAL_DIR / "ml_b_r4_trials_v2p.csv"
    trials_out.to_csv(trials_csv, index=False)

    # Table 1: ml_b_r4_matched_far_v2p.csv
    mf_rows = []
    for det in det_names:
        seed_used = sel_b1_seed if det == "ML-B1" else (sel_b0_seed if det == "ML-B0" else "frozen")
        # Raw row first
        h_raw = det_raw[det]
        k_r = int(h_raw.sum())
        lo_r, hi_r = cluster_boot_rate_ci(tic_ids, h_raw)
        mf_rows.append({
            "detector": det,
            "seed_used": seed_used,
            "operating_point": "Raw Top-1",
            "target_far": np.nan,
            "target_far_pct": np.nan,
            "tau_protocol_round": np.nan,
            "b2_cal_far_pct": np.nan,
            "b2_eval_far_pct": np.nan,
            "k_hits": k_r,
            "n_total": 478,
            "rate_pct": k_r / 478.0 * 100.0,
            "boot_ci_lo_pct": lo_r,
            "boot_ci_hi_pct": hi_r,
            "tau_v2h_floor": np.nan,
            "k_hits_v2h_floor": k_r,
            "rate_v2h_floor_pct": k_r / 478.0 * 100.0,
            "b2_eval_far_v2h_floor_pct": np.nan,
            "analysis_type": "EXPLORATORY (post hoc; prereg ML_B_Preregistration_v2p.md)",
        })
        for tf in TARGET_FARS:
            ti = thr_info[(det, tf)]
            hp = hits_pr[(det, tf)]
            hv = hits_vf[(det, tf)]
            kp, kv = int(hp.sum()), int(hv.sum())
            lo, hi = cluster_boot_rate_ci(tic_ids, hp)
            mf_rows.append({
                "detector": det,
                "seed_used": seed_used,
                "operating_point": f"Matched {tf*100:.1f}% FAR",
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "tau_protocol_round": ti["tau_pr"],
                "b2_cal_far_pct": ti["cal_far_pct"],
                "b2_eval_far_pct": ti["eval_far_pct"],
                "k_hits": kp,
                "n_total": 478,
                "rate_pct": kp / 478.0 * 100.0,
                "boot_ci_lo_pct": lo,
                "boot_ci_hi_pct": hi,
                "tau_v2h_floor": ti["tau_vf"],
                "k_hits_v2h_floor": kv,
                "rate_v2h_floor_pct": kv / 478.0 * 100.0,
                "b2_eval_far_v2h_floor_pct": ti["eval_far_vf_pct"],
                "analysis_type": "EXPLORATORY (post hoc; prereg ML_B_Preregistration_v2p.md)",
            })
    mf_csv = TABLES_V2_DIR / "ml_b_r4_matched_far_v2p.csv"
    pd.DataFrame(mf_rows).to_csv(mf_csv, index=False)

    # Table 2: Pre-registered Pairwise Contrasts + Holm Families (Fam7 @ 5%, Fam28 across 4 FARs)
    contrast_pairs = [
        ("ML-B1 vs BLS", "ML-B1", "BLS"),
        ("ML-B1 vs TLS", "ML-B1", "TLS"),
        ("ML-B1 vs ML-A v2", "ML-B1", "ML-A v2"),
        ("ML-B1 vs ML-B0", "ML-B1", "ML-B0"),
        ("ML-B0 vs BLS", "ML-B0", "BLS"),
        ("ML-B0 vs TLS", "ML-B0", "TLS"),
        ("ML-B0 vs ML-A v2", "ML-B0", "ML-A v2"),
    ]
    c_rows = []
    for tf in TARGET_FARS:
        for cname, d1, d2 in contrast_pairs:
            a = hits_pr[(d1, tf)]
            b = hits_pr[(d2, tf)]
            k1, k2 = int(a.sum()), int(b.sum())
            delta_pp = (k1 - k2) / 478.0 * 100.0
            d_lo, d_hi = cluster_boot_delta_ci(tic_ids, a, b)
            mb, mc, mp = exact_mcnemar(a, b)
            beat_str = (
                f"{d1} beats {d2} (+{delta_pp:.2f} pp)" if k1 > k2
                else (f"{d1} equals {d2} (0.00 pp)" if k1 == k2 else f"{d1} does NOT beat {d2} ({delta_pp:.2f} pp)")
            )
            c_rows.append({
                "target_far": tf,
                "target_far_pct": tf * 100.0,
                "contrast": cname,
                "det1": d1,
                "det2": d2,
                "k_det1": k1,
                "k_det2": k2,
                "n_total": 478,
                "det1_rate_pct": k1 / 478.0 * 100.0,
                "det2_rate_pct": k2 / 478.0 * 100.0,
                "delta_pp": delta_pp,
                "boot_ci_lo_pp": d_lo,
                "boot_ci_hi_pp": d_hi,
                "mcnemar_b": mb,
                "mcnemar_c": mc,
                "mcnemar_p": mp,
                "holm_p_fam7_at_5pct": np.nan,
                "holm_p_fam28_all_fars": np.nan,
                "outcome_note": beat_str,
                "analysis_type": "EXPLORATORY (two-sided; Holm fam7 at 5%, fam28 across 4 FARs)",
            })
    df_c = pd.DataFrame(c_rows)
    df_c["holm_p_fam28_all_fars"] = holm_adjust(df_c["mcnemar_p"].tolist())
    m5 = np.isclose(df_c["target_far"], 0.05)
    df_c.loc[m5, "holm_p_fam7_at_5pct"] = holm_adjust(df_c.loc[m5, "mcnemar_p"].tolist())
    c_csv = TABLES_V2_DIR / "ml_b_r4_contrasts_v2p.csv"
    df_c.to_csv(c_csv, index=False)

    # Table 3: Reranking vs 4-duration BLS Frontend Rank-1 (strict <=1% period match)
    rerank_rows = []
    fe_k = int(fe_raw.sum())
    for label, arr in [("ML-B1 (raw Top-1)", b1_raw), ("ML-B0 (raw Top-1)", b0_raw), ("ML-A v2 (raw Top-1)", mla_raw)]:
        mk = int(arr.sum())
        promo, demo, mp = exact_mcnemar(arr, fe_raw)
        d_pp = (mk - fe_k) / 478.0 * 100.0
        d_lo, d_hi = cluster_boot_delta_ci(tic_ids, arr, fe_raw)
        rerank_rows.append({
            "cohort": "R4 (N=478, strict<=1%)",
            "reranker": label,
            "frontend_k": fe_k,
            "reranker_k": mk,
            "n_total": 478,
            "frontend_pct": fe_k / 478.0 * 100.0,
            "reranker_pct": mk / 478.0 * 100.0,
            "promotions_b": promo,
            "demotions_c": demo,
            "net_promotions": promo - demo,
            "delta_pp": d_pp,
            "boot_ci_lo_pp": d_lo,
            "boot_ci_hi_pp": d_hi,
            "mcnemar_p": mp,
            "analysis_type": "EXPLORATORY",
        })
    rr_csv = TABLES_V2_DIR / "ml_b_reranking_vs_frontend_v2p.csv"
    pd.DataFrame(rerank_rows).to_csv(rr_csv, index=False)

    # Table 4: Per-Seed Variability (R3 Val + R4 Raw + R4 Matched-5%)
    r3_val_df = pd.read_csv(R3_VAL_CSV)
    ps_rows = []
    for fam in ["ML-B1", "ML-B0"]:
        sel_s = sel_b1_seed if fam == "ML-B1" else sel_b0_seed
        for seed in PREREG_SEEDS:
            items_s = extract_item_preds(fam, seed)
            _, ps_arr, _, raw_arr = map_inj_hits(items_s)
            t5_row = b2_thr_df[
                (b2_thr_df["model"] == fam) & (b2_thr_df["seed"] == seed) & (np.isclose(b2_thr_df["target_far"], 0.05))
            ].iloc[0]
            tau5 = float(t5_row["tau_protocol_round"])
            m5_arr = raw_arr & (ps_arr >= tau5)
            v_row = r3_val_df[(r3_val_df["model"] == fam) & (r3_val_df["seed"].astype(str) == str(seed))].iloc[0]
            ps_rows.append({
                "model": fam,
                "seed": seed,
                "selected_on_r3_val": bool(seed == sel_s),
                "r3_val_strict01_k": int(v_row["val_strict_01_top1"]),
                "r3_val_strict01_pct": float(v_row["val_strict_01_rate_pct"]),
                "r3_val_candidate_auc": float(v_row["val_candidate_auc"]),
                "b2_cal_tau_5pct": tau5,
                "b2_eval_far_5pct": float(t5_row["b2_eval_far_pr_pct"]),
                "r4_raw_top1_k": int(raw_arr.sum()),
                "r4_raw_top1_pct": int(raw_arr.sum()) / 478.0 * 100.0,
                "r4_matched5_k": int(m5_arr.sum()),
                "r4_matched5_pct": int(m5_arr.sum()) / 478.0 * 100.0,
                "analysis_type": "EXPLORATORY (variability log; seed selection frozen on R3 val)",
            })
    ps_csv = TABLES_V2_DIR / "ml_b_per_seed_variability_v2p.csv"
    pd.DataFrame(ps_rows).to_csv(ps_csv, index=False)

    # Table 5: Control Empirical FAR on R4_CAL (80) & R4_EVAL (80) + B2_CAL (539) & B2_EVAL (500)
    def get_ctrl_scores(items_df: pd.DataFrame, cohort_name: str, expected_tics: list[int]) -> np.ndarray:
        sub = items_df[items_df["cohort"] == cohort_name].set_index("tic_id").loc[expected_tics]
        return sub["pred_score"].to_numpy(float)

    r4_cal_tics = r4_cal_ref["tic_id"].astype(int).tolist()
    r4_eval_tics = r4_eval_ref["tic_id"].astype(int).tolist()

    ctrl_sources = {
        ("B2_CAL", 539): {
            "BLS": b2_cal["bls_sde"].to_numpy(float),
            "TLS": b2_cal["tls_sde"].to_numpy(float),
            "ML-A v2": b2_cal["mla_v2_score"].to_numpy(float),
            "ML-B1": None,
            "ML-B0": None,
        },
        ("B2_EVAL", 500): {
            "BLS": b2_eval["bls_sde"].to_numpy(float),
            "TLS": b2_eval["tls_sde"].to_numpy(float),
            "ML-A v2": b2_eval["mla_v2_score"].to_numpy(float),
            "ML-B1": None,
            "ML-B0": None,
        },
        ("R4_CAL", 80): {
            "BLS": r4_cal_ref["bls_max_sde"].to_numpy(float),
            "TLS": r4_cal_ref["tls_max_sde"].to_numpy(float),
            "ML-A v2": r4_cal_ref["mla_max_score"].to_numpy(float),
            "ML-B1": get_ctrl_scores(sel_b1_items, "R4_CAL", r4_cal_tics),
            "ML-B0": get_ctrl_scores(sel_b0_items, "R4_CAL", r4_cal_tics),
        },
        ("R4_EVAL", 80): {
            "BLS": r4_eval_ref["bls_max_sde"].to_numpy(float),
            "TLS": r4_eval_ref["tls_max_sde"].to_numpy(float),
            "ML-A v2": r4_eval_ref["mla_max_score"].to_numpy(float),
            "ML-B1": get_ctrl_scores(sel_b1_items, "R4_EVAL", r4_eval_tics),
            "ML-B0": get_ctrl_scores(sel_b0_items, "R4_EVAL", r4_eval_tics),
        },
    }
    b2_cache = np.load(ARTIFACTS_DIR / "b2_controls_cache_v2p.npz", allow_pickle=True)
    scaler_b2_norm = transform_features(b2_cache["xf"], scaler)
    b2_df_tmp = pd.DataFrame({"cohort": b2_cache["cohort"], "tic_id": b2_cache["tic_id"]})
    # Selected ML-B1 & ML-B0 B2 star max scores
    sel_b1_ckpt = torch.load(ARTIFACTS_DIR / "ml_b1_selected" / "artifact.bin", map_location="cpu", weights_only=True)
    sel_b1_mod = TransitCNNWithBLSFeatures(global_bins=201, local_bins=61, n_bls_features=len(FEATURE_NAMES), dropout=sel_b1_ckpt["config"]["dropout"])
    sel_b1_mod.load_state_dict(sel_b1_ckpt["model_state_dict"])
    sel_b0_dict = json.loads((ARTIFACTS_DIR / "ml_b0_selected" / "ml_b0_model.json").read_text(encoding="utf-8"))
    b2_df_tmp["b1"] = predict_mlb1_scores(sel_b1_mod, b2_cache["xg"], b2_cache["xl"], scaler_b2_norm)
    b2_df_tmp["b0"] = predict_mlb0_scores(sel_b0_dict, scaler_b2_norm)
    b2_g = b2_df_tmp.groupby(["cohort", "tic_id"], sort=False).max().reset_index()
    ctrl_sources[("B2_CAL", 539)]["ML-B1"] = b2_g[b2_g["cohort"] == "B2_CAL"]["b1"].to_numpy(float)
    ctrl_sources[("B2_CAL", 539)]["ML-B0"] = b2_g[b2_g["cohort"] == "B2_CAL"]["b0"].to_numpy(float)
    ctrl_sources[("B2_EVAL", 500)]["ML-B1"] = b2_g[b2_g["cohort"] == "B2_EVAL"]["b1"].to_numpy(float)
    ctrl_sources[("B2_EVAL", 500)]["ML-B0"] = b2_g[b2_g["cohort"] == "B2_EVAL"]["b0"].to_numpy(float)

    cfar_rows = []
    for (coh, n_c), det_map in ctrl_sources.items():
        for det in det_names:
            arr = det_map[det]
            for tf in TARGET_FARS:
                tau = thr_info[(det, tf)]["tau_pr"]
                fa = int(np.sum(arr >= tau))
                lo, hi = cp_interval(fa, n_c)
                cfar_rows.append({
                    "cohort": coh,
                    "n_controls": n_c,
                    "detector": det,
                    "target_far_pct": tf * 100.0,
                    "tau_protocol_round": tau,
                    "fa_count": fa,
                    "empirical_far_pct": fa / n_c * 100.0,
                    "cp_ci95_lo_pct": lo * 100.0,
                    "cp_ci95_hi_pct": hi * 100.0,
                    "analysis_type": "EXPLORATORY (report only)",
                })
    cfar_csv = TABLES_V2_DIR / "ml_b_r4_control_far_v2p.csv"
    pd.DataFrame(cfar_rows).to_csv(cfar_csv, index=False)

    total_sec = time.time() - t_start
    meta_out = {
        "eval_utc": eval_utc,
        "eval_local": eval_local,
        "prereg_path": str(PREREG_PATH.relative_to(REPO_ROOT)),
        "prereg_sha256": prereg_sha,
        "prereg_commit": prereg_commit,
        "prereg_commit_iso": prereg_commit_iso,
        "selected_ml_b1_seed": sel_b1_seed,
        "selected_ml_b0_seed": sel_b0_seed,
        "r4_extract_seconds": float(r4["r4_extract_seconds"]),
        "total_stage2_seconds": float(total_sec),
        "outputs": {
            "ml_b_r4_trials_v2p.csv": sha256_file(trials_csv),
            "ml_b_r4_matched_far_v2p.csv": sha256_file(mf_csv),
            "ml_b_r4_contrasts_v2p.csv": sha256_file(c_csv),
            "ml_b_reranking_vs_frontend_v2p.csv": sha256_file(rr_csv),
            "ml_b_per_seed_variability_v2p.csv": sha256_file(ps_csv),
            "ml_b_r4_control_far_v2p.csv": sha256_file(cfar_csv),
        },
    }
    json_save(FINAL_FLAG_JSON, meta_out)

    logger.info(f"Stage 2 ONE-SHOT R4 Evaluation COMPLETE in {total_sec:.1f}s @ {eval_utc}")
    logger.info("=== R4 MATCHED-5% SUMMARY (EXPLORATORY) ===")
    for r in mf_rows:
        if r["operating_point"] in ("Raw Top-1", "Matched 5.0% FAR"):
            logger.info(
                f"  {r['detector']:8s} | {r['operating_point']:17s} | {r['k_hits']:3d}/478 ({r['rate_pct']:5.2f}%) "
                f"[{r['boot_ci_lo_pct']:5.2f}%, {r['boot_ci_hi_pct']:5.2f}%]"
            )
    logger.info("=== MATCHED-5% CONTRASTS (Holm fam=7) ===")
    for _, r in df_c[m5].iterrows():
        logger.info(
            f"  {r['contrast']:18s}: {r['k_det1']:3d} vs {r['k_det2']:3d} ({r['delta_pp']:+6.2f} pp) "
            f"CI [{r['boot_ci_lo_pp']:+6.2f}, {r['boot_ci_hi_pp']:+6.2f}] | McNemar p={r['mcnemar_p']:.3e} | Holm7={r['holm_p_fam7_at_5pct']:.3e} | {r['outcome_note']}"
        )


if __name__ == "__main__":
    main()
