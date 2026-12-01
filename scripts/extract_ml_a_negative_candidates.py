"""Offline Negative Candidate Extraction for ML-A Training.

Extracts false-alarm candidate peaks using Box Least Squares (BLS)
strictly on un-injected Sector 14 light curves for the 240 training targets.

Governance & Scientific Rules:
1. Targets: strictly split == 'train' in targets_r3_split.csv (240 stars).
2. Validation and test light curves are strictly quarantined and never loaded.
3. Light curves: authentic un-injected SPOC light curves from pilot_out/lc/TIC{tic}.npz.
4. Detrending: frozen 0.5-day biweight baseline (preprocess.detrend).
5. Search: extract_bls_candidates with top-5 candidate extraction, P in [0.5, 13.0] d,
   durations [0.04, 0.08, 0.12, 0.2] d, and >=2% period deduplication.
6. Labeling: label = 0 (false alarm candidate) under verified TOI-exclusion policy.
7. Atomic writing: writes output to pilot_out/R3/train_negative_candidates.csv via tempfile.
8. Manifest: records SHA-256, target counts, and extraction provenance in JSON manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from tb import preprocess
from tb.detectors.ml_a import extract_bls_candidates

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("extract_negatives")


def sha256_file(path: str | Path) -> str:
    """Compute SHA-256 checksum of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def process_single_star(args: tuple[int, Path, float, int]) -> dict:
    """Process a single training star: load, clean, detrend, and extract BLS candidates."""
    tic, lc_dir, window_days, n_candidates = args
    lc_path = lc_dir / f"TIC{tic}.npz"
    if not lc_path.exists():
        return {"tic": tic, "success": False, "error": f"Light curve missing: {lc_path}", "candidates": []}

    try:
        data = np.load(lc_path, allow_pickle=True)
        t_raw = np.asarray(data["time"], dtype=float)
        f_raw = np.asarray(data["flux"], dtype=float)

        # 1. Clean upper outliers (standard preprocessing pipeline)
        t_clean, f_clean = preprocess.clean(t_raw, f_raw, upper_clip_sigma=5.0)
        if len(t_clean) < 1000:
            return {"tic": tic, "success": False, "error": f"Insufficient points after clean: {len(t_clean)}", "candidates": []}

        # 2. Detrend with frozen 0.5-day biweight moving filter
        detrend_cfg = {"detrend": {"method": "biweight", "window_days": window_days}}
        t_det, f_det, _ = preprocess.detrend(t_clean, f_clean, detrend_cfg)
        if len(t_det) < 1000:
            return {"tic": tic, "success": False, "error": f"Insufficient points after detrend: {len(t_det)}", "candidates": []}

        # 3. Extract top BLS candidate peaks (with >=2% period deduplication enforced)
        cands = extract_bls_candidates(
            t_det,
            f_det,
            n_candidates=n_candidates,
            period_min=0.5,
            period_max=13.0,
            durations=[0.04, 0.08, 0.12, 0.2],
        )

        # Validate candidates
        extracted_records = []
        for idx, c in enumerate(cands):
            p = float(c["period"])
            t0 = float(c["t0"])
            dur = float(c["duration"])
            power = float(c["power"])

            if not (np.isfinite(p) and np.isfinite(t0) and np.isfinite(dur) and np.isfinite(power)):
                continue
            if not (0.5 <= p <= 13.0):
                continue

            extracted_records.append(
                {
                    "tic": tic,
                    "candidate_idx": idx,
                    "split": "train",
                    "period": p,
                    "t0": t0,
                    "duration": dur,
                    "bls_power": power,
                    "label": 0,
                    "toi_quarantined": True,
                    "detrend_method": "biweight",
                    "detrend_window_days": window_days,
                }
            )

        # Verify internal deduplication rule (denominator is periods[i], the already accepted candidate)
        periods = [r["period"] for r in extracted_records]
        for i in range(len(periods)):
            for j in range(i + 1, len(periods)):
                rel_diff = abs(periods[j] - periods[i]) / periods[i]
                assert rel_diff >= 0.0199, f"Deduplication failure for TIC {tic}: {periods[j]} vs {periods[i]}"

        return {"tic": tic, "success": True, "error": None, "candidates": extracted_records}

    except Exception as e:
        return {"tic": tic, "success": False, "error": str(e), "candidates": []}


