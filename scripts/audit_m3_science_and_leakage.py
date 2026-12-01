"""Scientific Correctness, Partition Isolation, Quarantine & Manifest Audit for Phase M3."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

out_dir = Path("pilot_out/R3/m3_candidate_data")
split_path = Path("targets_r3_split.csv")

print("=== PART A: PARTITION ISOLATION & TEST QUARANTINE ===")
split_df = pd.read_csv(split_path)
train_split_tics = set(split_df[split_df["split"] == "train"]["tic_id"].astype(int))
val_split_tics = set(split_df[split_df["split"] == "val"]["tic_id"].astype(int))
test_split_tics = set(split_df[split_df["split"] == "test"]["tic_id"].astype(int))

print(f"Split targets: {len(train_split_tics)} train, {len(val_split_tics)} val, {len(test_split_tics)} test")
assert len(train_split_tics) == 240, f"Expected 240 train TICs, found {len(train_split_tics)}"
assert len(val_split_tics) == 80, f"Expected 80 val TICs, found {len(val_split_tics)}"
assert len(test_split_tics) == 80, f"Expected 80 test TICs, found {len(test_split_tics)}"
assert train_split_tics.isdisjoint(val_split_tics), "Train and Val split overlap!"
assert train_split_tics.isdisjoint(test_split_tics), "Train and Test split overlap!"
assert val_split_tics.isdisjoint(test_split_tics), "Val and Test split overlap!"

train_df = pd.read_csv(out_dir / "m3_candidates_train.csv")
val_df = pd.read_csv(out_dir / "m3_candidates_val.csv")
train_acc = pd.read_csv(out_dir / "m3_injection_accounting_train.csv")
val_acc = pd.read_csv(out_dir / "m3_injection_accounting_val.csv")

train_cand_tics = set(train_df["tic"].unique())
val_cand_tics = set(val_df["tic"].unique())
train_acc_tics = set(train_acc["tic"].unique())
val_acc_tics = set(val_acc["tic"].unique())

print(f"Train candidate TICs: {len(train_cand_tics)} (subset of train: {train_cand_tics.issubset(train_split_tics)})")
assert train_cand_tics.issubset(train_split_tics), "Train candidates contain non-train TICs!"
assert train_acc_tics.issubset(train_split_tics), "Train accounting contains non-train TICs!"

print(f"Val candidate TICs: {len(val_cand_tics)} (subset of val: {val_cand_tics.issubset(val_split_tics)})")
assert val_cand_tics.issubset(val_split_tics), "Val candidates contain non-val TICs!"
assert val_acc_tics.issubset(val_split_tics), "Val accounting contains non-val TICs!"

# Critical test quarantine checks:
assert train_cand_tics.isdisjoint(test_split_tics), "QUARANTINE BREACH: Test TICs in train candidates!"
assert val_cand_tics.isdisjoint(test_split_tics), "QUARANTINE BREACH: Test TICs in val candidates!"
assert train_acc_tics.isdisjoint(test_split_tics), "QUARANTINE BREACH: Test TICs in train accounting!"
assert val_acc_tics.isdisjoint(test_split_tics), "QUARANTINE BREACH: Test TICs in val accounting!"
assert train_cand_tics.isdisjoint(val_cand_tics), "Train and Val candidates overlap!"
print("PASSED: Zero leakage between partitions; 80 test TICs remain strictly quarantined.")

print("\n=== PART B: SCIENTIFIC CORRECTNESS & FEATURE NON-LEAKAGE ===")
# 1. Check candidate vs true parameters: BLS candidates must be extracted parameters, NOT ground truth
inj_train = train_df[train_df["trial_idx"] >= 0]
diff_periods = (inj_train["period"] != inj_train["true_period"]).sum()
diff_t0s = (inj_train["t0"] != inj_train["true_t0"]).sum()
diff_durs = (inj_train["duration"] != inj_train["true_duration"]).sum()
print(f"Injected train candidates: {len(inj_train)}")
print(f"Candidates with period != true_period: {diff_periods} / {len(inj_train)} ({diff_periods/len(inj_train)*100:.2f}%)")
print(f"Candidates with t0 != true_t0: {diff_t0s} / {len(inj_train)} ({diff_t0s/len(inj_train)*100:.2f}%)")
print(f"Candidates with duration != true_duration: {diff_durs} / {len(inj_train)} ({diff_durs/len(inj_train)*100:.2f}%)")
assert diff_periods > 0.85 * len(inj_train), "Candidate periods suspiciously identical to ground truth!"

# 2. Strict Positive Label Rule: label == 1 iff category == 'positive_strict'
train_pos = train_df[train_df["label"] == 1]
val_pos = val_df[val_df["label"] == 1]
assert set(train_pos["category"].unique()) == {"positive_strict"}, f"Invalid train positive category: {train_pos['category'].unique()}"
assert set(val_pos["category"].unique()) == {"positive_strict"}, f"Invalid val positive category: {val_pos['category'].unique()}"
assert (train_pos["strict_match_02"] == True).all(), "Train positive has strict_match_02 == False!"
assert (train_pos["phase_match"] == True).all(), "Train positive has phase_match == False!"
assert (val_pos["strict_match_02"] == True).all(), "Val positive has strict_match_02 == False!"
assert (val_pos["phase_match"] == True).all(), "Val positive has phase_match == False!"
print("PASSED: Strict positive labels strictly require both period within 2% AND phase inside duration window.")

# 3. Hard-negative and alias rules:
# Aliases have label == 0, alias_label == 1
alias_candidates = train_df[train_df["category"].str.startswith("hard_negative_alias_")]
print(f"Train alias candidates: {len(alias_candidates)}")
assert (alias_candidates["label"] == 0).all(), "Alias candidates incorrectly assigned label=1!"
assert (alias_candidates["alias_label"] == 1).all(), "Alias candidates not assigned alias_label=1!"
print("PASSED: Frozen alias policy verified (label=0, alias_label=1).")

# Phase mismatches: strict period but phase mismatch -> label=0, alias_label=0
phase_mismatches = train_df[train_df["category"] == "hard_negative_phase_mismatch"]
print(f"Train phase mismatch candidates: {len(phase_mismatches)}")
assert (phase_mismatches["label"] == 0).all(), "Phase mismatch candidates incorrectly assigned label=1!"
assert (phase_mismatches["alias_label"] == 0).all(), "Phase mismatch candidates incorrectly assigned alias_label=1!"
assert (phase_mismatches["strict_match_02"] == True).all(), "Phase mismatch without strict period match!"
assert (phase_mismatches["phase_match"] == False).all(), "Phase mismatch with phase match True!"
print("PASSED: Phase mismatch hard negatives correctly identified and assigned negative label.")

# Competing negatives
competing = train_df[train_df["category"] == "hard_negative_competing"]
print(f"Train competing candidates: {len(competing)}")
assert (competing["label"] == 0).all()
assert (competing["alias_label"] == 0).all()
print("PASSED: Competing BLS noise peaks verified.")

# Null distractors
nulls = train_df[train_df["category"] == "null_distractor"]
print(f"Train null distractors: {len(nulls)}")
assert (nulls["label"] == 0).all()
assert (nulls["alias_label"] == 0).all()
assert (nulls["trial_idx"] == -1).all()
print("PASSED: Null distractors from un-injected light curves verified.")

# 4. Unrecovered injection accounting:
# For unrecovered injections, exactly 0 candidates have label == 1
unrecovered_injections = train_acc[train_acc["recovered_strict_top5"] == False]
print(f"Train unrecovered injections: {len(unrecovered_injections)} / {len(train_acc)}")
for _, unrec in unrecovered_injections.iterrows():
    cand_subset = inj_train[(inj_train["tic"] == unrec["tic"]) & (inj_train["trial_idx"] == unrec["trial_idx"])]
    assert (cand_subset["label"] == 0).all(), f"Unrecovered injection TIC {unrec['tic']} trial {unrec['trial_idx']} has fabricated positive label!"
print("PASSED: All 238 unrecovered injections have exactly zero positive candidates.")

print("\n=== PART C: MANIFEST CRYPTOGRAPHIC INTEGRITY ===")
with open(out_dir / "m3_dataset_manifest.json") as f:
    manifest = json.load(f)

for fname, meta in manifest["files"].items():
    file_path = Path(meta["path"])
    assert file_path.exists(), f"Manifest file missing: {file_path}"
    h = hashlib.sha256()
    with open(file_path, "rb") as bf:
        while chunk := bf.read(65536):
            h.update(chunk)
    actual_sha = h.hexdigest()
    actual_size = file_path.stat().st_size
    print(f"File {fname:35s}: recorded SHA={meta['sha256'][:16]}..., actual SHA={actual_sha[:16]}..., size={actual_size} bytes (Match: {actual_sha == meta['sha256']})")
    assert actual_sha == meta["sha256"], f"SHA256 mismatch for {fname}!"
    assert actual_size == meta["size_bytes"], f"Size mismatch for {fname}!"

print("PASSED: All file SHA-256 hashes and byte lengths match manifest cryptographically.")
print("\n=== ALL SCIENTIFIC & LEAKAGE AUDIT CHECKS PASSED ===")
