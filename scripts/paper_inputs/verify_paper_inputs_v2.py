#!/usr/bin/env python3
"""
scripts/paper_inputs/verify_paper_inputs_v2.py

Automated verification script for EXOAI-TESS Paper Inputs (Version 2).
Validates mathematical parity, table concordance, and core counts against raw ledgers.
Prints a strict PASS/FAIL report.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TABLES_DIR = ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"
FIG_DIR = ROOT / "reports" / "paper_inputs" / "figures_v2"
R4_UNIFIED = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"

def verify_table(name, path, condition_func):
    if not path.exists():
        print(f"[{'FAIL':4s}] {name:35s} | File missing: {path.name}")
        return False
    try:
        df = pd.read_csv(path)
        ok, msg = condition_func(df)
        status = "PASS" if ok else "FAIL"
        print(f"[{status:4s}] {name:35s} | {msg}")
        return ok
    except Exception as e:
        print(f"[{'FAIL':4s}] {name:35s} | Exception: {e}")
        return False

def main():
    print("=" * 80)
    print("EXOAI-TESS — Final Verification & Parity Audit (Version 2)")
    print("=" * 80)

    results = []

    # 1. Cohorts
    def check_cohorts(df):
        r4 = df[df["cohort"] == "R4"].iloc[0]
        b2 = df[df["cohort"] == "B2 (remediated)"].iloc[0]
        ok = (r4["qc_passing_stars"] == 320 and r4["accepted_injections"] == 478 and
              b2["qc_passing_stars"] == 1039 and b2["controls_calibration"] == 539)
        return ok, f"R4 targets={r4['qc_passing_stars']}, R4 accepted={r4['accepted_injections']}, B2 remediated={b2['qc_passing_stars']}"
    results.append(verify_table("cohorts_v2.csv", TABLES_DIR / "cohorts_v2.csv", check_cohorts))

    # 2. Injection Design
    def check_inj(df):
        r4 = df[df["cohort"] == "R4"].iloc[0]
        ok = r4["n_injections"] == 478 and r4["depth_ppm_min"] > 0 and r4["depth_ppm_max"] > 1000.0
        return ok, f"R4 injections={r4['n_injections']}, realized depth range=[{r4['depth_ppm_min']:.1f}, {r4['depth_ppm_max']:.1f}] ppm"
    results.append(verify_table("injection_design_v2.csv", TABLES_DIR / "injection_design_v2.csv", check_inj))

    # 3. ML-A v2 Development
    def check_dev(df):
        cfg12 = df[df["config_id"] == "CFG-12"].iloc[0]
        ok = (cfg12["val_strict_top1_count"] == 113 and
              abs(cfg12["val_cand_auc"] - 0.7671) < 1e-4 and
              len(df) == 12)
        return ok, f"Configs={len(df)}, CFG-12 Top-1={cfg12['val_strict_top1_count']}/238, AUC={cfg12['val_cand_auc']}"
    results.append(verify_table("ml_a_v2_development_v2.csv", TABLES_DIR / "ml_a_v2_development_v2.csv", check_dev))

    # 4. Threshold Lineage
    def check_lineage(df):
        ok = len(df) == 4 and 0.755072 in df["threshold_value"].values and 0.887625 in df["threshold_value"].values
        return ok, f"Recorded {len(df)} historical/frozen decision thresholds"
    results.append(verify_table("threshold_lineage_v2.csv", TABLES_DIR / "threshold_lineage_v2.csv", check_lineage))

    # 5. Score Distributions
    def check_scores(df):
        max_all = df["max"].max()
        ok = max_all < 0.56 and len(df) == 7
        return ok, f"Cohorts={len(df)}, Universal score ceiling max={max_all:.6f} (< 0.56)"
    results.append(verify_table("score_distributions_v2.csv", TABLES_DIR / "score_distributions_v2.csv", check_scores))

    # 6. Detrending B1
    def check_det(df):
        ok = "bls_raw_strict_top1_pct" in df.columns and "depth_retention_ratio_alpha" in df.columns and len(df) == 8
        return ok, f"Grid rows={len(df)}, columns include raw recovery and depth retention ratio alpha"
    results.append(verify_table("detrending_b1_v2.csv", TABLES_DIR / "detrending_b1_v2.csv", check_det))

    # 7. Complementarity Ungated
    def check_comp_u(df):
        all3 = df[df["partition"] == "All Three Detectors"]["count"].iloc[0]
        none = df[df["partition"] == "Common Misses (None)"]["count"].iloc[0]
        bls_raw = df[df["partition"] == "BLS Raw Total"]["count"].iloc[0]
        ok = all3 == 148 and none == 185 and bls_raw == 261
        return ok, f"All3={all3}, None={none}, BLS Raw={bls_raw}, Total=478"
    results.append(verify_table("complementarity_ungated_v2.csv", TABLES_DIR / "complementarity_ungated_v2.csv", check_comp_u))

    # 8. Complementarity Gated
    def check_comp_g(df):
        bt = df[df["partition"] == "BLS + TLS Only"]["count"].iloc[0]
        mla = df[df["partition"] == "ML-A Gated Total"]["count"].iloc[0]
        none = df[df["partition"] == "Common Misses (None)"]["count"].iloc[0]
        ok = bt == 147 and mla == 0 and none == 264
        return ok, f"BLS+TLS={bt}, ML-A Gated={mla}, None={none}"
    results.append(verify_table("complementarity_gated_v2.csv", TABLES_DIR / "complementarity_gated_v2.csv", check_comp_g))

    # 9. 12 Unique ML-A Detections
    def check_uniq(df):
        ok = len(df) == 12 and (df["frontend_candidate_rank"] == 1).sum() == 1 and (df["frontend_candidate_rank"] > 1).sum() == 11
        return ok, f"Count={len(df)} unique detections (1 frontend rank 1, 11 promoted from ranks > 1)"
    results.append(verify_table("mla_12_unique_regenerated_v2.csv", TABLES_DIR / "mla_12_unique_regenerated_v2.csv", check_uniq))

    # 10. Four TLS False Alarm Controls
    def check_tls4(df):
        ok = len(df) == 4 and (df["toi_crossmatch"] == "NO_MATCH").all() and (df["tls_sde"] > 8.063254).all()
        return ok, f"Count={len(df)} controls, all SDE > 8.0633, pure measured facts"
    results.append(verify_table("tls_four_controls_v2.csv", TABLES_DIR / "tls_four_controls_v2.csv", check_tls4))

    # 11. Hypotheses Full
    def check_hyp(df):
        fh1 = df[df["hypothesis_id"] == "F-H1"].iloc[0]
        fh2 = df[df["hypothesis_id"] == "F-H2"].iloc[0]
        recomp = df[df["hypothesis_id"] == "RECOMP"].iloc[0]
        ok = (fh1["delta_pp"] == -36.1925 and fh2["delta_pp"] == -39.3305 and
              recomp["delta_pp"] == 3.1381 and "boot_ci_95" in df.columns)
        return ok, f"F-H1 delta={fh1['delta_pp']}%, F-H2 delta={fh2['delta_pp']}%, RECOMP delta=+{recomp['delta_pp']}%"
    results.append(verify_table("r4_hypotheses_full_v2.csv", TABLES_DIR / "r4_hypotheses_full_v2.csv", check_hyp))

    # 12. R4 Primary Endpoint
    def check_prim(df):
        bls_g = df[(df["operating_rule"] == "Gated Nominal 5% FAR") & (df["detector"] == "BLS")]["numerator"].iloc[0]
        tls_g = df[(df["operating_rule"] == "Gated Nominal 5% FAR") & (df["detector"] == "TLS")]["numerator"].iloc[0]
        mla_g = df[(df["operating_rule"] == "Gated Nominal 5% FAR") & (df["detector"] == "ML-A v2")]["numerator"].iloc[0]
        ok = bls_g == 173 and tls_g == 188 and mla_g == 0
        return ok, f"Gated 5% Strict: BLS={bls_g}, TLS={tls_g}, ML-A={mla_g}"
    results.append(verify_table("r4_primary_endpoint_v2.csv", TABLES_DIR / "r4_primary_endpoint_v2.csv", check_prim))

    # 13. R4 Ranking & Rank Changes
    def check_rank(df):
        raw_cap = df[df["category"] == "raw_top1_candidate_capture"]["count"].iloc[0]
        prom = df[df["category"] == "promotion_to_rank_1"]["count"].iloc[0]
        demo = df[df["category"] == "demotion_from_rank_1"]["count"].iloc[0]
        both = df[df["category"] == "both_correct_at_rank_1"]["count"].iloc[0]
        ok = raw_cap == 262 and prom == 23 and demo == 94 and both == 168
        return ok, f"Frontend Rank-1={raw_cap}, Promoted={prom}, Demoted={demo}, Both={both}"
    results.append(verify_table("r4_rank_changes_v2.csv", TABLES_DIR / "r4_rank_changes_v2.csv", check_rank))

    # 14. Post-Hoc B3 Sensitivity vs FAR
    def check_b3(df):
        mla_5 = df[(df["detector"] == "ML-A v2") & (df["target_far_pct"] == 5.0)].iloc[0]
        bls_5 = df[(df["detector"] == "BLS") & (df["target_far_pct"] == 5.0)].iloc[0]
        ok = mla_5["r4_recovered_count"] == 43 and bls_5["r4_recovered_count"] == 165
        return ok, f"At FAR 5%: ML-A={mla_5['r4_recovered_count']}/478 ({mla_5['r4_sensitivity_pct']:.2f}%), BLS={bls_5['r4_recovered_count']}/478 ({bls_5['r4_sensitivity_pct']:.2f}%)"
    results.append(verify_table("posthoc_b3_sensitivity_vs_far.csv", POSTHOC_DIR / "posthoc_b3_sensitivity_vs_far.csv", check_b3))

    # 15. All 7 Figures and Companion CSVs
    fig_ok = True
    for i in range(1, 8):
        png_p = FIG_DIR / f"fig{i}_*.png"
        csv_p = FIG_DIR / f"fig{i}_*.csv"
        found_png = list(FIG_DIR.glob(f"fig{i}_*.png"))
        found_csv = list(FIG_DIR.glob(f"fig{i}_*.csv"))
        if not (found_png and found_csv):
            fig_ok = False
            print(f"[{'FAIL':4s}] Figure {i} missing PNG or companion CSV")
    if fig_ok:
        print(f"[{'PASS':4s}] {'Figures 1 through 7 (300 dpi + CSV)':35s} | All 7 publication figures paired with source CSVs")
        results.append(True)
    else:
        results.append(False)

    # 16. Core R4 Bit-Level Counts
    df_unified = pd.read_csv(R4_UNIFIED)
    acc = df_unified[df_unified["attempt_status"] == "ACCEPTED"]
    b_g = (acc["bls_gated_strict_far005"]).sum()
    t_g = (acc["tls_gated_strict_far005"]).sum()
    m_g = (acc["mla_gated_strict_far005"]).sum()

    b_r = (acc["bls_strict_top1"]).sum()
    t_r = (acc["tls_strict_top1"]).sum()
    m_r = (acc["mla_strict_top1"]).sum()

    core_ok = (b_g == 173 and t_g == 188 and m_g == 0 and
               b_r == 261 and t_r == 232 and m_r == 191 and
               len(acc) == 478)
    status = "PASS" if core_ok else "FAIL"
    print(f"[{status:4s}] {'R4 Core Detection Counts':35s} | Gated: 173/188/0; Raw: 261/232/191; Total: 478")
    results.append(core_ok)

    # 17. 8-Detector Partition Concordance
    b_u = acc["bls_strict_top1"].values.astype(bool)
    t_u = acc["tls_strict_top1"].values.astype(bool)
    m_u = acc["mla_strict_top1"].values.astype(bool)
    p_all3 = (b_u & t_u & m_u).sum()
    p_bt = (b_u & t_u & ~m_u).sum()
    p_bm = (b_u & ~t_u & m_u).sum()
    p_m = (~b_u & ~t_u & m_u).sum()
    p_b = (b_u & ~t_u & ~m_u).sum()
    p_t = (~b_u & t_u & ~m_u).sum()
    p_tm = (~b_u & t_u & m_u).sum()
    p_none = (~b_u & ~t_u & ~m_u).sum()

    part_ok = (p_all3 == 148 and p_bt == 64 and p_bm == 19 and p_m == 12 and
               p_b == 30 and p_t == 8 and p_tm == 12 and p_none == 185)
    status = "PASS" if part_ok else "FAIL"
    print(f"[{status:4s}] {'R4 Detector Partition Parity':35s} | 148 / 64 / 19 / 12 / 30 / 8 / 12 / 185 (Sum = 478)")
    results.append(part_ok)

    # 18. Git Staged Cleanliness
    res = subprocess.run(["git", "diff", "--cached"], capture_output=True)
    staged_bytes = len(res.stdout)
    git_ok = (staged_bytes == 0)
    status = "PASS" if git_ok else "FAIL"
    print(f"[{status:4s}] {'Git Cached Diff (Staging)':35s} | {staged_bytes} bytes staged (strictly 0 required)")
    results.append(git_ok)

    print("=" * 80)
    all_pass = all(results)
    if all_pass:
        print("OVERALL VERIFICATION: 100% PASS (All 18 verification gates satisfied)")
    else:
        print("OVERALL VERIFICATION: FAILURES DETECTED")
    print("=" * 80)

if __name__ == "__main__":
    main()