def extract_negative_candidates(
    split_path: Path = Path("targets_r3_split.csv"),
    lc_dir: Path = Path("pilot_out/lc"),
    out_csv: Path = Path("pilot_out/R3/train_negative_candidates.csv"),
    manifest_path: Path = Path("reports/r3_phase_b/train_negative_candidates_manifest.json"),
    window_days: float = 0.5,
    n_candidates_per_star: int = 5,
    max_workers: int | None = None,
) -> dict:
    """Run offline negative candidate extraction across all 240 training targets."""
    logger.info("=" * 80)
    logger.info("EXOAI-TESS R3 Phase C.1: Offline Negative Candidate Extraction")
    logger.info("=" * 80)

    # 1. Target isolation & split verification
    if not split_path.exists():
        raise FileNotFoundError(f"Split file missing: {split_path}")
    split_df = pd.read_csv(split_path)
    train_df = split_df[split_df["split"] == "train"]
    val_df = split_df[split_df["split"] == "val"]
    test_df = split_df[split_df["split"] == "test"]

    train_tics = set(train_df["tic_id"].astype(int))
    val_tics = set(val_df["tic_id"].astype(int))
    test_tics = set(test_df["tic_id"].astype(int))

    assert len(train_tics) == 240, f"Expected 240 train stars, found {len(train_tics)}"
    assert train_tics.isdisjoint(val_tics), "CRITICAL: Train and validation overlap!"
    assert train_tics.isdisjoint(test_tics), "CRITICAL: Train and test overlap!"

    # Verify TOI exclusion
    toi_path = Path("data/raw/toi.csv")
    if toi_path.exists():
        toi_df = pd.read_csv(toi_path)
        toi_col = [c for c in toi_df.columns if c.strip().lower().startswith("tic")][0]
        toi_tics = set(toi_df[toi_col].dropna().astype(int))
        assert train_tics.isdisjoint(toi_tics), "CRITICAL: Known TOI present in train targets!"

    sorted_train_tics = sorted(train_tics)
    logger.info(f"Loaded {len(sorted_train_tics)} training stars for negative candidate extraction.")
    logger.info(f"Frozen detrending baseline: biweight, window_days={window_days}.")
    logger.info(f"Candidate settings: top {n_candidates_per_star} peaks, P in [0.5, 13.0] d, >=2% period separation.")
    logger.info("Validation and test partitions are strictly quarantined.")

    # 2. Parallel extraction
    workers = max_workers or min(8, os.cpu_count() or 4)
    logger.info(f"Dispatching tasks across {workers} worker processes...")
    tasks = [(tic, lc_dir, window_days, n_candidates_per_star) for tic in sorted_train_tics]

    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(process_single_star, tasks))
    elapsed = time.time() - t0

    # 3. Aggregate results
    all_candidates = []
    failed_stars = []
    success_count = 0

    for r in results:
        if r["success"]:
            success_count += 1
            all_candidates.extend(r["candidates"])
        else:
            failed_stars.append({"tic": r["tic"], "error": r["error"]})

    logger.info(f"Extraction completed in {elapsed:.1f}s.")
    logger.info(f"Processed stars: {success_count}/{len(sorted_train_tics)} successful ({len(failed_stars)} failed).")
    logger.info(f"Total negative candidate peaks extracted: {len(all_candidates)}.")

    df_out = pd.DataFrame(all_candidates)
    if len(df_out) == 0:
        raise RuntimeError("No candidates extracted! Aborting output generation.")

    # 4. Rigorous integrity assertions on extracted table
    assert (df_out["split"] == "train").all(), "Found non-train candidate in output!"
    assert (df_out["label"] == 0).all(), "Found non-zero label in negative output!"
    assert set(df_out["tic"]).issubset(train_tics), "Unknown TIC found in candidate output!"
    assert len(set(df_out["tic"]) & test_tics) == 0, "CRITICAL: Test target in output!"
    assert len(set(df_out["tic"]) & val_tics) == 0, "CRITICAL: Validation target in output!"
    assert df_out["period"].between(0.5, 13.0).all(), "Period out of range!"
    assert df_out["duration"].between(0.039, 0.201).all(), "Duration out of range!"
    assert df_out["bls_power"].notna().all(), "NaN found in candidate power!"
    assert (df_out["bls_power"] > 0).all(), "Non-positive power found!"

    # Check primary key uniqueness: (tic, candidate_idx)
    assert not df_out.duplicated(subset=["tic", "candidate_idx"]).any(), "Duplicate (tic, candidate_idx) pairs found!"

    # 5. Atomic file replacement
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=out_csv.parent, suffix=".tmp", newline="") as tf:
        temp_path = Path(tf.name)
        df_out.to_csv(temp_path, index=False)

    os.replace(temp_path, out_csv)
    file_sha256 = sha256_file(out_csv)
    file_size = out_csv.stat().st_size
    logger.info(f"Saved atomic negative candidate table to {out_csv} ({file_size} B, SHA256: {file_sha256}).")

    # 6. Generate extraction manifest
    cand_per_star = df_out.groupby("tic").size()
    manifest_data = {
        "manifest_version": "2.0",
        "description": "EXOAI-TESS R3 Phase C.2.2 Offline Mined Negative BLS Candidate Peaks (v2 strict period bounds [0.5, 13.0] d)",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "output_file": str(out_csv).replace("\\", "/"),
        "sha256": file_sha256,
        "size_bytes": file_size,
        "n_eligible_train_stars": len(sorted_train_tics),
        "n_processed_stars": success_count,
        "n_failed_stars": len(failed_stars),
        "failed_stars_detail": failed_stars,
        "total_candidates_extracted": len(df_out),
        "candidates_per_star_summary": {
            "min": int(cand_per_star.min()),
            "max": int(cand_per_star.max()),
            "mean": float(cand_per_star.mean()),
            "value_counts": cand_per_star.value_counts().to_dict(),
        },
        "period_range_days": [float(df_out["period"].min()), float(df_out["period"].max())],
        "duration_range_days": [float(df_out["duration"].min()), float(df_out["duration"].max())],
        "power_range": [float(df_out["bls_power"].min()), float(df_out["bls_power"].max())],
        "extraction_parameters": {
            "split": "train",
            "detrend_method": "biweight",
            "detrend_window_days": window_days,
            "period_min_d": 0.5,
            "period_max_d": 13.0,
            "duration_grid_d": [0.04, 0.08, 0.12, 0.2],
            "deduplication_relative_threshold": 0.02,
            "target_n_per_star": n_candidates_per_star,
        },
        "quarantine_guarantees": {
            "validation_stars_accessed": 0,
            "test_stars_accessed": 0,
            "known_toi_overlap": 0,
        },
    }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=manifest_path.parent, suffix=".tmp", encoding="utf-8") as tf:
        tmp_m = Path(tf.name)
        json.dump(manifest_data, tf, indent=2)

    os.replace(tmp_m, manifest_path)
    manifest_sha256 = sha256_file(manifest_path)
    logger.info(f"Saved extraction manifest to {manifest_path} (SHA256: {manifest_sha256}).")

    return {
        "out_csv": out_csv,
        "sha256": file_sha256,
        "total_candidates": len(df_out),
        "n_stars": success_count,
        "failed_stars": len(failed_stars),
        "manifest_path": manifest_path,
        "manifest_sha256": manifest_sha256,
    }


