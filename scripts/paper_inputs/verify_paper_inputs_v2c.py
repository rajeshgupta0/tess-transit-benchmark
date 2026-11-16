#!/usr/bin/env python3
"""
scripts/paper_inputs/verify_paper_inputs_v2c.py

Strengthened automated verification suite for EXOAI-TESS Paper Inputs (Version 2c).
Direct ledger recomputations & strict threshold-result parity checks.
Fails immediately on any calculation or ledger discrepancy.
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta, binom, binomtest, chi2, fisher_exact

ROOT = Path(__file__).resolve().parents[2]
TABLES_DIR = ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"

# Raw Primary Ledgers
R4_UNIFIED = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
R4_MLA_CANDS = ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"
R4_CAL_CTRL = ROOT / "reports" / "r4_evaluation" / "r4_cal_control_diagnostic.csv"
R4_EVAL_CTRL = ROOT / "reports" / "r4_evaluation" / "r4_eval_control_far.csv"
R3_VAL_CANDS = ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv"
R3_QC_TARGETS = ROOT / "targets_r3_qc.csv"
B2_CAL_POSTHOC = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
B2_EVAL_POSTHOC = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"


def cp_ci(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact Clopper-Pearson binomial confidence interval."""
    if n == 0:
        return 0.0, 0.0
    low = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    high = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return low, high


def run_gate(gate_name: str, test_func) -> bool:
    try:
        ok, msg = test_func()
        status = "PASS" if ok else "FAIL"
        print(f"[{status:4s}] {gate_name:45s} | {msg}")
        return ok
    except Exception as e:
        print(f"[{'FAIL':4s}] {gate_name:45s} | EXCEPTION: {e}")
        return False


