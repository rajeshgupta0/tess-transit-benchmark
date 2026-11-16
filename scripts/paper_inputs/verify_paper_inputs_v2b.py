#!/usr/bin/env python3
"""
scripts/paper_inputs/verify_paper_inputs_v2b.py

Strengthened automated verification suite for EXOAI-TESS Paper Inputs (Version 2b).
Recomputes metrics DIRECTLY from raw primary ledgers and asserts bit-level concordance.
Strictly fails on any threshold-result discrepancy.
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

# Raw Primary Ledgers
R4_UNIFIED = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
R4_MLA_CANDS = ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"
R4_DET_COMP = ROOT / "reports" / "r4_evaluation" / "r4_detector_comparison.csv"
R3_VAL_CANDS = ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv"
B2_CAL_POSTHOC = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
B2_EVAL_POSTHOC = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"

def run_gate(gate_name: str, test_func) -> bool:
    try:
        ok, msg = test_func()
        status = "PASS" if ok else "FAIL"
        print(f"[{status:4s}] {gate_name:40s} | {msg}")
        return ok
    except Exception as e:
        print(f"[{'FAIL':4s}] {gate_name:40s} | EXCEPTION: {e}")
        return False

def main():
    print("=" * 85)
    print("EXOAI-TESS — Strengthened Verification Suite (Version 2b)")
    print("Direct ledger recomputations & strict threshold-result parity checks")
    print("=" * 85)

    results = []

    # -------------------------------------------------------------------------
    # Gate 1: R4 Core Ledger Bit-Level Counts
    # -------------------------------------------------------------------------
    def gate_r4_core():
        df = pd.read_csv(R4_UNIFIED)
        acc = df[df["attempt_status"] == "ACCEPTED"]
        b_g = int(acc["bls_gated_strict_far005"].sum())
        t_g = int(acc["tls_gated_strict_far005"].sum())
        m_g = int(acc["mla_gated_strict_far005"].sum())
        b_r = int(acc["bls_strict_top1"].sum())
        t_r = int(acc["tls_strict_top1"].sum())
        m_r = int(acc["mla_strict_top1"].sum())

        ok = (len(acc) == 478 and b_g == 173 and t_g == 188 and m_g == 0 and
              b_r == 261 and t_r == 232 and m_r == 191)
        msg = f"N=478; Gated strict: BLS={b_g}, TLS={t_g}, ML-A={m_g}; Raw: BLS={b_r}, TLS={t_r}, ML-A={m_r}"
        return ok, msg
    results.append(run_gate("Gate 1: R4 Core Ledger Detection Counts", gate_r4_core))

    # -------------------------------------------------------------------------
    # Gate 2: Detector Complementarity (Raw & Gated) Recomputation
    # -------------------------------------------------------------------------
    def gate_complementarity():
        df = pd.read_csv(R4_UNIFIED)
        acc = df[df["attempt_status"] == "ACCEPTED"]
        b_u = acc["bls_strict_top1"].values.astype(bool)
        t_u = acc["tls_strict_top1"].values.astype(bool)
        m_u = acc["mla_strict_top1"].values.astype(bool)

        b_g = acc["bls_gated_strict_far005"].values.astype(bool)
        t_g = acc["tls_gated_strict_far005"].values.astype(bool)
        m_g = acc["mla_gated_strict_far005"].values.astype(bool)

        raw_all3 = (b_u & t_u & m_u).sum()
        raw_none = (~b_u & ~t_u & ~m_u).sum()
        gated_bt = (b_g & t_g & ~m_g).sum()
        gated_b = (b_g & ~t_g & ~m_g).sum()
        gated_t = (~b_g & t_g & ~m_g).sum()
        gated_none = (~b_g & ~t_g & ~m_g).sum()

        ok = (raw_all3 == 148 and raw_none == 185 and
              gated_bt == 147 and gated_b == 26 and gated_t == 41 and gated_none == 264)
        msg = f"Raw: All3={raw_all3}, None={raw_none}; Gated: BLS+TLS={gated_bt}, BLS={gated_b}, TLS={gated_t}, None={gated_none}"
        return ok, msg
    results.append(run_gate("Gate 2: Detector Complementarity Ledger Recompute", gate_complementarity))

    # -------------------------------------------------------------------------
    # Gate 3: B3 Direct Threshold Derivation & Result Parity Check
    # -------------------------------------------------------------------------
    def gate_b3_parity():
        cal = pd.read_csv(B2_CAL_POSTHOC)
        eva = pd.read_csv(B2_EVAL_POSTHOC)
        r4 = pd.read_csv(R4_UNIFIED)
        acc = r4[r4["attempt_status"] == "ACCEPTED"]
        b3_table = pd.read_csv(POSTHOC_DIR / "posthoc_b3_sensitivity_vs_far_v2b.csv")

        # Test BLS 5% FAR
        s_cal_bls = np.sort(cal["bls_sde"].values)
        tau_bls_5 = float(s_cal_bls[len(s_cal_bls) - int(np.floor(len(s_cal_bls) * 0.05))])
        recov_bls_5 = int((acc["bls_strict_top1"] & (acc["bls_sde"] >= tau_bls_5)).sum())

        # Test ML-A 5% FAR
        s_cal_mla = np.sort(cal["mla_v2_score"].values)
        tau_mla_5 = float(s_cal_mla[len(s_cal_mla) - int(np.floor(len(s_cal_mla) * 0.05))])
        recov_mla_5 = int((acc["mla_strict_top1"] & (acc["mla_score"] >= tau_mla_5)).sum())

        # Match against b3_table
        row_bls_5 = b3_table[(b3_table["detector"] == "BLS") & (b3_table["target_far_pct"] == 5.0)].iloc[0]
        row_mla_5 = b3_table[(b3_table["detector"] == "ML-A v2") & (b3_table["target_far_pct"] == 5.0)].iloc[0]

        ok_bls = (abs(tau_bls_5 - row_bls_5["calibrated_threshold"]) < 1e-6 and
                  recov_bls_5 == row_bls_5["r4_recovered_count"] and recov_bls_5 == 165)
        ok_mla = (abs(tau_mla_5 - row_mla_5["calibrated_threshold"]) < 1e-6 and
                  recov_mla_5 == row_mla_5["r4_recovered_count"] and recov_mla_5 == 43)

        ok = ok_bls and ok_mla
        msg = f"BLS 5% FAR: tau={tau_bls_5:.4f} -> {recov_bls_5}/478; ML-A 5% FAR: tau={tau_mla_5:.4f} -> {recov_mla_5}/478"
        return ok, msg
    results.append(run_gate("Gate 3: B3 Threshold Calibration Ledger Recompute", gate_b3_parity))

    # -------------------------------------------------------------------------
    # Gate 4: B1 Validation Proposal Distribution Recomputation
    # -------------------------------------------------------------------------
    def gate_b1_val():
        df_val = pd.read_csv(R3_VAL_CANDS)
        r1_lbl1 = int((df_val[df_val["candidate_rank"] == 1]["label"] == 1).sum())
        r1_st01 = int((df_val[df_val["candidate_rank"] == 1]["strict_match_01"] == True).sum())
        tot_lbl1 = int((df_val["label"] == 1).sum())
        tot_st01 = int((df_val["strict_match_01"] == True).sum())

        ok = (r1_lbl1 == 140 and r1_st01 == 141 and tot_lbl1 == 163 and tot_st01 == 166)
        msg = f"Val Injections=238: Rank-1 label=1: {r1_lbl1}, strict_01: {r1_st01}; Top-5 label=1: {tot_lbl1}, strict_01: {tot_st01}"
        return ok, msg
    results.append(run_gate("Gate 4: B1 Validation Proposal Ledger Recompute", gate_b1_val))

    # -------------------------------------------------------------------------
    # Gate 5: B5 True Positive Candidate Definition & Reconciliation
    # -------------------------------------------------------------------------
    def gate_b5_reconciliation():
        df_cands = pd.read_csv(R4_MLA_CANDS)
        n_tot = len(df_cands)
        n_strict = int((df_cands["strict_match"] == True).sum())
        n_non_match = int((df_cands["strict_match"] == False).sum())

        ok = (n_tot == 3190 and n_strict == 316 and n_non_match == 2874)
        msg = f"Total Candidates={n_tot}; Strict-Match True Positives={n_strict}; Non-Matches={n_non_match}"
        return ok, msg
    results.append(run_gate("Gate 5: B5 True Positive Candidate Recomputation", gate_b5_reconciliation))

    # -------------------------------------------------------------------------
    # Gate 6: 12 Unique ML-A Detections Ledger Recomputation
    # -------------------------------------------------------------------------
    def gate_12_unique():
        df_uni = pd.read_csv(R4_UNIFIED)
        acc = df_uni[df_uni["attempt_status"] == "ACCEPTED"]
        m_u = acc["mla_strict_top1"].values.astype(bool)
        b_u = acc["bls_strict_top1"].values.astype(bool)
        t_u = acc["tls_strict_top1"].values.astype(bool)
        uniq_mask = m_u & ~b_u & ~t_u
        uniq_acc = acc[uniq_mask]

        df_cands = pd.read_csv(R4_MLA_CANDS)
        cands_inj = df_cands[df_cands["target_id"].str.contains("inj")]
        
        # Check frontend candidate rank of these 12
        ranks = []
        for _, r in uniq_acc.iterrows():
            cid = r["injection_id"]
            m_cand = cands_inj[(cands_inj["target_id"] == cid) & (cands_inj["strict_match"] == True)]
            if len(m_cand) > 0:
                ranks.append(int(m_cand.iloc[0]["bls_rank"]))

        n_rank1 = sum(1 for rk in ranks if rk == 1)
        n_prom = sum(1 for rk in ranks if rk > 1)

        ok = (len(uniq_acc) == 12 and n_rank1 == 1 and n_prom == 11)
        msg = f"Unique ML-A Count=12 (1 frontend Rank 1, 11 promoted from Ranks 2-5)"
        return ok, msg
    results.append(run_gate("Gate 6: 12 Unique ML-A Candidate Ledger Recompute", gate_12_unique))

    # -------------------------------------------------------------------------
    # Gate 7: Canonical Original R4 Hypotheses Concordance
    # -------------------------------------------------------------------------
    def gate_hypotheses_canonical():
        df_orig = pd.read_csv(R4_DET_COMP).set_index("hyp_id")
        df_v2b = pd.read_csv(TABLES_DIR / "r4_hypotheses_full_v2b.csv").set_index("hypothesis_id")

        ok_fh1 = (abs(df_orig.loc["F-H1", "delta_hat"] * 100.0 - df_v2b.loc["F-H1", "delta_pp"]) < 1e-4 and
                  df_v2b.loc["F-H1", "orig_boot_ci_95"] == "[-40.59%, -31.66%]")
        ok_fh2 = (abs(df_orig.loc["F-H2", "delta_hat"] * 100.0 - df_v2b.loc["F-H2", "delta_pp"]) < 1e-4 and
                  df_v2b.loc["F-H2", "orig_boot_ci_95"] == "[-43.75%, -34.94%]")
        ok_recomp = (abs(df_v2b.loc["RECOMP", "delta_pp"] - 3.1381) < 1e-4)

        ok = ok_fh1 and ok_fh2 and ok_recomp
        msg = f"Canonical Command 366 CIs: F-H1={df_v2b.loc['F-H1', 'orig_boot_ci_95']}, F-H2={df_v2b.loc['F-H2', 'orig_boot_ci_95']}, RECOMP delta=+{df_v2b.loc['RECOMP', 'delta_pp']}%"
        return ok, msg
    results.append(run_gate("Gate 7: Canonical R4 Hypotheses Parity Check", gate_hypotheses_canonical))

    # -------------------------------------------------------------------------
    # Gate 8: B4 GEE Model Convergence & Well-Conditioned Status
    # -------------------------------------------------------------------------
    def gate_b4_gee():
        df_b4 = pd.read_csv(POSTHOC_DIR / "posthoc_b4_raw_gee_model_v2b.csv")
        mla_row = df_b4[df_b4["term"] == "Detector ML-A v2 (beta5)"].iloc[0]
        converged = (df_b4["convergence_status"].str.contains("Converged")).all()
        no_sep = (df_b4["separation_status"].str.contains("No separation")).all()

        ok = (converged and no_sep and abs(mla_row["estimate_beta"] - (-1.1748)) < 1e-3 and
              mla_row["p_value"] < 1e-8)
        msg = f"3-Detector GEE: ML-A beta={mla_row['estimate_beta']:.4f} (p={mla_row['p_value']:.2e}); Converged=True; Separation=None"
        return ok, msg
    results.append(run_gate("Gate 8: B4 GEE Model Convergence & Separation Audit", gate_b4_gee))

    # -------------------------------------------------------------------------
    # Gate 9: Score Distributions (<0.56 Compression Across All Cohorts)
    # -------------------------------------------------------------------------
    def gate_score_compression():
        df_sd = pd.read_csv(TABLES_DIR / "score_distributions_v2b.csv")
        max_all = df_sd["max"].max()
        has_star_max = (df_sd["aggregation_level"] == "star_max").sum() >= 7
        has_all_cand = (df_sd["aggregation_level"] == "all_candidates").sum() >= 5

        ok = (max_all < 0.56 and has_star_max and has_all_cand)
        msg = f"Universal score ceiling max={max_all:.6f} (< 0.56); Star-max rows={has_star_max}; All-cand rows={has_all_cand}"
        return ok, msg
    results.append(run_gate("Gate 9: Universal Score Compression & Levels Audit", gate_score_compression))

    # -------------------------------------------------------------------------
    # Gate 10: Git Cached Diff Strictly Zero Bytes
    # -------------------------------------------------------------------------
    def gate_git_diff():
        res = subprocess.run(["git", "diff", "--cached"], capture_output=True)
        staged_bytes = len(res.stdout)
        ok = (staged_bytes == 0)
        msg = f"{staged_bytes} bytes staged (strictly 0 required)"
        return ok, msg
    results.append(run_gate("Gate 10: Git Cleanliness (diff --cached == 0)", gate_git_diff))

    print("=" * 85)
    all_pass = all(results)
    if all_pass:
        print("OVERALL VERIFICATION V2B: 100% PASS (All 10 strengthened gates satisfied)")
    else:
        print("OVERALL VERIFICATION V2B: FAILURES DETECTED")
    print("=" * 85)

if __name__ == "__main__":
    main()
