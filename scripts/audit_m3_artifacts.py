"""Comprehensive Audit of Phase M3 Candidate Artifacts."""
import json
import numpy as np
import pandas as pd
from pathlib import Path

out_dir = Path("pilot_out/R3/m3_candidate_data")

print("=== 1. Summary JSON ===")
with open(out_dir / "m3_generation_summary.json") as f:
    summary = json.load(f)
print("Timestamp:", summary.get("timestamp_utc"))
print("Elapsed seconds:", summary.get("elapsed_seconds"))
print("Config:", summary.get("config"))

print("\n=== 2. Train Candidates CSV ===")
train_df = pd.read_csv(out_dir / "m3_candidates_train.csv")
print(f"Total rows: {len(train_df)}")
print(f"Columns ({len(train_df.columns)}): {list(train_df.columns)}")
print(f"Unique TICs: {train_df['tic'].nunique()}")
print(f"Unique injections (trials): {train_df[train_df['trial_idx'] >= 0]['trial_idx'].nunique()}")
print(f"Null distractors rows: {(train_df['trial_idx'] == -1).sum()}")
print(f"Injected candidates rows: {(train_df['trial_idx'] >= 0).sum()}")
print("Category distribution:")
print(train_df["category"].value_counts().to_string())
print("Label distribution (0 vs 1):")
print(train_df["label"].value_counts().to_dict())
print("Alias label distribution (0 vs 1):")
print(train_df["alias_label"].value_counts().to_dict())

print("\n=== 3. Val Candidates CSV ===")
val_df = pd.read_csv(out_dir / "m3_candidates_val.csv")
print(f"Total rows: {len(val_df)}")
print(f"Columns ({len(val_df.columns)}): {list(val_df.columns)}")
print(f"Unique TICs: {val_df['tic'].nunique()}")
print(f"Unique injections (trials): {val_df['trial_idx'].nunique()}")
print("Category distribution:")
print(val_df["category"].value_counts().to_string())
print("Label distribution (0 vs 1):")
print(val_df["label"].value_counts().to_dict())
print("Alias label distribution (0 vs 1):")
print(val_df["alias_label"].value_counts().to_dict())

print("\n=== 4. Injection Accounting CSVs ===")
train_acc = pd.read_csv(out_dir / "m3_injection_accounting_train.csv")
val_acc = pd.read_csv(out_dir / "m3_injection_accounting_val.csv")
print(f"Train accounting rows: {len(train_acc)}")
print(f"Train strict recovered top-5: {train_acc['recovered_strict_top5'].sum()} / {len(train_acc)} ({train_acc['recovered_strict_top5'].mean()*100:.2f}%)")
print(f"Train alias recovered top-5: {train_acc['recovered_alias_top5'].sum()} / {len(train_acc)} ({train_acc['recovered_alias_top5'].mean()*100:.2f}%)")
print(f"Val accounting rows: {len(val_acc)}")
print(f"Val strict recovered top-5: {val_acc['recovered_strict_top5'].sum()} / {len(val_acc)} ({val_acc['recovered_strict_top5'].mean()*100:.2f}%)")
print(f"Val alias recovered top-5: {val_acc['recovered_alias_top5'].sum()} / {len(val_acc)} ({val_acc['recovered_alias_top5'].mean()*100:.2f}%)")

print("\n=== 5. NPZ Views Arrays ===")
train_views = np.load(out_dir / "m3_views_train.npz")
val_views = np.load(out_dir / "m3_views_val.npz")
print(f"Train xg shape: {train_views['xg'].shape}, dtype: {train_views['xg'].dtype}, finite: {np.all(np.isfinite(train_views['xg']))}")
print(f"Train xl shape: {train_views['xl'].shape}, dtype: {train_views['xl'].dtype}, finite: {np.all(np.isfinite(train_views['xl']))}")
print(f"Val xg shape: {val_views['xg'].shape}, dtype: {val_views['xg'].dtype}, finite: {np.all(np.isfinite(val_views['xg']))}")
print(f"Val xl shape: {val_views['xl'].shape}, dtype: {val_views['xl'].dtype}, finite: {np.all(np.isfinite(val_views['xl']))}")

# Check array lengths match dataframe rows exactly
assert len(train_views["xg"]) == len(train_df), "Train array length mismatch!"
assert len(train_views["xl"]) == len(train_df), "Train array length mismatch!"
assert len(val_views["xg"]) == len(val_df), "Val array length mismatch!"
assert len(val_views["xl"]) == len(val_df), "Val array length mismatch!"

# Check view_idx alignment
assert np.array_equal(train_df["view_idx"].values, np.arange(len(train_df))), "Train view_idx not sequential!"
assert np.array_equal(val_df["view_idx"].values, np.arange(len(val_df))), "Val view_idx not sequential!"

print("\n=== 6. Array Statistics ===")
print(f"Train xg range: [{train_views['xg'].min():.4f}, {train_views['xg'].max():.4f}], mean={train_views['xg'].mean():.4f}, std={train_views['xg'].std():.4f}")
print(f"Train xl range: [{train_views['xl'].min():.4f}, {train_views['xl'].max():.4f}], mean={train_views['xl'].mean():.4f}, std={train_views['xl'].std():.4f}")
print(f"Val xg range: [{val_views['xg'].min():.4f}, {val_views['xg'].max():.4f}], mean={val_views['xg'].mean():.4f}, std={val_views['xg'].std():.4f}")
print(f"Val xl range: [{val_views['xl'].min():.4f}, {val_views['xl'].max():.4f}], mean={val_views['xl'].mean():.4f}, std={val_views['xl'].std():.4f}")

print("\n=== ALL STRUCTURAL CHECKS PASSED ===")