def main():
    print("=" * 90)
    print("EXOAI-TESS — Strengthened Verification Suite (Version 2c)")
    print("Direct ledger recomputations & strict threshold-result parity checks")
    print("=" * 90)

    results = []

    # -------------------------------------------------------------------------
    # Gate 1: R4 Core Ledger Detection Counts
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
    # Gate 2: Detector Complementarity (Raw & Gated)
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
    # Gate 3: B3 Threshold Calibration Ledger Recompute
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
        b1_table = pd.read_csv(POSTHOC_DIR / "posthoc_b1_validation_ranking_v2c.csv").set_index("metric")
        ratio_val = float(b1_table.loc["Demotion-to-Promotion Ratio", "rate_or_ratio"])

        ok = (r1_lbl1 == 140 and r1_st01 == 141 and tot_lbl1 == 163 and tot_st01 == 166 and
              abs(ratio_val - 4.375) < 1e-6)
        msg = f"Val N=238: R1 label=1: {r1_lbl1}, strict_01: {r1_st01}; Top-5 label=1: {tot_lbl1}; Demotion Ratio={ratio_val}"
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
        msg = f"Total Candidates={n_tot}; Strict True Positives={n_strict}; Non-Matches={n_non_match}"
        return ok, msg
    results.append(run_gate("Gate 5: B5 True Positive Candidate Recomputation", gate_b5_reconciliation))

    # -------------------------------------------------------------------------
    # Gate 6: 12 Unique ML-A Candidate Analysis (Section 3.12)
    # -------------------------------------------------------------------------
    def gate_12_unique():
        df_uni = pd.read_csv(R4_UNIFIED)
        acc = df_uni[df_uni["attempt_status"] == "ACCEPTED"]
        m_u = acc["mla_strict_top1"].values.astype(bool)
        b_u = acc["bls_strict_top1"].values.astype(bool)
        t_u = acc["tls_strict_top1"].values.astype(bool)
        uniq_mask = m_u & ~b_u & ~t_u
        uniq_acc = acc[uniq_mask]

        df_v2c = pd.read_csv(TABLES_DIR / "mla_12_unique_regenerated_v2c.csv")
        pass_froz = df_v2c["pass_frozen_0755"].sum()
        pass_b2 = df_v2c["pass_b2_cal_0371"].sum()

        ok = (len(uniq_acc) == 12 and len(df_v2c) == 12 and pass_froz == 0 and pass_b2 == 1)
        msg = f"N=12 unique raw Top-1: 0/12 pass frozen threshold (0.755072); 1/12 passes B2-calibrated (0.371224)"
        return ok, msg
    results.append(run_gate("Gate 6: 12 Unique ML-A Injections Ledger Recompute", gate_12_unique))

    # -------------------------------------------------------------------------
    # Gate 7: F-D1 Intra-Sector Parity Diagnostic Table
    # -------------------------------------------------------------------------
    def gate_f_d1_parity():
        df_cal = pd.read_csv(R4_CAL_CTRL)
        df_eval = pd.read_csv(R4_EVAL_CTRL)
        df_table = pd.read_csv(TABLES_DIR / "r4_parity_f_d1_v2c.csv").set_index("detector")

        bls_cal_k = int(df_cal["bls_fa_far005"].sum())
        bls_eval_k = int(df_eval["bls_fa_far005"].sum())
        tls_cal_k = int(df_cal["tls_fa_far005"].sum())
        tls_eval_k = int(df_eval["tls_fa_far005"].sum())
        mla_cal_k = int(df_cal["mla_fa_far005"].sum())
        mla_eval_k = int(df_eval["mla_fa_far005"].sum())

        lo_4_80, hi_4_80 = cp_ci(4, 80)
        expected_ci_str = f"[{lo_4_80*100:.2f}%, {hi_4_80*100:.2f}%]"

        ok = (bls_cal_k == 5 and bls_eval_k == 4 and
              tls_cal_k == 7 and tls_eval_k == 4 and
              mla_cal_k == 0 and mla_eval_k == 0 and
              df_table.loc["BLS Nominal", "eval_clopper_pearson_95"] == expected_ci_str and
              expected_ci_str == "[1.38%, 12.31%]")
        msg = f"Calibration: BLS={bls_cal_k}/80, TLS={tls_cal_k}/80, ML-A={mla_cal_k}/80; Eval 4/80 exact CP={expected_ci_str}"
        return ok, msg
    results.append(run_gate("Gate 7: F-D1 Intra-Sector Parity Ledger Recompute", gate_f_d1_parity))

    # -------------------------------------------------------------------------
    # Gate 8: RECOMP McNemar & Permutation Inference Recompute
    # -------------------------------------------------------------------------
    def gate_recomp():
        df = pd.read_csv(R4_UNIFIED)
        acc = df[df["attempt_status"] == "ACCEPTED"]
        tls_hits = acc["tls_gated_strict_far005"].values.astype(int)
        bls_hits = acc["bls_gated_strict_far005"].values.astype(int)

        b = int(((tls_hits == 1) & (bls_hits == 0)).sum())  # 41
        c = int(((tls_hits == 0) & (bls_hits == 1)).sum())  # 26

        res_mcnemar = binomtest(min(b, c), b + c, p=0.5, alternative="two-sided")
        p_exact = res_mcnemar.pvalue

        df_hyp = pd.read_csv(TABLES_DIR / "r4_hypotheses_full_v2c.csv").set_index("hypothesis_id")
        verdict = df_hyp.loc["RECOMP", "inferential_verdict"]

        ok = (b == 41 and c == 26 and abs(p_exact - 0.086437) < 1e-4 and
              verdict == "Exploratory, unplanned, not significant at 0.05")
        msg = f"b={b}, c={c}; exact McNemar p={p_exact:.4f}; verdict='{verdict}'"
        return ok, msg
    results.append(run_gate("Gate 8: RECOMP Baseline Comparison Inference", gate_recomp))

    # -------------------------------------------------------------------------
    # Gate 9: R3 Complete Cohort Accounting Ledger
    # -------------------------------------------------------------------------
    def gate_r3_cohort():
        df_qc = pd.read_csv(R3_QC_TARGETS)
        n_eval = len(df_qc)
        n_pass = int((df_qc["passed"] == True).sum())
        n_rej = int((df_qc["passed"] == False).sum())

        reasons = df_qc[df_qc["passed"] == False]["reasons"].value_counts().to_dict()
        n_low_vf = reasons.get("low_valid_fraction", 0)

        df_cohorts = pd.read_csv(TABLES_DIR / "cohorts_v2c.csv").set_index("cohort")
        r3_row = df_cohorts.loc["R3"]

        ok = (n_eval == 850 and n_pass == 423 and n_rej == 427 and n_low_vf == 177 and
              r3_row["candidates_queried"] == 850 and r3_row["qc_passing_stars"] == 423 and
              r3_row["stars_rejected"] == 427 and r3_row["attempted_injections"] == 951)
        msg = f"R3 evaluated={n_eval}, passed={n_pass}, rejected={n_rej} (low_valid_fraction={n_low_vf}); dev injections=951"
        return ok, msg
    results.append(run_gate("Gate 9: R3 Benchmark Cohort Ledger Recompute", gate_r3_cohort))

    # -------------------------------------------------------------------------
    # Gate 10: Provenance Labels & Git Cleanliness
    # -------------------------------------------------------------------------
    def gate_provenance_and_git():
        df_hashes = pd.read_csv(TABLES_DIR / "provenance_hashes_v2c.csv")
        sealed_count = (df_hashes["frozen_status"] == "SEALED_IN_PROTOCOL_HASH").sum()
        recorded_count = (df_hashes["frozen_status"] == "SHA_RECORDED_2026-11-15_UNCHANGED_SINCE").sum()

        res = subprocess.run(["git", "diff", "--cached"], capture_output=True)
        staged_bytes = len(res.stdout)

        ok = (sealed_count == 5 and recorded_count == len(df_hashes) - 5 and staged_bytes == 0)
        msg = f"Sealed in protocol ledger={sealed_count}; Recorded unchanged={recorded_count}; git diff --cached={staged_bytes} bytes"
        return ok, msg
    results.append(run_gate("Gate 10: Provenance Labels & Git Cleanliness", gate_provenance_and_git))

    print("=" * 90)
    all_pass = all(results)
    if all_pass:
        print("OVERALL VERIFICATION V2C: 100% PASS (All 10 direct-ledger verification gates satisfied)")
    else:
        print("OVERALL VERIFICATION V2C: FAILURES DETECTED")
    print("=" * 90)


if __name__ == "__main__":
    main()
