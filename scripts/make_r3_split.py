"""
Generate deterministic target-disjoint 60/20/20 split for R3 (240 train, 80 val, 80 test).
Frozen Seed: 20261026
"""

import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from tb.splits import make_split, assert_disjoint

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def main():
    selected_path = Path("targets_r3_selected.csv")
    if not selected_path.exists():
        raise FileNotFoundError(f"{selected_path} does not exist.")

    selected_df = pd.read_csv(selected_path)
    print(f"Loaded {len(selected_df)} stars from {selected_path}")
    assert len(selected_df) == 400, f"Expected 400 stars, found {len(selected_df)}"
    tic_col = "tic" if "tic" in selected_df.columns else "tic_id"
    assert selected_df[tic_col].nunique() == 400, "Duplicate TIC IDs found in selected targets."
    selected_df["tic_id"] = selected_df[tic_col].astype(int)

    # Pre-registered frozen seed
    seed = 20261026
    sizes = {"train": 240, "val": 80, "test": 80}

    # Generate split using official repository module
    split_df = make_split(selected_df["tic_id"].tolist(), sizes, seed=seed)
    assert_disjoint(split_df)
    assert len(split_df) == 400
    counts = split_df["split"].value_counts().to_dict()
    assert counts == {"train": 240, "val": 80, "test": 80}, f"Unexpected split counts: {counts}"

    # Verify disjointness explicitly
    train_tics = set(split_df[split_df["split"] == "train"]["tic_id"])
    val_tics = set(split_df[split_df["split"] == "val"]["tic_id"])
    test_tics = set(split_df[split_df["split"] == "test"]["tic_id"])

    assert len(train_tics & val_tics) == 0, "Train and Val overlap!"
    assert len(train_tics & test_tics) == 0, "Train and Test overlap!"
    assert len(val_tics & test_tics) == 0, "Val and Test overlap!"
    print("Star-disjointness verified: 0 overlapping TIC IDs across train, val, and test partitions.")

    # Merge metadata
    merged_df = split_df.merge(selected_df, on="tic_id", how="left")

    # Save target artifacts
    out_csv = Path("targets_r3_split.csv")
    merged_df.to_csv(out_csv, index=False)
    out_hash = sha256_file(out_csv)
    print(f"Saved {out_csv} (SHA256: {out_hash})")

    r3_dir = Path("pilot_out/R3")
    r3_dir.mkdir(parents=True, exist_ok=True)
    r3_split_csv = r3_dir / "split.csv"
    split_df.to_csv(r3_split_csv, index=False)
    r3_split_hash = sha256_file(r3_split_csv)
    print(f"Saved {r3_split_csv} (SHA256: {r3_split_hash})")

    # Partition balance checks
    print("\n" + "=" * 80)
    print("PARTITION PROPERTY & BALANCE ANALYSIS")
    print("=" * 80)

    # 1. Camera distribution
    print("\n--- Camera Distribution by Partition ---")
    cam_cross = pd.crosstab(merged_df["camera"], merged_df["split"], margins=True)
    print(cam_cross)
    cam_table = pd.crosstab(merged_df["camera"], merged_df["split"])
    chi2_cam, p_cam, _, _ = stats.chi2_contingency(cam_table)
    print(f"Chi-square test for Camera independence across partitions: chi2 = {chi2_cam:.4f}, p = {p_cam:.4f}")

    # 2. CCD distribution
    print("\n--- CCD Distribution by Partition ---")
    ccd_cross = pd.crosstab(merged_df["ccd"], merged_df["split"], margins=True)
    print(ccd_cross)
    ccd_table = pd.crosstab(merged_df["ccd"], merged_df["split"])
    chi2_ccd, p_ccd, _, _ = stats.chi2_contingency(ccd_table)
    print(f"Chi-square test for CCD independence across partitions: chi2 = {chi2_ccd:.4f}, p = {p_ccd:.4f}")

    # 3. Tmag distribution
    print("\n--- TESS Magnitude (Tmag) Distribution by Partition ---")
    tmag_stats = merged_df.groupby("split")["tmag"].agg(["count", "mean", "std", "min", lambda x: np.percentile(x, 25), "median", lambda x: np.percentile(x, 75), "max"])
    tmag_stats.columns = ["count", "mean", "std", "min", "25%", "median", "75%", "max"]
    print(tmag_stats.to_string())

    ks_train_val = stats.ks_2samp(merged_df[merged_df.split == "train"]["tmag"], merged_df[merged_df.split == "val"]["tmag"])
    ks_train_test = stats.ks_2samp(merged_df[merged_df.split == "train"]["tmag"], merged_df[merged_df.split == "test"]["tmag"])
    ks_val_test = stats.ks_2samp(merged_df[merged_df.split == "val"]["tmag"], merged_df[merged_df.split == "test"]["tmag"])
    print(f"KS-test Tmag (Train vs Val):  D = {ks_train_val.statistic:.4f}, p = {ks_train_val.pvalue:.4f}")
    print(f"KS-test Tmag (Train vs Test): D = {ks_train_test.statistic:.4f}, p = {ks_train_test.pvalue:.4f}")
    print(f"KS-test Tmag (Val vs Test):   D = {ks_val_test.statistic:.4f}, p = {ks_val_test.pvalue:.4f}")

    # 4. Valid Fraction distribution
    print("\n--- Valid Fraction (f_valid) Distribution by Partition ---")
    vf_stats = merged_df.groupby("split")["valid_fraction"].agg(["count", "mean", "std", "min", "median", "max"])
    print(vf_stats.to_string())

    # Summary record to JSON
    summary_record = {
        "seed": seed,
        "method": "tb.splits.make_split (numpy.random.default_rng with shuffle)",
        "sizes": sizes,
        "total_stars": 400,
        "artifacts": {
            "targets_r3_split_csv": {
                "path": str(out_csv),
                "sha256": out_hash,
                "rows": len(merged_df),
                "columns": list(merged_df.columns)
            },
            "pilot_out_r3_split_csv": {
                "path": str(r3_split_csv),
                "sha256": r3_split_hash,
                "rows": len(split_df),
                "columns": list(split_df.columns)
            }
        },
        "balance_checks": {
            "camera_chi2_pvalue": float(p_cam),
            "ccd_chi2_pvalue": float(p_ccd),
            "tmag_ks_train_val_p": float(ks_train_val.pvalue),
            "tmag_ks_train_test_p": float(ks_train_test.pvalue),
            "tmag_ks_val_test_p": float(ks_val_test.pvalue)
        }
    }

    summary_json_path = Path("reports/r3_phase_b/split_manifest.json")
    summary_json_path.write_text(json.dumps(summary_record, indent=2))
    print(f"\nSaved split summary manifest to {summary_json_path}")
    print("=" * 80)

if __name__ == "__main__":
    main()
