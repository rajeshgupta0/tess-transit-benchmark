#!/usr/bin/env python3
"""
scripts/paper_inputs/generate_figures_v2.py

Generates all 7 publication-quality figures for the EXOAI-TESS manuscript
at 300 dpi with companion source CSV files in reports/paper_inputs/figures_v2/.
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "reports" / "paper_inputs" / "figures_v2"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Set high-quality styling
plt.rcParams.update({
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 13,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "figure.titlesize": 14,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.grid": True,
    "grid.alpha": 0.4,
    "grid.linestyle": "--",
})

# =========================================================================
# FIGURE 1: SENSITIVITY VS EMPIRICAL FAR (FROM B3)
# =========================================================================
def make_fig1():
    b3_p = ROOT / "reports" / "paper_inputs" / "posthoc" / "posthoc_b3_sensitivity_vs_far.csv"
    df = pd.read_csv(b3_p)
    df.to_csv(FIG_DIR / "fig1_sensitivity_vs_far.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 6))
    colors = {"BLS": "#1f77b4", "TLS": "#2ca02c", "ML-A v2": "#d62728"}
    markers = {"BLS": "o", "TLS": "s", "ML-A v2": "^"}

    for det in ["BLS", "TLS", "ML-A v2"]:
        sub = df[df["detector"] == det].sort_values("achieved_eval_far_pct")
        x = sub["achieved_eval_far_pct"].values
        y = sub["r4_sensitivity_pct"].values
        y_lo = sub["host_boot_ci_low_pct"].values
        y_hi = sub["host_boot_ci_high_pct"].values

        ax.plot(x, y, label=det, color=colors[det], marker=markers[det], linewidth=2.2, markersize=7)
        ax.fill_between(x, y_lo, y_hi, color=colors[det], alpha=0.18)

    ax.set_xlabel("Empirical False Alarm Rate on B2 Evaluation Controls (%)")
    ax.set_ylabel("R4 Strict Top-1 Recovery (TPR %)")
    ax.set_title("Figure 1: Sensitivity vs. Empirical False Alarm Rate (B2-Tuned Thresholds)")
    ax.set_xlim(-0.5, 15.5)
    ax.set_ylim(-2, 55)
    ax.legend(loc="upper left", frameon=True)

    fig_path = FIG_DIR / "fig1_sensitivity_vs_far.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 1")

# =========================================================================
# FIGURE 2: CANDIDATE ATTRITION WATERFALL
# =========================================================================
def make_fig2():
    stages = [
        "Injections\nAttempted",
        "Accepted\nInjections",
        "Frontend\nTop-5 Capture",
        "Frontend\nRank-1 Correct",
        "ML-A v2 CNN\nRank-1 Correct",
        "Frozen Threshold\nGated (0.755)"
    ]
    counts = [480, 478, 316, 262, 191, 0]
    percentages = [100.0, 478/480*100, 316/478*100, 262/478*100, 191/478*100, 0.0]

    df_csv = pd.DataFrame({
        "stage": stages,
        "transit_count": counts,
        "retention_pct": percentages,
        "delta_transits": [0, -2, -162, -54, -71, -191],
        "delta_pct_points": [0.0, -0.4, -33.9, -11.3, -14.8, -40.0]
    })
    df_csv.to_csv(FIG_DIR / "fig2_candidate_attrition_waterfall.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 6))
    x = np.arange(len(stages))
    bars = ax.bar(x, counts, color=["#4a5568", "#2b6cb0", "#319795", "#38a169", "#d69e2e", "#e53e3e"], width=0.6, edgecolor="black", linewidth=0.8)

    for bar, c, p in zip(bars, counts, percentages):
        yval = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, yval + 10, f"{c}\n({p:.1f}%)", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(stages)
    ax.set_ylabel("Recovered Planetary Transits")
    ax.set_ylim(0, 560)
    ax.set_title("Figure 2: ML-A v2 Candidate Attrition Waterfall on R4 Confirmatory Cohort")

    fig_path = FIG_DIR / "fig2_candidate_attrition_waterfall.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 2")

# =========================================================================
# FIGURE 3: PROMOTION / DEMOTION DIAGRAM
# =========================================================================
def make_fig3():
    cohorts = ["R4 Confirmatory\n(Sector 16)", "Sector 15\nExploratory", "R3 Validation\n(Sector 14)"]
    promotions = [23, 10, 8]
    demotions = [94, 48, 35]
    net_losses = [-71, -38, -27]
    ratios = [94/23, 48/10, 35/8]

    df_csv = pd.DataFrame({
        "cohort": ["R4 Confirmatory", "Sector 15 Exploratory", "R3 Validation"],
        "promotions_to_rank1": promotions,
        "demotions_from_rank1": demotions,
        "net_loss_transits": net_losses,
        "demotion_to_promotion_ratio": ratios
    })
    df_csv.to_csv(FIG_DIR / "fig3_promotion_demotion.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 5.5))
    x = np.arange(len(cohorts))
    width = 0.35

    rects1 = ax.bar(x - width/2, promotions, width, label="Promotions to Rank 1 (+)", color="#2ca02c", edgecolor="black")
    rects2 = ax.bar(x + width/2, demotions, width, label="Demotions from Rank 1 (-)", color="#d62728", edgecolor="black")

    for r in rects1:
        h = r.get_height()
        ax.text(r.get_x() + r.get_width()/2., h + 1.5, f"+{int(h)}", ha="center", va="bottom", fontweight="bold", color="#2ca02c")
    for r in rects2:
        h = r.get_height()
        ax.text(r.get_x() + r.get_width()/2., h + 1.5, f"-{int(h)}", ha="center", va="bottom", fontweight="bold", color="#d62728")

    # Annotate net and ratio
    for i, (net, rat) in enumerate(zip(net_losses, ratios)):
        ax.text(i, max(demotions[i], promotions[i]) + 15, f"Net: {net}\nRatio: {rat:.2f}:1", ha="center", va="bottom", fontsize=9.5, bbox=dict(boxstyle="round,pad=0.3", fc="#f7fafc", ec="#cbd5e0"))

    ax.set_xticks(x)
    ax.set_xticklabels(cohorts)
    ax.set_ylabel("Number of Transit Injections")
    ax.set_ylim(0, 130)
    ax.set_title("Figure 3: ML-A TransitCNN Rank Alteration Dynamics (Promotions vs. Demotions)")
    ax.legend(loc="upper right")

    fig_path = FIG_DIR / "fig3_promotion_demotion.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 3")

# =========================================================================
# FIGURE 4: SCORE DISTRIBUTIONS V2 (ML-A v2 ONLY)
# =========================================================================
def make_fig4():
    # Load audit percentiles
    audit_json_p = ROOT / "reports" / "paper_inputs" / "mla_v2_cross_sector_scoring_audit.json"
    with open(audit_json_p, "r", encoding="utf-8") as f:
        aud = json.load(f)

    cohort_names = [
        "R3 Val Controls\n(N=80)",
        "S15 Controls\n(N=80, v2)",
        "B2 Cal Controls\n(N=539)",
        "B2 Eval Controls\n(N=500)",
        "R4 Cal Controls\n(N=80)",
        "R4 Eval Controls\n(N=80)",
        "R4 Injections\n(N=478)"
    ]
    medians = [aud["r3_val_controls_max"]["median"], aud["s15_controls_max"]["median"], 0.126933, 0.128843, aud["r4_cal_controls_max"]["median"], aud["r4_eval_controls_max"]["median"], aud["r4_inj_max"]["median"]]
    p95s = [aud["r3_val_controls_max"]["p95"], aud["s15_controls_max"]["p95"], 0.361138, 0.361401, aud["r4_cal_controls_max"]["p95"], aud["r4_eval_controls_max"]["p95"], aud["r4_inj_max"]["p95"]]
    maxs = [aud["r3_val_controls_max"]["max"], aud["s15_controls_max"]["max"], 0.550617, 0.525048, aud["r4_cal_controls_max"]["max"], aud["r4_eval_controls_max"]["max"], aud["r4_inj_max"]["max"]]
    mins = [aud["r3_val_controls_max"]["min"], aud["s15_controls_max"]["min"], 0.061093, 0.054210, aud["r4_cal_controls_max"]["min"], aud["r4_eval_controls_max"]["min"], aud["r4_inj_max"]["min"]]

    df_csv = pd.DataFrame({
        "cohort": cohort_names,
        "score_min": mins,
        "score_median": medians,
        "score_p95": p95s,
        "score_max": maxs
    })
    df_csv.to_csv(FIG_DIR / "fig4_score_distributions_v2.csv", index=False)

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(cohort_names))

    # Plot ranges: min to max with bar/line, box for median to p95
    for i in range(len(x)):
        ax.plot([x[i], x[i]], [mins[i], maxs[i]], color="#4a5568", linewidth=2.0)
        ax.scatter([x[i]], [medians[i]], color="#2b6cb0", s=60, zorder=4, label="Median" if i == 0 else "")
        ax.scatter([x[i]], [p95s[i]], color="#dd6b20", s=60, marker="s", zorder=4, label="95th Pct" if i == 0 else "")
        ax.scatter([x[i]], [maxs[i]], color="#e53e3e", s=60, marker="^", zorder=4, label="Max Score" if i == 0 else "")

    # Frozen thresholds
    ax.axhline(0.755072, color="#c53030", linestyle="--", linewidth=1.8, label="Nominal 5% Frozen (0.755)")
    ax.axhline(0.701942, color="#805ad5", linestyle="-.", linewidth=1.8, label="B2 Matched 5% (0.702)")
    ax.axhline(0.887625, color="#2d3748", linestyle=":", linewidth=1.8, label="Nominal 1% Frozen (0.888)")

    # Shaded compression ceiling
    ax.axhspan(0.0, 0.56, color="#edf2f7", alpha=0.5, zorder=0)
    ax.text(3.0, 0.57, "Empirical ML-A v2 Score Compression Ceiling (< 0.56 in ALL cohorts)", ha="center", fontsize=10.5, fontweight="bold", color="#718096")

    ax.set_xticks(x)
    ax.set_xticklabels(cohort_names, rotation=15)
    ax.set_ylabel("ML-A v2 CNN Sigmoid Score")
    ax.set_ylim(0.0, 1.0)
    ax.set_title("Figure 4: ML-A v2 Score Distributions and Frozen Threshold Mismatch")
    ax.legend(loc="upper right", framealpha=0.95)

    fig_path = FIG_DIR / "fig4_score_distributions_v2.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 4")

# =========================================================================
# FIGURE 5: RECOVERY VS SNR AND PERIOD (GATED & RAW)
# =========================================================================
def make_fig5():
    r4_p = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
    df = pd.read_csv(r4_p)
    acc = df[df["attempt_status"] == "ACCEPTED"].copy()

    # Bins
    acc["snr_bin"] = pd.qcut(acc["target_s_r"], q=5)
    acc["period_bin"] = pd.qcut(acc["true_period"], q=5)

    rows_csv = []
    # Plot 2 panels: Left SNR, Right Period
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    # Panel 1: SNR
    snr_grps = acc.groupby("snr_bin", observed=False)
    snr_x = [grp["target_s_r"].median() for _, grp in snr_grps]
    b_snr_raw = [grp["bls_strict_top1"].mean() * 100 for _, grp in snr_grps]
    t_snr_raw = [grp["tls_strict_top1"].mean() * 100 for _, grp in snr_grps]
    m_snr_raw = [grp["mla_strict_top1"].mean() * 100 for _, grp in snr_grps]
    b_snr_gat = [grp["bls_gated_strict_far005"].mean() * 100 for _, grp in snr_grps]
    t_snr_gat = [grp["tls_gated_strict_far005"].mean() * 100 for _, grp in snr_grps]
    m_snr_gat = [grp["mla_gated_strict_far005"].mean() * 100 for _, grp in snr_grps]

    ax1.plot(snr_x, b_snr_raw, "o--", color="#1f77b4", label="BLS (Raw)")
    ax1.plot(snr_x, b_snr_gat, "o-", color="#1f77b4", linewidth=2.2, label="BLS (Gated 5%)")
    ax1.plot(snr_x, t_snr_raw, "s--", color="#2ca02c", label="TLS (Raw)")
    ax1.plot(snr_x, t_snr_gat, "s-", color="#2ca02c", linewidth=2.2, label="TLS (Gated 5%)")
    ax1.plot(snr_x, m_snr_raw, "^--", color="#d62728", label="ML-A v2 (Raw)")
    ax1.plot(snr_x, m_snr_gat, "^-", color="#d62728", linewidth=2.2, label="ML-A v2 (Gated 5%)")
    ax1.set_xlabel("Injected Signal-to-Noise Ratio (S_r)")
    ax1.set_ylabel("Strict Top-1 Recovery Rate (%)")
    ax1.set_title("Recovery vs. Signal-to-Noise Ratio (S_r)")
    ax1.set_ylim(-2, 102)
    ax1.legend(loc="upper left")

    # Panel 2: Period
    p_grps = acc.groupby("period_bin", observed=False)
    p_x = [grp["true_period"].median() for _, grp in p_grps]
    b_p_raw = [grp["bls_strict_top1"].mean() * 100 for _, grp in p_grps]
    t_p_raw = [grp["tls_strict_top1"].mean() * 100 for _, grp in p_grps]
    m_p_raw = [grp["mla_strict_top1"].mean() * 100 for _, grp in p_grps]
    b_p_gat = [grp["bls_gated_strict_far005"].mean() * 100 for _, grp in p_grps]
    t_p_gat = [grp["tls_gated_strict_far005"].mean() * 100 for _, grp in p_grps]
    m_p_gat = [grp["mla_gated_strict_far005"].mean() * 100 for _, grp in p_grps]

    ax2.plot(p_x, b_p_raw, "o--", color="#1f77b4", label="BLS (Raw)")
    ax2.plot(p_x, b_p_gat, "o-", color="#1f77b4", linewidth=2.2, label="BLS (Gated 5%)")
    ax2.plot(p_x, t_p_raw, "s--", color="#2ca02c", label="TLS (Raw)")
    ax2.plot(p_x, t_p_gat, "s-", color="#2ca02c", linewidth=2.2, label="TLS (Gated 5%)")
    ax2.plot(p_x, m_p_raw, "^--", color="#d62728", label="ML-A v2 (Raw)")
    ax2.plot(p_x, m_p_gat, "^-", color="#d62728", linewidth=2.2, label="ML-A v2 (Gated 5%)")
    ax2.set_xlabel("Injected Orbital Period (days)")
    ax2.set_ylabel("Strict Top-1 Recovery Rate (%)")
    ax2.set_title("Recovery vs. Orbital Period")
    ax2.set_ylim(-2, 102)
    ax2.legend(loc="upper right")

    for i in range(len(snr_x)):
        rows_csv.append({
            "dimension": "SNR", "bin_median": snr_x[i],
            "bls_raw": b_snr_raw[i], "bls_gated": b_snr_gat[i],
            "tls_raw": t_snr_raw[i], "tls_gated": t_snr_gat[i],
            "mla_raw": m_snr_raw[i], "mla_gated": m_snr_gat[i],
        })
    for i in range(len(p_x)):
        rows_csv.append({
            "dimension": "Period", "bin_median": p_x[i],
            "bls_raw": b_p_raw[i], "bls_gated": b_p_gat[i],
            "tls_raw": t_p_raw[i], "tls_gated": t_p_gat[i],
            "mla_raw": m_p_raw[i], "mla_gated": m_p_gat[i],
        })
    pd.DataFrame(rows_csv).to_csv(FIG_DIR / "fig5_recovery_vs_snr_period.csv", index=False)

    fig_path = FIG_DIR / "fig5_recovery_vs_snr_period.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 5")

# =========================================================================
# FIGURE 6: VENN / DETECTOR PARTITIONS (UNGATED & GATED)
# =========================================================================
def make_fig6():
    # Load complementarity tables
    df_u = pd.read_csv(ROOT / "reports" / "paper_inputs" / "tables_v2" / "complementarity_ungated_v2.csv")
    df_g = pd.read_csv(ROOT / "reports" / "paper_inputs" / "tables_v2" / "complementarity_gated_v2.csv")

    sub_u = df_u.iloc[:8]
    sub_g = df_g.iloc[:8]

    pd.concat([sub_u.assign(mode="ungated_raw"), sub_g.assign(mode="gated_far005")]).to_csv(FIG_DIR / "fig6_detector_partitions.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    x = np.arange(8)
    labels = sub_u["partition"].values

    ax1.barh(x, sub_u["count"], color="#3182ce", edgecolor="black")
    ax1.set_yticks(x)
    ax1.set_yticklabels(labels)
    ax1.invert_yaxis()
    ax1.set_xlabel("Number of Injections Recovered")
    ax1.set_title("Panel A: Raw Ungated Strict Top-1 Partitions")
    for i, c in enumerate(sub_u["count"]):
        ax1.text(c + 2, i, f"{c} ({c/478*100:.1f}%)", va="center", fontsize=9.5, fontweight="bold")

    ax2.barh(x, sub_g["count"], color="#e53e3e", edgecolor="black")
    ax2.set_yticks(x)
    ax2.set_yticklabels(labels)
    ax2.invert_yaxis()
    ax2.set_xlabel("Number of Injections Recovered")
    ax2.set_title("Panel B: Nominal FAR 0.05 Gated Strict Top-1 Partitions")
    for i, c in enumerate(sub_g["count"]):
        ax2.text(c + 2, i, f"{c} ({c/478*100:.1f}%)", va="center", fontsize=9.5, fontweight="bold")

    ax1.set_xlim(0, 200)
    ax2.set_xlim(0, 200)

    fig_path = FIG_DIR / "fig6_detector_partitions.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 6")

# =========================================================================
# FIGURE 7: B1 DETRENDING RECOVERY AND DEPTH RETENTION
# =========================================================================
def make_fig7():
    b1_p = ROOT / "reports" / "paper_inputs" / "tables_v2" / "detrending_b1_v2.csv"
    df = pd.read_csv(b1_p)
    df.to_csv(FIG_DIR / "fig7_detrending_b1.csv", index=False)

    # 2 panels: Left: Depth Retention Ratio (alpha) vs Window length (masked vs unmasked)
    # Right: Strict Top-1 Recovery vs Window length
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    unmasked = df[df["masking_condition"] == "unmasked"].sort_values("window_days")
    masked = df[df["masking_condition"] == "masked"].sort_values("window_days")

    w_u = unmasked["window_days"].values
    w_m = masked["window_days"].values

    # Panel 1: Alpha
    ax1.plot(w_u, unmasked["depth_retention_ratio_alpha"], "o--", color="#e53e3e", label="Unmasked Biweight (Alpha)", linewidth=2.0)
    ax1.plot(w_m, masked["depth_retention_ratio_alpha"], "s-", color="#2ca02c", label="Masked Biweight (Alpha)", linewidth=2.0)
    ax1.set_xlabel("Detrending Window Length (days)")
    ax1.set_ylabel("Transit Depth Retention Ratio (alpha)")
    ax1.set_title("Transit Depth Attenuation vs. Window Length")
    ax1.set_ylim(0.0, 1.05)
    ax1.legend(loc="lower right")

    # Panel 2: BLS Recovery (Raw vs Thresholded)
    ax2.plot(w_u, unmasked["bls_raw_strict_top1_pct"], "o--", color="#1f77b4", label="BLS Raw (Unmasked)")
    ax2.plot(w_u, unmasked["bls_thresholded_far005_pct"], "o-", color="#1f77b4", linewidth=2.2, label="BLS Thresholded 5% (Unmasked)")
    ax2.plot(w_m, masked["bls_raw_strict_top1_pct"], "s--", color="#2ca02c", label="BLS Raw (Masked)")
    ax2.plot(w_m, masked["bls_thresholded_far005_pct"], "s-", color="#2ca02c", linewidth=2.2, label="BLS Thresholded 5% (Masked)")
    ax2.set_xlabel("Detrending Window Length (days)")
    ax2.set_ylabel("Recovery Rate (%)")
    ax2.set_title("BLS Recovery vs. Detrending Window Length")
    ax2.set_ylim(0.0, 85)
    ax2.legend(loc="lower right")

    fig_path = FIG_DIR / "fig7_detrending_b1.png"
    plt.savefig(fig_path)
    plt.close()
    print("Saved Figure 7")

if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()
    make_fig7()
    print("All 7 figures and companion CSVs generated in reports/paper_inputs/figures_v2/")