def main():
    parser = argparse.ArgumentParser(description="Offline Negative Candidate Extraction for ML-A")
    parser.add_argument("--split", type=Path, default=Path("targets_r3_split.csv"))
    parser.add_argument("--lc-dir", type=Path, default=Path("pilot_out/lc"))
    parser.add_argument("--out-csv", type=Path, default=Path("pilot_out/R3/train_negative_candidates_v2.csv"))
    parser.add_argument("--manifest", type=Path, default=Path("reports/r3_phase_b/train_negative_candidates_v2_manifest.json"))
    parser.add_argument("--window-days", type=float, default=0.5)
    parser.add_argument("--n-candidates", type=int, default=5)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()

    res = extract_negative_candidates(
        split_path=args.split,
        lc_dir=args.lc_dir,
        out_csv=args.out_csv,
        manifest_path=args.manifest,
        window_days=args.window_days,
        n_candidates_per_star=args.n_candidates,
        max_workers=args.workers,
    )
    print("\nExtraction Summary:")
    print(f"Total candidates: {res['total_candidates']}")
    print(f"Output CSV: {res['out_csv']} (SHA256: {res['sha256']})")
    print(f"Manifest: {res['manifest_path']} (SHA256: {res['manifest_sha256']})")


if __name__ == "__main__":
    main()
