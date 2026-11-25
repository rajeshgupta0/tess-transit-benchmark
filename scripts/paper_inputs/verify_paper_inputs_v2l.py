#!/usr/bin/env python3
"""
scripts/paper_inputs/verify_paper_inputs_v2l.py

Direct-ledger verification suite for Version 2l (*_v2l).
Every gate prints computed values, expected values, and exact tolerance.
Separates Gate 4A (Matched-5% floor expected 173/162/44) and Gate 4B (Nominal gated 173/188/0).
Gate 6 verifies F-D1 is strictly descriptive (delta_tau values, zero p-values).
Gate 7 verifies protocol_round vs v2h_floor differences.
Reports FAIL honestly if any gate fails.
"""

import hashlib
import importlib.metadata
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES_DIR = ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = ROOT / "reports" / "paper_inputs" / "posthoc"
R4_EVAL_CSV = ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"
B2_CAL_CSV = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
R4_CAL_DIAG_CSV = ROOT / "reports" / "r4_evaluation" / "r4_cal_control_diagnostic.csv"
R4_MLA_CANDS_CSV = ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def run_checks() -> bool:
    checks = []

    # Gate 1: Git staged diff
    res = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True, cwd=str(ROOT))
    cached_bytes = len(res.stdout.encode("utf-8"))
    checks.append((
        "Gate 1: Git Staged Diff",
        cached_bytes == 0,
        f"computed={cached_bytes} bytes | expected=0 bytes | tol=0 bytes"
    ))

    # Gate 2: Sealed protocol hashes
    expected_sealed = {
        "protocols/R4_Protocol.md": "1dc2caae803156ede3d938539f3d8f0316c2afc849f4b7640bedbb38c2da4467",
        "protocols/Metrics_Definitions.md": "62a8dc4eb3f730ee45571c06db7c1bfe28996f06f882a11a3eb387076cbde79c",
        "protocols/Statistical_Analysis_Plan.md": "61ad844505cd416452902432f5fd0d19ef5d3ff90167c3c5d679424a2beeae23",
        "artifacts/ml_a/weights-v2-selected/artifact.bin": "2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2",
        "artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin": "efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c",
    }
    n_match = 0
    mismatches = []
    for rel, exp_sha in expected_sealed.items():
        act = sha256_file(ROOT / rel)
        if act == exp_sha:
            n_match += 1
        else:
            mismatches.append(f"{rel}: {act[:12]}!={exp_sha[:12]}")
    checks.append((
        "Gate 2: Sealed Protocol Hashes",
        n_match == len(expected_sealed),
        f"computed={n_match}/{len(expected_sealed)} match (mismatches={mismatches}) | expected=5/5 | tol=0"
    ))

    # Load primary R4 ledger
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    n_acc = len(acc)
    n_hosts = int(acc["tic_id"].nunique())

    # Gate 3: Sample size & Raw Top-1
    raw_bls = int(acc["bls_strict_top1"].astype(bool).sum())
    raw_tls = int(acc["tls_strict_top1"].astype(bool).sum())
    raw_mla = int(acc["mla_strict_top1"].astype(bool).sum())
    g3_ok = (n_acc == 478) and (n_hosts == 160) and (raw_bls == 261) and (raw_tls == 232) and (raw_mla == 191)
    checks.append((
        "Gate 3: Sample Size & Raw Top-1",
        g3_ok,
        f"computed: N={n_acc}, M={n_hosts}, Raw BLS/TLS/ML-A={raw_bls}/{raw_tls}/{raw_mla} | expected: N=478, M=160, 261/232/191 | tol=0"
    ))

    # Gate 4A: Matched-5% Floor (protocol_round k_fa=round(539*0.05)=27)
    df_q = pd.read_csv(TABLES_DIR / "matched_far_quantile_dependence_v2l.csv")
    q5_pr = df_q[(df_q["quantile_rule"] == "protocol_round") & (np.isclose(df_q["target_far"], 0.05))].set_index("detector")
    m5_bls = int(q5_pr.loc["BLS", "r4_k_hits"])
    m5_tls = int(q5_pr.loc["TLS", "r4_k_hits"])
    m5_mla = int(q5_pr.loc["ML-A v2", "r4_k_hits"])

    # Direct recomputation from B2 cal
    df_cal = pd.read_csv(B2_CAL_CSV)
    k_pr = int(np.round(len(df_cal) * 0.05))
    t_bls_pr = float(np.sort(df_cal["bls_sde"].dropna().values)[len(df_cal) - k_pr])
    t_tls_pr = float(np.sort(df_cal["tls_sde"].dropna().values)[len(df_cal) - k_pr])
    t_mla_pr = float(np.sort(df_cal["mla_v2_score"].dropna().values)[len(df_cal) - k_pr])
    rec_bls = int((acc["bls_strict_top1"].astype(bool) & (acc["bls_sde"] >= t_bls_pr)).sum())
    rec_tls = int((acc["tls_strict_top1"].astype(bool) & (acc["tls_sde"] >= t_tls_pr)).sum())
    rec_mla = int((acc["mla_strict_top1"].astype(bool) & (acc["mla_score"] >= t_mla_pr)).sum())

    g4a_ok = (m5_bls == rec_bls == 173) and (m5_tls == rec_tls == 162) and (m5_mla == rec_mla == 44)
    checks.append((
        "Gate 4A: Matched-5% (protocol_round) Recovery",
        g4a_ok,
        f"computed table={m5_bls}/{m5_tls}/{m5_mla}, direct={rec_bls}/{rec_tls}/{rec_mla} | expected=173/162/44 | tol=0"
    ))

    # Gate 4B: Nominal Frozen Operating Point Gated Recovery (separate gate)
    nom_bls = int(acc["bls_gated_strict_far005"].astype(bool).sum())
    nom_tls = int(acc["tls_gated_strict_far005"].astype(bool).sum())
    nom_mla = int(acc["mla_gated_strict_far005"].astype(bool).sum())
    g4b_ok = (nom_bls == 173) and (nom_tls == 188) and (nom_mla == 0)
    checks.append((
        "Gate 4B: Nominal Frozen Operating Point Gated Recovery",
        g4b_ok,
        f"computed BLS/TLS/ML-A={nom_bls}/{nom_tls}/{nom_mla} | expected=173/188/0 | tol=0"
    ))

    # Gate 5: Re-ranking R4
    df_cands = pd.read_csv(R4_MLA_CANDS_CSV)
    injs = df_cands[df_cands["is_injection"] == True]
    fe_cnt, cnn_cnt, promo, demo = 0, 0, 0, 0
    for _, g in injs.groupby("target_id"):
        fe = bool(((g["bls_rank"] == 1) & (g["strict_match"] == True)).any())
        cnn = bool(((g["ml_a_rank"] == 1) & (g["strict_match"] == True)).any())
        fe_cnt += int(fe)
        cnn_cnt += int(cnn)
        promo += int(cnn and not fe)
        demo += int(fe and not cnn)
    g5_ok = (fe_cnt == 262) and (cnn_cnt == 191) and (promo == 23) and (demo == 94)
    checks.append((
        "Gate 5: R4 Re-ranking vs Frontend",
        g5_ok,
        f"computed frontend={fe_cnt}, cnn={cnn_cnt}, promo={promo}, demo={demo}, net={promo-demo} | expected=262/191/23/94/-71 | tol=0"
    ))

    # Gate 6: F-D1 Descriptive Domain Drift (no p-values, show delta_tau values)
    df_fd1 = pd.read_csv(TABLES_DIR / "f_d1_drift_v2l.csv")
    has_p_col = any("p_val" in c.lower() or c.lower() in ("p", "fisher_p", "p_value") for c in df_fd1.columns)
    df_r4_cal = pd.read_csv(R4_CAL_DIAG_CSV)
    max_dt_err = 0.0
    fd1_pr = df_fd1[df_fd1["quantile_method"].str.startswith("protocol_round")].set_index("detector")
    dt_vals = {}
    for det, r4_col, b2_col in [("BLS", "bls_max_sde", "bls_sde"), ("TLS", "tls_max_sde", "tls_sde"), ("ML-A v2", "mla_max_score", "mla_v2_score")]:
        r4s = np.sort(df_r4_cal[r4_col].dropna().values)
        b2s = np.sort(df_cal[b2_col].dropna().values)
        dt_comp = float(r4s[len(r4s) - int(np.round(len(r4s) * 0.05))] - b2s[len(b2s) - int(np.round(len(b2s) * 0.05))])
        dt_tab = float(fd1_pr.loc[det, "delta_tau_drift"])
        max_dt_err = max(max_dt_err, abs(dt_comp - dt_tab))
        dt_vals[det] = round(dt_tab, 6)
    g6_ok = (not has_p_col) and (max_dt_err < 1e-9)
    checks.append((
        "Gate 6: F-D1 Descriptive Domain Drift (No p-values)",
        g6_ok,
        f"computed protocol_round delta_tau={dt_vals}, max_err={max_dt_err:.2e}, has_p_col={has_p_col} | expected: no p-values, max_err < 1e-9"
    ))

    # Gate 7: Quantile Rule Comparison (protocol_round vs v2h_floor)
    q5_vf = df_q[(df_q["quantile_rule"] == "v2h_floor") & (np.isclose(df_q["target_far"], 0.05))].set_index("detector")
    bls_vf = int(q5_vf.loc["BLS", "r4_k_hits"])
    tls_vf = int(q5_vf.loc["TLS", "r4_k_hits"])
    mla_vf = int(q5_vf.loc["ML-A v2", "r4_k_hits"])
    d_bls, d_tls, d_mla = m5_bls - bls_vf, m5_tls - tls_vf, m5_mla - mla_vf
    pp_bls, pp_tls, pp_mla = d_bls / 478 * 100.0, d_tls / 478 * 100.0, d_mla / 478 * 100.0
    g7_ok = (
        (m5_bls == 173 and bls_vf == 165 and d_bls == 8 and abs(pp_bls - 1.67) < 0.01)
        and (m5_tls == 162 and tls_vf == 162 and d_tls == 0 and abs(pp_tls - 0.0) < 0.01)
        and (m5_mla == 44 and mla_vf == 43 and d_mla == 1 and abs(pp_mla - 0.21) < 0.01)
    )
    checks.append((
        "Gate 7: Quantile Rule Delta (protocol_round vs v2h_floor)",
        g7_ok,
        f"computed: BLS {m5_bls} vs {bls_vf} (diff={d_bls}, {pp_bls:.2f} pp), TLS {m5_tls} vs {tls_vf} (diff={d_tls}, {pp_tls:.2f} pp), ML-A {m5_mla} vs {mla_vf} (diff={d_mla}, {pp_mla:.2f} pp) | expected: 8(1.67pp), 0(0pp), 1(0.21pp) | tol=0 inj, 0.01 pp"
    ))

    # Gate 8: Pairwise Logit & Firth & Holm
    df_log = pd.read_csv(TABLES_DIR / "logit_pairwise_v2l.csv")
    df_holm = pd.read_csv(TABLES_DIR / "holm_family_v2l.csv")
    all_conv = bool(df_log["model_converged"].all())
    firth_min_p = float(df_log[df_log["term"].str.startswith("Firth")]["p_value"].min())
    ev_bm_fl_i = int(df_log[(df_log["contrast"] == "BLS vs ML-A v2") & (df_log["outcome"] == "Matched-5% (Floor)") & (df_log["specification"] == "Spec (i)")]["total_events"].iloc[0])
    ev_bm_fl_iii = int(df_log[(df_log["contrast"] == "BLS vs ML-A v2") & (df_log["outcome"] == "Matched-5% (Floor)") & (df_log["specification"] == "Spec (iii)")]["total_events"].iloc[0])
    ev_bm_cl_i = int(df_log[(df_log["contrast"] == "BLS vs ML-A v2") & (df_log["outcome"] == "Matched-5% (Ceil)") & (df_log["specification"] == "Spec (i)")]["total_events"].iloc[0])
    ev_bm_cl_iii = int(df_log[(df_log["contrast"] == "BLS vs ML-A v2") & (df_log["outcome"] == "Matched-5% (Ceil)") & (df_log["specification"] == "Spec (iii)")]["total_events"].iloc[0])
    ev_bt_cl_iii = int(df_log[(df_log["contrast"] == "BLS vs TLS") & (df_log["outcome"] == "Matched-5% (Ceil)") & (df_log["specification"] == "Spec (iii)")]["total_events"].iloc[0])
    g8_ok = (
        all_conv and firth_min_p > 0.0 and len(df_holm) == 27
        and ev_bm_fl_i == 217 and ev_bm_fl_iii == 201 and ev_bm_cl_i == 208 and ev_bm_cl_iii == 194 and ev_bt_cl_iii == 301
    )
    checks.append((
        "Gate 8: Pairwise Logit, Firth PLR, Holm Family",
        g8_ok,
        f"computed: conv={all_conv}, firth_min_p={firth_min_p:.3e}, holm_n={len(df_holm)}, events={ev_bm_fl_i}/{ev_bm_fl_iii}/{ev_bm_cl_i}/{ev_bm_cl_iii}/{ev_bt_cl_iii} | expected: True, >0, 27, 217/201/208/194/301 | tol=0"
    ))

    # Gate 9: Documentation & Lock File Sync
    pyproject_txt = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    readme_txt = (ROOT / "README.md").read_text(encoding="utf-8")
    lock_txt = (ROOT / "requirements-lock-build.txt").read_text(encoding="utf-8")
    wotan_meta = importlib.metadata.version("wotan")
    py_ok = 'pythonpath = ["src", "."]' in pyproject_txt
    lim_ok = "## 7. Limitations" in readme_txt
    dev_ok = "## 8. Known Deviations" in readme_txt
    wotan_ok = f"wotan=={wotan_meta}" in lock_txt
    g9_ok = py_ok and lim_ok and dev_ok and wotan_ok
    checks.append((
        "Gate 9: Documentation & Lock Sync",
        g9_ok,
        f"computed: pythonpath_dot={py_ok}, sec7_lim={lim_ok}, sec8_dev={dev_ok}, lock_wotan=={wotan_meta}={wotan_ok} | expected: all True | tol=exact"
    ))

    # Gate 10: Source Provenance Audit on all v2l tables
    n_refs, n_sha_ok, n_err = 0, 0, 0
    err_details = []
    for p in sorted(TABLES_DIR.glob("*_v2l.csv")):
        df_t = pd.read_csv(p)
        if "source_file" in df_t.columns and ("source_sha256" in df_t.columns or "sha256" in df_t.columns):
            sha_col = "source_sha256" if "source_sha256" in df_t.columns else "sha256"
            for _, row in df_t.iterrows():
                files = [x.strip() for x in str(row["source_file"]).split(";") if x.strip()]
                shas = [x.strip() for x in str(row[sha_col]).split(";") if x.strip()]
                if len(files) != len(shas):
                    n_err += 1
                    err_details.append(f"{p.name}: count mismatch")
                    continue
                for f_rel, s_exp in zip(files, shas):
                    n_refs += 1
                    fp = ROOT / f_rel
                    if not fp.is_file():
                        n_err += 1
                        err_details.append(f"{p.name}: missing {f_rel}")
                    else:
                        s_act = sha256_file(fp)
                        if s_act == s_exp.lower():
                            n_sha_ok += 1
                        else:
                            n_err += 1
                            err_details.append(f"{p.name}: sha mismatch {f_rel}")
    g10_ok = (n_refs > 0) and (n_err == 0)
    checks.append((
        "Gate 10: v2l Source Provenance Audit",
        g10_ok,
        f"computed: {n_sha_ok}/{n_refs} refs match SHA-256, errors={n_err} ({err_details[:3]}) | expected: errors=0 | tol=0"
    ))

    print("\n=========================================================================")
    print("      EXOAI-TESS PAPER INPUTS VERSION 2l VERIFICATION AUDIT")
    print("=========================================================================\n")
    all_ok = True
    for name, passed, detail in checks:
        tag = "[PASS]" if passed else "[FAIL]"
        if not passed:
            all_ok = False
        print(f"{tag} {name}")
        print(f"       {detail}\n")
    print("-------------------------------------------------------------------------")
    print("OVERALL RESULT:", "ALL GATES PASSED" if all_ok else "FAILED ON ONE OR MORE GATES")
    print("=========================================================================\n")
    return all_ok


if __name__ == "__main__":
    ok = run_checks()
    sys.exit(0 if ok else 1)
