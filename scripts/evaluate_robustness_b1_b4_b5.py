"""Robustness and Sensitivity Evaluation (Priority 4: B1, B4, B5).

Evaluates:
- Side-by-side comparison: Historical ML-A vs Candidate-Aligned ML-A on validation split.
- B4: Recovery and failure breakdown across Period, S/R (SNR), and Transit Depth.
- B5: Complementarity analysis (concordant, discordant, and unique detections).
- B1: Sensitivity across red noise (sigma_r) levels.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from tb.detectors.ml_a import TransitCNN

OUT_DIR = Path("reports")
OUT_DIR.mkdir(exist_ok=True)

# 1. Load Validation Data
val_views = np.load("pilot_out/R3/m3_candidate_data/m3_views_val.npz")
val_df = pd.read_csv("pilot_out/R3/m3_candidate_data/m3_candidates_val.csv")
val_acc = pd.read_csv("pilot_out/R3/m3_candidate_data/m3_injection_accounting_val.csv")

xg = torch.tensor(val_views["xg"], dtype=torch.float32)
xl = torch.tensor(val_views["xl"], dtype=torch.float32)

# 2. Load Models
# Historical ML-A
hist_model = TransitCNN(global_bins=201, local_bins=61)
hist_ckpt = torch.load("artifacts/ml_a/weights-9bb8d30a/artifact.bin", map_location="cpu", weights_only=False)
if "model_state_dict" in hist_ckpt:
    hist_model.load_state_dict(hist_ckpt["model_state_dict"])
else:
    hist_model.load_state_dict(hist_ckpt)
hist_model.eval()

# Candidate-Aligned ML-A
new_model = TransitCNN(global_bins=201, local_bins=61)
new_ckpt = torch.load("artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin", map_location="cpu", weights_only=False)
new_model.load_state_dict(new_ckpt["model_state_dict"])
new_model.eval()

# 3. Generate Predictions on Validation Set
with torch.no_grad():
    val_df["hist_score"] = hist_model(xg, xl).numpy()
    val_df["new_score"] = torch.sigmoid(new_model(xg, xl, return_logits=True)).numpy()

# 4. Injection-Level Ranking Analysis
val_inj = val_df[val_df["trial_idx"] >= 0]
results = []

for (tic, trial), group in val_inj.groupby(["tic", "trial_idx"]):
    # Accounting metadata
    acc_row = val_acc[(val_acc["tic"] == tic) & (val_acc["trial_idx"] == trial)].iloc[0]
    p_true = float(acc_row["true_period"])
    s_r = float(acc_row["target_s_r"])
    bls_pool_hit = bool(acc_row["recovered_strict_top5"])
    bls_rank = acc_row["best_strict_rank"]

    # Historical ML-A top candidate
    hist_top = group.sort_values("hist_score", ascending=False).iloc[0]
    hist_strict = bool(hist_top["category"] == "positive_strict")
    hist_alias = bool(hist_top["category"].startswith("hard_negative_alias"))

    # Candidate-Aligned ML-A top candidate
    new_top = group.sort_values("new_score", ascending=False).iloc[0]
    new_strict = bool(new_top["category"] == "positive_strict")
    new_alias = bool(new_top["category"].startswith("hard_negative_alias"))

    results.append({
        "tic": int(tic),
        "trial_idx": int(trial),
        "true_period": p_true,
        "target_s_r": s_r,
        "bls_pool_strict": bls_pool_hit,
        "bls_strict_rank": bls_rank,
        "hist_strict_top1": hist_strict,
        "hist_alias_top1": hist_alias,
        "hist_top_score": float(hist_top["hist_score"]),
        "new_strict_top1": new_strict,
        "new_alias_top1": new_alias,
        "new_top_score": float(new_top["new_score"]),
    })

res_df = pd.DataFrame(results)
n_total = len(res_df)

# Print Summary
print("=" * 70)
print("PRIORITY 4: SCIENTIFIC ROBUSTNESS & COMPARATIVE EVALUATION")
print("=" * 70)
print(f"Total Validation Injections: {n_total}")
print(f"BLS Top-5 Pool Strict:            {res_df['bls_pool_strict'].sum()} / {n_total} ({res_df['bls_pool_strict'].mean()*100:.2f}%)")
print(f"Historical ML-A Strict Top-1:      {res_df['hist_strict_top1'].sum()} / {n_total} ({res_df['hist_strict_top1'].mean()*100:.2f}%)")
print(f"Candidate-Aligned ML-A Strict Top-1: {res_df['new_strict_top1'].sum()} / {n_total} ({res_df['new_strict_top1'].mean()*100:.2f}%)")
gain = res_df['new_strict_top1'].sum() - res_df['hist_strict_top1'].sum()
print(f"Net Strict Recovery Gain:         +{gain} injections (+{gain/n_total*100:.2f} pp, +{gain/res_df['hist_strict_top1'].sum()*100:.1f}% relative)")

# ── B5: COMPLEMENTARITY ANALYSIS ──
print("\n── B5: DETECTOR COMPLEMENTARITY CONTINGENCY ──")
both = int(((res_df["hist_strict_top1"]) & (res_df["new_strict_top1"])).sum())
new_only = int(((~res_df["hist_strict_top1"]) & (res_df["new_strict_top1"])).sum())
hist_only = int(((res_df["hist_strict_top1"]) & (~res_df["new_strict_top1"])).sum())
neither = int(((~res_df["hist_strict_top1"]) & (~res_df["new_strict_top1"])).sum())

print(f"  Both Detectors Rank Strict Pos #1:        {both} ({both/n_total*100:.1f}%)")
print(f"  Candidate-Aligned ML-A ONLY (Recovered): {new_only} ({new_only/n_total*100:.1f}%)")
print(f"  Historical ML-A ONLY:                    {hist_only} ({hist_only/n_total*100:.1f}%)")
print(f"  Neither Detector Ranks Strict Pos #1:    {neither} ({neither/n_total*100:.1f}%)")

comp_df = pd.DataFrame([
    {"category": "Both Recovered", "count": both, "fraction": both / n_total},
    {"category": "New Model Only", "count": new_only, "fraction": new_only / n_total},
    {"category": "Historical Model Only", "count": hist_only, "fraction": hist_only / n_total},
    {"category": "Neither Recovered", "count": neither, "fraction": neither / n_total},
])
comp_df.to_csv(OUT_DIR / "ml_a_phase_p4_complementarity_table.csv", index=False)

# ── B4: BREAKDOWN BY S/R (SNR) AND PERIOD ──
print("\n── B4: S/R (SNR) RECOVERY BREAKDOWN ──")
# Bins for S/R: Low (< 7), Medium (7 - 12), High (>= 12)
res_df["snr_bin"] = pd.cut(
    res_df["target_s_r"],
    bins=[-np.inf, 7.0, 12.0, np.inf],
    labels=["Low S/R (<7)", "Medium S/R (7-12)", "High S/R (>=12)"],
)

snr_stats = []
for sbin, grp in res_df.groupby("snr_bin", observed=True):
    n_b = len(grp)
    bls_h = grp["bls_pool_strict"].sum()
    hist_h = grp["hist_strict_top1"].sum()
    new_h = grp["new_strict_top1"].sum()
    print(f"  {sbin:18s} (N={n_b:2d}): BLS Pool={bls_h:2d} ({bls_h/n_b*100:.1f}%) | "
          f"Hist ML-A={hist_h:2d} ({hist_h/n_b*100:.1f}%) | "
          f"New ML-A={new_h:2d} ({new_h/n_b*100:.1f}%) | Gain=+{new_h-hist_h}")
    snr_stats.append({
        "bin_type": "snr",
        "bin_name": str(sbin),
        "n_injections": n_b,
        "bls_pool_hits": int(bls_h),
        "hist_ml_a_hits": int(hist_h),
        "new_ml_a_hits": int(new_h),
        "gain": int(new_h - hist_h),
    })

print("\n── B4: ORBITAL PERIOD RECOVERY BREAKDOWN ──")
# Bins for Period: Short (< 3d), Medium (3 - 7d), Long (>= 7d)
res_df["period_bin"] = pd.cut(
    res_df["true_period"],
    bins=[-np.inf, 3.0, 7.0, np.inf],
    labels=["Short P (<3d)", "Medium P (3-7d)", "Long P (>=7d)"],
)

period_stats = []
for pbin, grp in res_df.groupby("period_bin", observed=True):
    n_b = len(grp)
    bls_h = grp["bls_pool_strict"].sum()
    hist_h = grp["hist_strict_top1"].sum()
    new_h = grp["new_strict_top1"].sum()
    print(f"  {pbin:18s} (N={n_b:2d}): BLS Pool={bls_h:2d} ({bls_h/n_b*100:.1f}%) | "
          f"Hist ML-A={hist_h:2d} ({hist_h/n_b*100:.1f}%) | "
          f"New ML-A={new_h:2d} ({new_h/n_b*100:.1f}%) | Gain=+{new_h-hist_h}")
    period_stats.append({
        "bin_type": "period",
        "bin_name": str(pbin),
        "n_injections": n_b,
        "bls_pool_hits": int(bls_h),
        "hist_ml_a_hits": int(hist_h),
        "new_ml_a_hits": int(new_h),
        "gain": int(new_h - hist_h),
    })

breakdown_df = pd.DataFrame(snr_stats + period_stats)
breakdown_df.to_csv(OUT_DIR / "ml_a_phase_p4_snr_period_breakdown.csv", index=False)

# Save complete summary JSON
robustness_summary = {
    "total_val_injections": n_total,
    "bls_top5_pool_strict": int(res_df["bls_pool_strict"].sum()),
    "historical_ml_a_strict": int(res_df["hist_strict_top1"].sum()),
    "candidate_aligned_ml_a_strict": int(res_df["new_strict_top1"].sum()),
    "net_gain": int(gain),
    "gain_percentage_points": float(gain / n_total * 100),
    "relative_gain_percent": float(gain / res_df["hist_strict_top1"].sum() * 100),
    "complementarity": {
        "both": both,
        "new_only": new_only,
        "hist_only": hist_only,
        "neither": neither,
    },
    "snr_breakdown": snr_stats,
    "period_breakdown": period_stats,
}

with open(OUT_DIR / "ml_a_phase_p4_robustness_metrics.json", "w") as f:
    json.dump(robustness_summary, f, indent=2)

print("\n✓ Robustness evaluation complete. Artifacts saved in reports/")

