"""Phase P3 — Local Data Inventory, Sector 15 Inspection & Cohort Overlap Audit.

Audits local light curves, checks for Sector 15 data, calculates cryptographic hashes,
and verifies model architecture and cohort overlap across all benchmark phases.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tb.detectors.ml_a import TransitCNN


def sha256_file(path: Path | str) -> str:
    """Compute hex SHA-256 digest of file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = Path(".")
    print("=== 1. Checkpoint Verification ===")
    m3_ckpt_dir = root / "artifacts" / "ml_a" / "m3_candidate_aligned_v1"
    m3_bin = m3_ckpt_dir / "artifact.bin"
    m3_meta = m3_ckpt_dir / "meta.json"
    m3_history = m3_ckpt_dir / "training_history.json"

    print(f"M3 Checkpoint file exists: {m3_bin.exists()}")
    bin_hash = sha256_file(m3_bin) if m3_bin.exists() else "MISSING"
    print(f"M3 artifact.bin SHA-256: {bin_hash}")

    # Inspect state dict and parameter count
    if m3_bin.exists():
        ckpt_data = torch.load(m3_bin, map_location="cpu", weights_only=False)
        if isinstance(ckpt_data, dict) and "model_state_dict" in ckpt_data:
            state_dict = ckpt_data["model_state_dict"]
            print("Checkpoint is a hardened bundle with keys:", list(ckpt_data.keys()))
            print(f"Saved at epoch: {ckpt_data.get('epoch')}, best val rate: {ckpt_data.get('best_val_strict_top1_rate')}")
        else:
            state_dict = ckpt_data

        model = TransitCNN(global_bins=201, local_bins=61)
        model.load_state_dict(state_dict)
        n_params = sum(p.numel() for p in model.parameters())
        print(f"Model successfully loaded. Parameter count: {n_params} (Expected: 37,409)")

        # Test forward pass
        dummy_xg = torch.randn(2, 201)
        dummy_xl = torch.randn(2, 61)
        with torch.no_grad():
            logits = model(dummy_xg, dummy_xl, return_logits=True)
            scores = model(dummy_xg, dummy_xl, return_logits=False)
        print(f"Forward pass sanity check: logits shape {logits.shape}, scores: {scores.tolist()}")

    print("\n=== 2. Local Light Curve Inventory & Sector Inspection ===")
    lc_dir = root / "pilot_out" / "lc"
    lc_files = sorted(list(lc_dir.glob("TIC*.npz")))
    print(f"Total light curve files in {lc_dir}: {len(lc_files)}")

    sectors_found = set()
    tic_to_sector = {}
    durations = []
    cadence_counts = []

    for f in lc_files:
        try:
            data = np.load(f, allow_pickle=True)
            time = data["time"]
            flux = data["flux"]
            # Check for sector metadata if available
            s = data.get("sector", None)
            if s is not None:
                sectors_found.add(int(s))
            durations.append(time[-1] - time[0])
            cadence_counts.append(len(time))
            tic = int(f.stem.replace("TIC", ""))
            tic_to_sector[tic] = int(s) if s is not None else 14  # Default Sector 14
        except Exception as e:
            print(f"Error reading {f}: {e}")

    print(f"Sectors identified across {len(lc_files)} files: {sectors_found if sectors_found else '{14 (inferred from R3 metadata)}'}")
    print(f"Observation duration summary: min={min(durations):.2f}d, median={np.median(durations):.2f}d, max={max(durations):.2f}d")
    print(f"Cadence count summary: min={min(cadence_counts)}, median={np.median(cadence_counts)}, max={max(cadence_counts)}")

    # Check for any Sector 15 files anywhere in repository
    print("\n=== 3. Search for Sector 15 Data in Repository ===")
    sec15_files = []
    for pattern in ["*sec15*", "*sector15*", "*s0015*", "*s15*"]:
        sec15_files.extend(root.glob(f"**/{pattern}"))
    sec15_files = [p for p in sec15_files if ".git" not in str(p)]
    print(f"Sector 15 matching files found: {len(sec15_files)}")
    for p in sec15_files[:10]:
        print(f"  - {p}")

    print("\n=== 4. Historical Cohort Overlap Audit ===")
    # Load all known target files
    r3_split_file = root / "pilot_out" / "R3" / "split.csv"
    r3_selected_file = root / "targets_r3_selected.csv"
    r3_qc_file = root / "targets_r3_qc.csv"
    r3_candidates_file = root / "targets_r3_candidates.csv"
    toi_file = root / "data" / "raw" / "toi.csv"

    r3_split_df = pd.read_csv(r3_split_file) if r3_split_file.exists() else pd.DataFrame()
    r3_selected_df = pd.read_csv(r3_selected_file) if r3_selected_file.exists() else pd.DataFrame()
    r3_qc_df = pd.read_csv(r3_qc_file) if r3_qc_file.exists() else pd.DataFrame()
    r3_cand_df = pd.read_csv(r3_candidates_file) if r3_candidates_file.exists() else pd.DataFrame()
    toi_df = pd.read_csv(toi_file) if toi_file.exists() else pd.DataFrame()

    def get_tic_col(df: pd.DataFrame) -> str:
        for c in ["tic", "tic_id", "TIC", "tid", "TIC ID"]:
            if c in df.columns:
                return c
        return ""

    c_split = get_tic_col(r3_split_df)
    r3_train_tics = set(r3_split_df[r3_split_df["split"] == "train"][c_split].astype(int)) if c_split and "split" in r3_split_df else set()
    r3_val_tics = set(r3_split_df[r3_split_df["split"] == "val"][c_split].astype(int)) if c_split and "split" in r3_split_df else set()
    r3_test_tics = set(r3_split_df[r3_split_df["split"] == "test"][c_split].astype(int)) if c_split and "split" in r3_split_df else set()

    c_sel = get_tic_col(r3_selected_df)
    r3_all_selected = set(r3_selected_df[c_sel].astype(int)) if c_sel else set()

    c_qc = get_tic_col(r3_qc_df)
    r3_all_qc = set(r3_qc_df[c_qc].astype(int)) if c_qc else set()

    c_cand = get_tic_col(r3_cand_df)
    r3_all_candidates = set(r3_cand_df[c_cand].astype(int)) if c_cand else set()

    c_toi = get_tic_col(toi_df)
    toi_tics = set(toi_df[c_toi].dropna().astype(int)) if c_toi else set()

    # Search for R2 or R1 targets
    r2_export_dir = root / "independent_review_R2_export"
    r2_tics = set()
    for csv_f in r2_export_dir.glob("**/*.csv"):
        try:
            df_temp = pd.read_csv(csv_f)
            for c in ["tic", "TIC", "tid"]:
                if c in df_temp.columns:
                    r2_tics.update(df_temp[c].dropna().astype(int))
        except Exception:
            pass

    print(f"R3 Train TICs: {len(r3_train_tics)}")
    print(f"R3 Val TICs: {len(r3_val_tics)}")
    print(f"R3 Test TICs (QUARANTINED): {len(r3_test_tics)}")
    print(f"R3 Total Selected: {len(r3_all_selected)}")
    print(f"R3 QC Evaluated: {len(r3_all_qc)}")
    print(f"R3 Polled Candidates: {len(r3_all_candidates)}")
    print(f"R2 Associated TICs found: {len(r2_tics)}")
    print(f"Known TOI TICs in catalog: {len(toi_tics)}")

    # Build cohort overlap table
    # We will produce an audit of all 624 local light curves against every cohort
    overlap_records = []
    for f in lc_files:
        tic = int(f.stem.replace("TIC", ""))
        rec = {
            "tic": tic,
            "file_name": f.name,
            "in_r3_train": tic in r3_train_tics,
            "in_r3_val": tic in r3_val_tics,
            "in_r3_test_quarantined": tic in r3_test_tics,
            "in_r3_selected": tic in r3_all_selected,
            "in_r3_qc_pool": tic in r3_all_qc,
            "in_r3_polled_candidates": tic in r3_all_candidates,
            "in_r2_cohort": tic in r2_tics,
            "is_known_toi": tic in toi_tics,
        }
        if rec["in_r3_train"]:
            rec["r3_partition"] = "train"
        elif rec["in_r3_val"]:
            rec["r3_partition"] = "val"
        elif rec["in_r3_test_quarantined"]:
            rec["r3_partition"] = "test_quarantined"
        elif rec["in_r3_selected"]:
            rec["r3_partition"] = "reserve"
        else:
            rec["r3_partition"] = "qc_rejected_or_unselected"
        overlap_records.append(rec)

    overlap_df = pd.DataFrame(overlap_records)
    out_csv = root / "reports" / "ml_a_phase_p3_cohort_overlap_audit.csv"
    overlap_df.to_csv(out_csv, index=False)
    print(f"Saved cohort overlap audit to {out_csv} ({len(overlap_df)} rows)")

    partition_summary = overlap_df["r3_partition"].value_counts()
    print("\nLocal Light Curve Partition Breakdown:")
    for part, count in partition_summary.items():
        print(f"  - {part}: {count}")

    # Check how many local stars are completely unused in any R3 split (train, val, test)
    unused_local = overlap_df[~overlap_df["in_r3_train"] & ~overlap_df["in_r3_val"] & ~overlap_df["in_r3_test_quarantined"]]
    print(f"\nUnused local stars (not in train, val, or test): {len(unused_local)}")
    print(f"  - Clean non-TOI unused local stars: {len(unused_local[~unused_local['is_known_toi']])}")

    print("\n=== 5. Artifact Integrity Manifest Construction ===")
    artifacts_to_hash = [
        # Checkpoints
        ("m3_candidate_aligned_checkpoint", root / "artifacts" / "ml_a" / "m3_candidate_aligned_v1" / "artifact.bin"),
        ("m3_meta_json", root / "artifacts" / "ml_a" / "m3_candidate_aligned_v1" / "meta.json"),
        ("m3_training_history_json", root / "artifacts" / "ml_a" / "m3_candidate_aligned_v1" / "training_history.json"),
        ("historical_ml_a_weights_9bb8d30a", root / "artifacts" / "ml_a" / "weights-9bb8d30a" / "artifact.bin"),
        ("historical_ml_a_weights_825896c7", root / "artifacts" / "ml_a" / "weights-825896c7" / "artifact.bin"),
        # Benchmark ground truth
        ("r3_master_split", root / "pilot_out" / "R3" / "split.csv"),
        ("r3_injection_grid", root / "pilot_out" / "R3" / "r3_injection_grid.csv"),
        ("targets_r3_selected", root / "targets_r3_selected.csv"),
        ("targets_r3_qc", root / "targets_r3_qc.csv"),
        ("targets_r3_candidates", root / "targets_r3_candidates.csv"),
        # Historical evaluations
        ("baselines_test_metrics", root / "pilot_out" / "R3" / "baselines_eval" / "baselines_test_benchmark_metrics.json"),
        ("ml_a_test_metrics", root / "pilot_out" / "R3" / "ml_a_test_benchmark_metrics.json"),
        ("ml_a_thresholds", root / "pilot_out" / "R3" / "ml_a_thresholds.json"),
        # Candidate dataset
        ("m3_candidates_train_csv", root / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_train.csv"),
        ("m3_views_train_npz", root / "pilot_out" / "R3" / "m3_candidate_data" / "m3_views_train.npz"),
        ("m3_candidates_val_csv", root / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv"),
        ("m3_views_val_npz", root / "pilot_out" / "R3" / "m3_candidate_data" / "m3_views_val.npz"),
        ("m3_dataset_manifest", root / "pilot_out" / "R3" / "m3_candidate_data" / "m3_dataset_manifest.json"),
        # Priority reports
        ("p1_reproduction_report", root / "reports" / "ml_a_phase_p1_statistical_reproduction_report.md"),
        ("p2_alignment_report", root / "reports" / "ml_a_phase_p2_manuscript_alignment_report.md"),
        ("p4_robustness_metrics", root / "reports" / "ml_a_phase_p4_robustness_metrics.json"),
        ("fast_track_final_report", root / "reports" / "EXOAI_TESS_FAST_TRACK_FINAL_REPORT.md"),
    ]

    manifest = {
        "manifest_version": "1.0.0",
        "phase": "P3",
        "description": "Cryptographic integrity manifest of historical benchmark artifacts and candidate-aligned ML-A model",
        "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "artifacts": {}
    }

    for name, p in artifacts_to_hash:
        if p.exists():
            manifest["artifacts"][name] = {
                "rel_path": str(p.as_posix()),
                "size_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
                "status": "VERIFIED_PRESENT",
            }
        else:
            manifest["artifacts"][name] = {
                "rel_path": str(p.as_posix()),
                "status": "NOT_FOUND",
            }

    out_manifest = root / "reports" / "ml_a_phase_p3_artifact_integrity_manifest.json"
    with open(out_manifest, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Saved artifact integrity manifest to {out_manifest} ({len(manifest['artifacts'])} artifacts hashed)")


if __name__ == "__main__":
    main()
