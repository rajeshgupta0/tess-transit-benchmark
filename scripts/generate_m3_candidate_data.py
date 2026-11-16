"""Candidate-Aligned Training & Validation Data Synthesis for ML-A (Phase M3).

Generates candidate-aligned training and validation datasets that reflect the actual
BLS-based inference pipeline:
1. Positive transits are folded on BLS-extracted candidate parameters, NOT exact ground truth.
2. Hard negatives (competing BLS peaks, harmonics/aliases, phase mismatches) are mined
   directly from the injected light curves.
3. Ordinary negatives (null distractors) are integrated from un-injected light curves.
4. Star-level grouped schemas prevent intra-star leakage between candidate ranks.
5. Strict quarantine gates ensure test-set light curves and injections are NEVER accessed.
"""
from __future__ import annotations

import os
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import argparse
import hashlib
import json
import logging
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from tb import injection, preprocess
from tb.detectors.ml_a import extract_bls_candidates, phase_fold_and_bin

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("m3_data_synthesis")

FROZEN_ALIASES: dict[str, float] = {
    "0.5x": 0.5,
    "2.0x": 2.0,
    "0.333x": 1.0 / 3.0,
    "3.0x": 3.0,
    "1.5x": 1.5,
    "0.667x": 2.0 / 3.0,
}


def sha256_file(path: str | Path) -> str:
    """Compute SHA-256 checksum of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def compute_phase_offset(t0_cand: float, t0_true: float, period_true: float) -> tuple[float, float]:
    """Compute relative phase offset in [-0.5, 0.5] and absolute offset in days."""
    diff = (t0_cand - t0_true) % period_true
    if diff > 0.5 * period_true:
        diff -= period_true
    phase_offset = diff / period_true
    return float(phase_offset), float(diff)


def classify_candidate(
    p_cand: float,
    t0_cand: float,
    dur_cand: float,
    p_true: float,
    t0_true: float,
    dur_true: float,
    tol_strict: float = 0.02,
    tol_alias: float = 0.02,
) -> dict:
    """Classify a BLS candidate against injection ground truth."""
    rel_p_err = abs(p_cand - p_true) / p_true
    strict_match_01 = rel_p_err <= 0.01
    strict_match_02 = rel_p_err <= tol_strict

    phase_offset, offset_days = compute_phase_offset(t0_cand, t0_true, p_true)
    # Transit must fall inside the local view window [-2*dur, +2*dur]
    transit_phase_half_win = max(2.0 * (dur_true / p_true), 0.05)
    phase_match = abs(phase_offset) <= transit_phase_half_win

    # Check period aliases
    matched_alias_name = None
    matched_alias_ratio = None
    for name, ratio in FROZEN_ALIASES.items():
        expected_p = ratio * p_true
        if abs(p_cand - expected_p) / expected_p <= tol_alias:
            matched_alias_name = name
            matched_alias_ratio = ratio
            break

    alias_match = matched_alias_name is not None

    # Assign category and labels
    if strict_match_02 and phase_match:
        category = "positive_strict"
        label = 1
        alias_label = 1
    elif strict_match_02 and not phase_match:
        category = "hard_negative_phase_mismatch"
        label = 0
        alias_label = 0
    elif alias_match:
        category = f"hard_negative_alias_{matched_alias_name}"
        label = 0
        alias_label = 1  # Considered a valid detection under alias-aware evaluation
    else:
        category = "hard_negative_competing"
        label = 0
        alias_label = 0

    return {
        "period_error_rel": float(rel_p_err),
        "phase_offset": float(phase_offset),
        "epoch_offset_days": float(offset_days),
        "strict_match_01": bool(strict_match_01),
        "strict_match_02": bool(strict_match_02),
        "phase_match": bool(phase_match),
        "alias_match": bool(alias_match),
        "matched_alias_name": matched_alias_name,
        "matched_alias_ratio": float(matched_alias_ratio) if matched_alias_ratio else None,
        "category": category,
        "label": int(label),
        "alias_label": int(alias_label),
    }


def process_single_injection(args: tuple) -> dict:
    """Worker task: Inject transit, detrend, run BLS, classify candidates, and extract views."""
    (
        row_dict,
        lc_dir_str,
        window_days,
        n_candidates,
        global_bins,
        local_bins,
    ) = args

    tic = int(row_dict["tic"])
    split = str(row_dict["split"])
    trial_idx = int(row_dict["trial_idx"])
    p_true = float(row_dict["true_period"])
    t0_true = float(row_dict["t0"])
    dur_true = float(row_dict["duration"])
    target_s_r = float(row_dict["target_s_r"])
    target_depth = float(row_dict.get("target_depth", 0.0))

    lc_path = Path(lc_dir_str) / f"TIC{tic}.npz"
    if not lc_path.exists():
        return {
            "success": False,
            "tic": tic,
            "trial_idx": trial_idx,
            "error": f"Light curve missing: {lc_path}",
            "candidates": [],
            "accounting": {},
        }

    try:
        data = np.load(lc_path, allow_pickle=True)
        time_raw = np.asarray(data["time"], dtype=float)
        flux_raw = np.asarray(data["flux"], dtype=float)

        # 1. Inject synthetic transit using authentic BATMAN model
        inj_params = {
            "P": p_true,
            "t0": t0_true,
            "b": float(row_dict["b"]),
            "k": float(row_dict["k"]),
            "a_rs": float(row_dict["a_rs"]),
        }
        limb_dark = [float(row_dict["u1"]), float(row_dict["u2"])]
        inj_flux, _ = injection.inject(time_raw, flux_raw, inj_params, limb_dark)

        # 2. Clean and detrend
        t_clean, f_clean = preprocess.clean(time_raw, inj_flux, upper_clip_sigma=5.0)
        detrend_cfg = {"detrend": {"method": "biweight", "window_days": window_days}}
        t_det, f_det, _ = preprocess.detrend(t_clean, f_clean, detrend_cfg)

        if len(t_det) < 1000:
            return {
                "success": False,
                "tic": tic,
                "trial_idx": trial_idx,
                "error": f"Insufficient points after detrend: {len(t_det)}",
                "candidates": [],
                "accounting": {},
            }

        # 3. Extract top BLS candidates using inference configuration
        candidates = extract_bls_candidates(
            t_det,
            f_det,
            n_candidates=n_candidates,
            period_min=0.5,
            period_max=13.0,
            durations=[0.04, 0.08, 0.12, 0.2],
        )

        cand_records = []
        has_strict_match = False
        has_alias_match = False
        strict_ranks = []
        alias_ranks = []

        for rank_idx, cand in enumerate(candidates):
            p_c = float(cand["period"])
            t0_c = float(cand["t0"])
            dur_c = float(cand["duration"])
            power_c = float(cand["power"])

            classification = classify_candidate(
                p_cand=p_c,
                t0_cand=t0_c,
                dur_cand=dur_c,
                p_true=p_true,
                t0_true=t0_true,
                dur_true=dur_true,
            )

            if classification["strict_match_02"] and classification["phase_match"]:
                has_strict_match = True
                strict_ranks.append(rank_idx + 1)
            if classification["alias_match"]:
                has_alias_match = True
                alias_ranks.append(rank_idx + 1)

            # Extract folded views using BLS candidate parameters
            g_view, l_view = phase_fold_and_bin(
                t_det,
                f_det,
                period=p_c,
                t0=t0_c,
                duration=dur_c,
                global_bins=global_bins,
                local_bins=local_bins,
            )

            cand_records.append(
                {
                    "tic": tic,
                    "split": split,
                    "trial_idx": trial_idx,
                    "candidate_rank": rank_idx + 1,
                    "period": p_c,
                    "t0": t0_c,
                    "duration": dur_c,
                    "bls_power": power_c,
                    "true_period": p_true,
                    "true_t0": t0_true,
                    "true_duration": dur_true,
                    "target_s_r": target_s_r,
                    "target_depth": target_depth,
                    "g_view": g_view,
                    "l_view": l_view,
                    **classification,
                }
            )

        # Injection-level accounting record
        accounting = {
            "tic": tic,
            "split": split,
            "trial_idx": trial_idx,
            "true_period": p_true,
            "target_s_r": target_s_r,
            "n_candidates_extracted": len(candidates),
            "recovered_strict_top5": has_strict_match,
            "recovered_alias_top5": has_alias_match,
            "best_strict_rank": strict_ranks[0] if strict_ranks else None,
            "best_alias_rank": alias_ranks[0] if alias_ranks else None,
            "top1_period": float(candidates[0]["period"]) if candidates else None,
            "top1_power": float(candidates[0]["power"]) if candidates else None,
        }

        return {
            "success": True,
            "tic": tic,
            "trial_idx": trial_idx,
            "error": None,
            "candidates": cand_records,
            "accounting": accounting,
        }

    except Exception as e:
        return {
            "success": False,
            "tic": tic,
            "trial_idx": trial_idx,
            "error": str(e),
            "candidates": [],
            "accounting": {},
        }


def process_single_null_star(args: tuple) -> list[dict]:
    """Worker task: Detrend un-injected star and extract folded views for cached candidates."""
    (
        tic,
        cand_rows,
        lc_dir_str,
        split_name,
        window_days,
        global_bins,
        local_bins,
    ) = args

    lc_path = Path(lc_dir_str) / f"TIC{tic}.npz"
    if not lc_path.exists():
        return []

    try:
        data = np.load(lc_path, allow_pickle=True)
        t_raw = np.asarray(data["time"], dtype=float)
        f_raw = np.asarray(data["flux"], dtype=float)

        t_clean, f_clean = preprocess.clean(t_raw, f_raw, upper_clip_sigma=5.0)
        detrend_cfg = {"detrend": {"method": "biweight", "window_days": window_days}}
        t_det, f_det, _ = preprocess.detrend(t_clean, f_clean, detrend_cfg)

        records = []
        for row in cand_rows:
            p_c = float(row["period"])
            t0_c = float(row["t0"])
            dur_c = float(row["duration"])
            power_c = float(row.get("bls_power", row.get("power", 0.0)))

            g, l = phase_fold_and_bin(
                t_det,
                f_det,
                period=p_c,
                t0=t0_c,
                duration=dur_c,
                global_bins=global_bins,
                local_bins=local_bins,
            )

            records.append(
                {
                    "tic": tic,
                    "split": split_name,
                    "trial_idx": -1,  # Distractor from un-injected star
                    "candidate_rank": int(row.get("candidate_idx", 0)) + 1,
                    "period": p_c,
                    "t0": t0_c,
                    "duration": dur_c,
                    "bls_power": power_c,
                    "true_period": None,
                    "true_t0": None,
                    "true_duration": None,
                    "target_s_r": None,
                    "target_depth": None,
                    "period_error_rel": None,
                    "phase_offset": None,
                    "epoch_offset_days": None,
                    "strict_match_01": False,
                    "strict_match_02": False,
                    "phase_match": False,
                    "alias_match": False,
                    "matched_alias_name": None,
                    "matched_alias_ratio": None,
                    "category": "null_distractor",
                    "label": 0,
                    "alias_label": 0,
                    "g_view": g,
                    "l_view": l,
                }
            )
        return records
    except Exception:
        return []


def load_null_distractors(
    null_cache_path: Path,
    lc_dir: Path,
    split_name: str,
    target_tics: set[int],
    window_days: float = 0.5,
    global_bins: int = 201,
    local_bins: int = 61,
    max_workers: int = 10,
    limit_stars: int | None = None,
) -> tuple[list[dict], list[np.ndarray], list[np.ndarray]]:
    """Load un-injected null candidate distractors in parallel and extract folded views."""
    logger.info(f"Loading null candidate distractors from {null_cache_path} for split={split_name}...")
    df = pd.read_csv(null_cache_path)
    df = df[df["tic"].isin(target_tics)]
    if limit_stars is not None:
        selected_tics = sorted(df["tic"].unique())[:limit_stars]
        df = df[df["tic"].isin(selected_tics)]
    logger.info(f"Found {len(df)} null candidates across {df['tic'].nunique()} {split_name} stars.")

    star_tasks = []
    for tic, group in df.groupby("tic"):
        cand_rows = group.to_dict(orient="records")
        star_tasks.append(
            (
                int(tic),
                cand_rows,
                str(lc_dir),
                split_name,
                window_days,
                global_bins,
                local_bins,
            )
        )

    cand_records = []
    g_views = []
    l_views = []

    total_null_stars = len(star_tasks)
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        for idx, records in enumerate(executor.map(process_single_null_star, star_tasks), 1):
            if idx % 50 == 0 or idx == total_null_stars:
                logger.info(f"[NULL-DISTRACTORS] Processed {idx}/{total_null_stars} stars ({(idx/total_null_stars)*100:.1f}%)...")
            for r in records:
                g = r.pop("g_view")
                l = r.pop("l_view")
                g_views.append(g)
                l_views.append(l)
                cand_records.append(r)

    return cand_records, g_views, l_views


def generate_candidate_dataset(
    split_path: Path,
    injection_grid_path: Path,
    lc_dir: Path,
    null_cache_path: Path | None,
    output_dir: Path,
    partitions: list[str] = ["train", "val"],
    window_days: float = 0.5,
    n_candidates: int = 5,
    global_bins: int = 201,
    local_bins: int = 61,
    max_workers: int = 10,
    limit_injections: int | None = None,
) -> dict:
    """Execute complete candidate-aligned dataset generation for authorized partitions."""
    start_time = time.time()
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Authoritative Split Partition and Strict Quarantine Check
    split_df = pd.read_csv(split_path)
    train_tics = set(split_df[split_df["split"] == "train"]["tic_id"].astype(int))
    val_tics = set(split_df[split_df["split"] == "val"]["tic_id"].astype(int))
    test_tics = set(split_df[split_df["split"] == "test"]["tic_id"].astype(int))

    assert train_tics.isdisjoint(val_tics), "CRITICAL: Train and Val splits overlap!"
    assert train_tics.isdisjoint(test_tics), "CRITICAL: Train and Test splits overlap!"
    assert val_tics.isdisjoint(test_tics), "CRITICAL: Val and Test splits overlap!"
    assert len(test_tics) == 80, f"Expected 80 test stars, found {len(test_tics)}"

    logger.info(f"Split partition verified: {len(train_tics)} train stars, {len(val_tics)} val stars, {len(test_tics)} quarantined test stars.")

    grid_df = pd.read_csv(injection_grid_path)
    # Exclude test partition completely
    grid_df = grid_df[grid_df["split"] != "test"]

    dataset_summary: dict = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "partitions": {},
        "config": {
            "window_days": window_days,
            "n_candidates": n_candidates,
            "global_bins": global_bins,
            "local_bins": local_bins,
            "aliases": FROZEN_ALIASES,
        },
    }

    manifest_entries: dict[str, dict] = {}

    for part in partitions:
        if part not in ("train", "val"):
            raise ValueError(f"Unauthorized partition: {part}. Only 'train' and 'val' permitted.")

        logger.info(f"\n=======================================================")
        logger.info(f"Processing Partition: {part.upper()}")
        logger.info(f"=======================================================")

        target_tics = train_tics if part == "train" else val_tics
        part_grid = grid_df[grid_df["split"] == part]
        if limit_injections:
            part_grid = part_grid.head(limit_injections)
            logger.info(f"Limiting injections to {limit_injections} for {part} (test/smoke mode)")

        logger.info(f"Partition {part}: {len(part_grid)} injections across {part_grid['tic'].nunique()} stars.")

        # Prepare worker tasks
        tasks = [
            (
                row.to_dict(),
                str(lc_dir),
                window_days,
                n_candidates,
                global_bins,
                local_bins,
            )
            for _, row in part_grid.iterrows()
        ]

        logger.info(f"Running candidate extraction in parallel across {max_workers} worker processes...")
        injection_candidates = []
        accounting_records = []
        g_views_inj = []
        l_views_inj = []
        failed_count = 0

        total_inj_tasks = len(tasks)
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            for idx, result in enumerate(executor.map(process_single_injection, tasks), 1):
                if idx % 50 == 0 or idx == total_inj_tasks:
                    logger.info(f"[{part.upper()}] Processed {idx}/{total_inj_tasks} injections ({(idx/total_inj_tasks)*100:.1f}%)...")
                if result["success"]:
                    accounting_records.append(result["accounting"])
                    for cand in result["candidates"]:
                        g = cand.pop("g_view")
                        l = cand.pop("l_view")
                        g_views_inj.append(g)
                        l_views_inj.append(l)
                        injection_candidates.append(cand)
                else:
                    failed_count += 1
                    logger.warning(f"Failed injection TIC {result['tic']} trial {result['trial_idx']}: {result['error']}")

        logger.info(f"Completed BLS extraction for {part}: {len(accounting_records)} successful injections, {failed_count} failures.")
        logger.info(f"Generated {len(injection_candidates)} injected candidate records.")

        # Load null distractors for this partition
        null_candidates = []
        g_views_null = []
        l_views_null = []
        if null_cache_path and Path(null_cache_path).exists() and part == "train":
            null_candidates, g_views_null, l_views_null = load_null_distractors(
                null_cache_path=null_cache_path,
                lc_dir=lc_dir,
                split_name=part,
                target_tics=target_tics,
                window_days=window_days,
                global_bins=global_bins,
                local_bins=local_bins,
                max_workers=max_workers,
                limit_stars=len(part_grid) if limit_injections else None,
            )
        elif part == "val":
            # For validation, if we don't have a separate null cache, un-injected validation null stars
            # can be processed on-the-fly or skipped if only injection ranking is targeted.
            logger.info("Validation partition: processing injection candidates.")

        # Combine candidates
        all_candidates = injection_candidates + null_candidates
        all_g_views = np.array(g_views_inj + g_views_null, dtype=np.float32)
        all_l_views = np.array(l_views_inj + l_views_null, dtype=np.float32)

        # Add index pointers to array views
        for i, cand in enumerate(all_candidates):
            cand["view_idx"] = i
            cand["cand_uid"] = f"{cand['split']}_{cand['tic']}_{cand['trial_idx']}_rank{cand['candidate_rank']}"

        # Convert to DataFrame
        cand_df = pd.DataFrame(all_candidates)
        acc_df = pd.DataFrame(accounting_records)

        # Save files
        csv_file = out_path / f"m3_candidates_{part}.csv"
        npz_file = out_path / f"m3_views_{part}.npz"
        acc_file = out_path / f"m3_injection_accounting_{part}.csv"

        cand_df.to_csv(csv_file, index=False)
        np.savez_compressed(npz_file, xg=all_g_views, xl=all_l_views)
        acc_df.to_csv(acc_file, index=False)

        manifest_entries[csv_file.name] = {
            "path": str(csv_file),
            "sha256": sha256_file(csv_file),
            "size_bytes": csv_file.stat().st_size,
            "rows": len(cand_df),
        }
        manifest_entries[npz_file.name] = {
            "path": str(npz_file),
            "sha256": sha256_file(npz_file),
            "size_bytes": npz_file.stat().st_size,
            "views_count": len(all_g_views),
        }
        manifest_entries[acc_file.name] = {
            "path": str(acc_file),
            "sha256": sha256_file(acc_file),
            "size_bytes": acc_file.stat().st_size,
            "injections_processed": len(acc_df),
        }

        # Statistical summary for partition
        cat_counts = cand_df["category"].value_counts().to_dict()
        label_counts = cand_df["label"].value_counts().to_dict()
        strict_recovered = int(acc_df["recovered_strict_top5"].sum()) if not acc_df.empty else 0
        alias_recovered = int(acc_df["recovered_alias_top5"].sum()) if not acc_df.empty else 0
        total_inj = len(acc_df)
        unrecovered = total_inj - strict_recovered

        part_summary = {
            "injections_total": total_inj,
            "injections_recovered_strict_top5": strict_recovered,
            "injections_recovered_alias_top5": alias_recovered,
            "injections_unrecovered_strict": unrecovered,
            "bls_pool_sensitivity_strict": float(strict_recovered / total_inj) if total_inj > 0 else 0.0,
            "bls_pool_sensitivity_alias": float(alias_recovered / total_inj) if total_inj > 0 else 0.0,
            "total_candidates": len(cand_df),
            "category_distribution": cat_counts,
            "label_distribution": {int(k): int(v) for k, v in label_counts.items()},
            "unique_tics": int(cand_df["tic"].nunique()),
        }
        dataset_summary["partitions"][part] = part_summary

        logger.info(f"\n--- Summary for Partition {part} ---")
        logger.info(f"Total Injections: {total_inj}")
        logger.info(f"Strict Recovered in Top-5: {strict_recovered} ({part_summary['bls_pool_sensitivity_strict']*100:.2f}%)")
        logger.info(f"Alias Recovered in Top-5: {alias_recovered} ({part_summary['bls_pool_sensitivity_alias']*100:.2f}%)")
        logger.info(f"Total Candidates: {len(cand_df)}")
        logger.info(f"Category Breakdown: {cat_counts}")

    # Write Manifest and Summary JSONs
    elapsed_sec = time.time() - start_time
    dataset_summary["elapsed_seconds"] = float(elapsed_sec)

    summary_file = out_path / "m3_generation_summary.json"
    manifest_file = out_path / "m3_dataset_manifest.json"

    with open(summary_file, "w") as f:
        json.dump(dataset_summary, f, indent=2)

    with open(manifest_file, "w") as f:
        json.dump({
            "manifest_version": "m3_candidate_data_v1",
            "created_utc": dataset_summary["timestamp_utc"],
            "files": manifest_entries,
        }, f, indent=2)

    logger.info(f"\nSaved M3 Candidate Dataset Summary to {summary_file}")
    logger.info(f"Saved M3 Dataset Manifest to {manifest_file}")
    logger.info(f"All processing completed in {elapsed_sec:.1f} seconds.")

    return dataset_summary


def main():
    parser = argparse.ArgumentParser(description="EXOAI-TESS Phase M3 Candidate-Aligned Data Synthesis")
    parser.add_argument("--split", type=Path, default=Path("targets_r3_split.csv"), help="Path to split CSV")
    parser.add_argument("--injection-grid", type=Path, default=Path("pilot_out/R3/r3_injection_grid.csv"), help="Path to injection grid")
    parser.add_argument("--lc-dir", type=Path, default=Path("pilot_out/lc"), help="Path to light curve directory")
    parser.add_argument("--null-cache", type=Path, default=Path("pilot_out/R3/train_negative_candidates_v2.csv"), help="Path to null candidate cache")
    parser.add_argument("--output-dir", type=Path, default=Path("pilot_out/R3/m3_candidate_data"), help="Output directory")
    parser.add_argument("--partitions", nargs="+", default=["train", "val"], help="Partitions to process ('train', 'val')")
    parser.add_argument("--window-days", type=float, default=0.5, help="Biweight detrending window in days")
    parser.add_argument("--n-candidates", type=int, default=5, help="Number of BLS candidates to extract per light curve")
    parser.add_argument("--max-workers", type=int, default=10, help="Number of parallel worker processes")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of injections for smoke testing")
    args = parser.parse_args()

    generate_candidate_dataset(
        split_path=args.split,
        injection_grid_path=args.injection_grid,
        lc_dir=args.lc_dir,
        null_cache_path=args.null_cache,
        output_dir=args.output_dir,
        partitions=args.partitions,
        window_days=args.window_days,
        n_candidates=args.n_candidates,
        max_workers=args.max_workers,
        limit_injections=args.limit,
    )


if __name__ == "__main__":
    main()
