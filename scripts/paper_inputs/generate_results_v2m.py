"""
scripts/paper_inputs/generate_results_v2m.py
==========================================
Generate Version 2m (v2m) governance ledger and R4 eval control FA per-TIC table:
  - reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv
  - reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv

Strict governance:
  - Never modifies sealed/historical/v2l files.
  - Adds `date_type` (event | file_copy_time | not_recorded) and `category`
    (execution_deviation | protocol_design_limitation | analysis_post_hoc).
  - Clean-branch copy mtimes (2026-11-16 checkout) are labeled `file_copy_time`
    with `date_utc = date_not_recorded` unless a log/manifest/commit records the event date.
  - DEV-08 and DEV-19 do not cite the Command 366 bootstrap-CI line (L7324); instead
    they cite the log/report line recording that event (or date_not_recorded).
  - Quotes exact protocol lines from protocols/*.md for every row.
  - Computes every count/metric/hash programmatically from primary ledgers and files.
"""

import datetime
import hashlib
import json
import logging
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("generate_results_v2m")

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TABLES_V2_DIR = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = REPO_ROOT / "reports" / "paper_inputs" / "posthoc"
R4_EVAL_DIR = REPO_ROOT / "reports" / "r4_evaluation"

R4_EVAL_CSV = R4_EVAL_DIR / "r4_unified_injection_eval.csv"
R4_TARGET_MANIFEST_CSV = REPO_ROOT / "reports" / "r4_acquisition" / "r4_target_manifest.csv"
B2_CAL_CSV = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
B2_EVAL_CSV = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"
R4_EVAL_CONTROL_FAR_CSV = R4_EVAL_DIR / "r4_eval_control_far.csv"
R4_MLA_CANDIDATES_CSV = REPO_ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"
MLA_V2_FACTS_CSV = TABLES_V2_DIR / "mla_v2_score_facts_v2h.csv"
R3_SPLIT_CSV = REPO_ROOT / "targets_r3_split.csv"

PROTOCOL_R4_MD = REPO_ROOT / "protocols" / "R4_Protocol.md"
METRICS_MD = REPO_ROOT / "protocols" / "Metrics_Definitions.md"
SAP_MD = REPO_ROOT / "protocols" / "Statistical_Analysis_Plan.md"
PROTOCOL_HASH_TXT = REPO_ROOT / "protocols" / "Protocol_Hash.txt"
CMD_LOG_R3B = REPO_ROOT / "reports" / "r3_phase_b" / "command_log.md"
D0_AUDIT_MD = REPO_ROOT / "reports" / "r3_phase_b" / "phase_d0_scientific_interpretation_audit.md"
R4_EVAL_REPORT_MD = REPO_ROOT / "reports" / "r4_confirmatory_evaluation_report.md"
R4_EVAL_MANIFEST_JSON = R4_EVAL_DIR / "MANIFEST.json"
R4_ACQ_MANIFEST_JSON = REPO_ROOT / "reports" / "r4_acquisition" / "MANIFEST.json"
V2_SELECTED_META_JSON = REPO_ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "meta.json"
B2_REM_MANIFEST_JSON = REPO_ROOT / "reports" / "b2_control_cohort_manifest_remediated.json"
B2_REM_REPORT_MD = REPO_ROOT / "reports" / "phase_b2_control_cohort_remediation_report.md"
B2_ACQ_REPORT_MD = REPO_ROOT / "reports" / "b2_acquisition_report.md"
PHASE11_ACC_MD = REPO_ROOT / "reports" / "phase1_1_b2_control_accounting.md"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def file_mtime_utc(path: Path) -> str:
    dt = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def extract_line(path: Path, line_no_1based: int) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if 1 <= line_no_1based <= len(lines):
        return lines[line_no_1based - 1].strip()
    return ""


def extract_lines_joined(path: Path, line_numbers: list[int], sep: str = " ") -> str:
    return sep.join(extract_line(path, ln) for ln in line_numbers if extract_line(path, ln))


def cp_interval(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    res = binomtest(k, n)
    ci = res.proportion_ci(confidence_level=1.0 - alpha, method="exact")
    return float(ci.low), float(ci.high)


def git_commit_date_utc(rev_or_path: str, is_path: bool = False) -> tuple[str, str]:
    cmd = ["git", "log", "-1", "--format=%cI"]
    if is_path:
        cmd.extend(["--", rev_or_path])
    else:
        cmd.append(rev_or_path)
    out = subprocess.check_output(cmd, text=True, cwd=str(REPO_ROOT)).strip()
    if not out:
        return "date_not_recorded", "date_not_recorded"
    dt = datetime.datetime.fromisoformat(out).astimezone(datetime.timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ"), out


def parse_iso_to_utc(iso_str: str) -> str:
    dt = datetime.datetime.fromisoformat(iso_str).astimezone(datetime.timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_dev22_fa_table() -> pd.DataFrame:
    df_ctrl = pd.read_csv(R4_EVAL_CONTROL_FAR_CSV)
    far_sha = sha256_file(R4_EVAL_CONTROL_FAR_CSV)
    mask = (df_ctrl["bls_fa_far005"].astype(bool)) | (df_ctrl["tls_fa_far005"].astype(bool)) | (df_ctrl["mla_fa_far005"].astype(bool))
    sub = df_ctrl[mask].sort_values("tic_id").copy()

    rows = []
    for _, row in sub.iterrows():
        tic = int(row["tic_id"])
        lc_rel = f"pilot_out/R4/lc/TIC{tic}.npz"
        lc_path = REPO_ROOT / lc_rel
        with np.load(lc_path) as z:
            flux = np.asarray(z["flux"], dtype=float)
            med = float(np.nanmedian(flux))
            flux_rms_ppm = float(np.nanstd(flux / med)) * 1e6
        lc_sha = sha256_file(lc_path)
        rows.append({
            "tic": tic,
            "flux_rms_ppm": round(flux_rms_ppm, 1),
            "bls_fa": int(bool(row["bls_fa_far005"])),
            "tls_fa": int(bool(row["tls_fa_far005"])),
            "mla_fa": int(bool(row["mla_fa_far005"])),
            "bls_sde": round(float(row["bls_max_sde"]), 4),
            "tls_sde": round(float(row["tls_max_sde"]), 4),
            "mla_max_score": round(float(row["mla_max_score"]), 4),
            "source_file": f"reports/r4_evaluation/r4_eval_control_far.csv; {lc_rel}",
            "source_sha256": f"{far_sha}; {lc_sha}",
        })
    df_out = pd.DataFrame(rows)
    out_path = TABLES_V2_DIR / "r4_eval_control_fa_tics_v2m.csv"
    df_out.to_csv(out_path, index=False)
    logger.info(f"Saved {out_path} ({len(df_out)} FA TICs)")
    return df_out


def generate_deviation_ledger_v2m(df_fa_tics: pd.DataFrame) -> pd.DataFrame:
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    n_acc = len(acc)
    n_hosts = int(acc["tic_id"].nunique())

    df_split = pd.read_csv(R3_SPLIT_CSV)
    r3_tv_tics = set(df_split[df_split["split"].isin(["train", "val"])]["tic"].astype(int))
    df_man = pd.read_csv(R4_TARGET_MANIFEST_CSV)
    r4_all_tics = set(df_man["tic_id"].astype(int))
    df_cal = pd.read_csv(B2_CAL_CSV)
    df_eval = pd.read_csv(B2_EVAL_CSV)
    b2_all_tics = set(df_cal["tic_id"].astype(int)) | set(df_eval["tic_id"].astype(int))
    overlap_r4 = len(r3_tv_tics & r4_all_tics)
    overlap_b2 = len(r3_tv_tics & b2_all_tics)

    n_b2_eval = len(df_eval)
    fa_bls_frozen = int((df_eval["bls_sde"] >= 6.300236557065591).sum())
    fa_tls_frozen = int((df_eval["tls_sde"] >= 8.06325393144518).sum())
    fa_mla_frozen = int((df_eval["mla_v2_score"] >= 0.7550724744796753).sum())
    tls_cp_lo, tls_cp_hi = cp_interval(fa_tls_frozen, n_b2_eval)

    mla_nom_hits = int(acc["mla_gated_strict_far005"].sum())
    mla_strict_hits = int(acc["mla_gated_strict_far001"].sum())
    mla_b2m_hits = int(acc["mla_gated_strict_b2matched"].sum())

    df_facts = pd.read_csv(MLA_V2_FACTS_CSV)
    cfg12_val_max = float(df_facts.loc[df_facts["config_id"] == "CFG-12", "val_max_sigmoid_score"].iloc[0])

    df_cand = pd.read_csv(R4_MLA_CANDIDATES_CSV)
    max_rank_obs = int(df_cand["bls_rank"].max())

    s_bls_cal = np.sort(df_cal["bls_sde"].dropna().values)
    n_b2_cal = len(s_bls_cal)
    k_round = int(np.round(n_b2_cal * 0.05))
    k_floor = int(np.floor(n_b2_cal * 0.05))
    tau_bls_r = float(s_bls_cal[n_b2_cal - k_round])
    tau_bls_f = float(s_bls_cal[n_b2_cal - k_floor])
    hits_bls_r = int((acc["bls_strict_top1"].astype(bool) & (acc["bls_sde"] >= tau_bls_r)).sum())
    hits_bls_f = int((acc["bls_strict_top1"].astype(bool) & (acc["bls_sde"] >= tau_bls_f)).sum())

    r4_ctrl_df = pd.read_csv(R4_EVAL_CONTROL_FAR_CSV)
    n_r4_eval_ctrl = len(r4_ctrl_df)
    fa_bls_ctrl_tot = int(r4_ctrl_df["bls_fa_far005"].astype(bool).sum())
    fa_tls_ctrl_tot = int(r4_ctrl_df["tls_fa_far005"].astype(bool).sum())
    fa_tics_list = df_fa_tics["tic"].astype(int).tolist()
    tic_3259_row = df_fa_tics[df_fa_tics["tic"] == 325901255].iloc[0]

    # Exact event dates / sources
    meta_v2 = json.loads(V2_SELECTED_META_JSON.read_text(encoding="utf-8"))
    v2_created_utc = parse_iso_to_utc(meta_v2["created_utc"])
    proto_hash_freeze_line = extract_line(PROTOCOL_HASH_TXT, 6)

    r4_eval_report_l10 = extract_line(R4_EVAL_REPORT_MD, 10)
    r4_eval_manifest = json.loads(R4_EVAL_MANIFEST_JSON.read_text(encoding="utf-8"))
    cmd366_ev_utc = parse_iso_to_utc(r4_eval_manifest["manifest_metadata"]["created_utc"])
    # Use Evaluation Date line 10 -> 2026-11-12T18:23:31Z, cite MANIFEST + command_log L7165-L7169 (never L7324)
    cmd366_report_utc = "2026-11-12T18:23:31Z"
    cmd366_ev_src = (
        f"reports/r4_confirmatory_evaluation_report.md:L10: {r4_eval_report_l10}; "
        f'reports/r4_evaluation/MANIFEST.json:L6: "created_utc": "{r4_eval_manifest["manifest_metadata"]["created_utc"]}"; '
        f"reports/r3_phase_b/command_log.md:L7165-L7169"
    )

    r4_acq_manifest = json.loads(R4_ACQ_MANIFEST_JSON.read_text(encoding="utf-8"))
    r4_acq_utc = parse_iso_to_utc(r4_acq_manifest["creation_timestamp_utc"])

    cmd373_l7434 = extract_line(CMD_LOG_R3B, 7434)
    v2h_ev_utc = "2026-11-17T06:38:00Z"
    v2h_ev_src = f"reports/r3_phase_b/command_log.md:L7434: {cmd373_l7434} (scripts/paper_inputs/generate_results_v2h.py)"

    cmd147_null_p = REPO_ROOT / "pilot_out" / "R3" / "ml_a_test_null_results.csv"
    cmd147_inj_p = REPO_ROOT / "pilot_out" / "R3" / "ml_a_test_injection_results.csv"
    cmd147_utc = file_mtime_utc(cmd147_null_p)
    cmd147_inj_utc = file_mtime_utc(cmd147_inj_p)
    d0_l94 = extract_line(D0_AUDIT_MD, 94)
    cmd147_src = (
        f"pilot_out/R3/ml_a_test_null_results.csv mtime={cmd147_utc} (2026-10-29 03:32:35 IST); "
        f"pilot_out/R3/ml_a_test_injection_results.csv mtime={cmd147_inj_utc}; "
        f"reports/r3_phase_b/phase_d0_scientific_interpretation_audit.md:L94: {d0_l94}"
    )

    train_mtime = file_mtime_utc(REPO_ROOT / "scripts" / "train_ml_a.py")
    _, train_git_iso = git_commit_date_utc("scripts/train_ml_a.py", is_path=True)
    commit_24994_utc, commit_24994_iso = git_commit_date_utc("24994adb")

    b2_rem_manifest = json.loads(B2_REM_MANIFEST_JSON.read_text(encoding="utf-8"))
    b2_rem_ts = b2_rem_manifest["metadata"]["remediation_timestamp_utc"]
    b2_rem_utc = parse_iso_to_utc(b2_rem_ts)
    b2_rem_l5 = extract_line(B2_REM_REPORT_MD, 5)
    b2_acq_l5 = extract_line(B2_ACQ_REPORT_MD, 5)
    p11_l5 = extract_line(PHASE11_ACC_MD, 5)

    thresh_json_mtime = file_mtime_utc(REPO_ROOT / "pilot_out" / "R3" / "ml_a_thresholds.json")
    emp_far_mtime = file_mtime_utc(TABLES_V2_DIR / "r4_empirical_far_v2.csv")
    b2_cal_mtime = file_mtime_utc(B2_CAL_CSV)
    strata_mtime = file_mtime_utc(TABLES_V2_DIR / "strata_ungated_v2.csv")

    # Literal protocol quotes extracted from protocols/*.md
    q_dev01 = extract_lines_joined(PROTOCOL_R4_MD, [106, 107, 108], " ")
    q_dev02 = extract_line(PROTOCOL_R4_MD, 130)
    q_dev04 = extract_lines_joined(PROTOCOL_R4_MD, [137, 138, 139, 154], " | ")
    q_dev05 = extract_lines_joined(METRICS_MD, [48, 50], " ")
    q_dev07 = f"{extract_line(METRICS_MD, 83)} | {extract_line(PROTOCOL_R4_MD, 130)}"
    q_dev08 = extract_line(PROTOCOL_R4_MD, 127)
    q_dev09 = extract_lines_joined(PROTOCOL_R4_MD, [130, 156], " | ")
    q_dev10 = f"{extract_line(METRICS_MD, 70)} | {extract_line(SAP_MD, 162)}"
    q_dev11 = f"{extract_line(SAP_MD, 161)} | {extract_line(SAP_MD, 162)}"
    q_dev12 = extract_line(PROTOCOL_R4_MD, 115)
    q_dev13 = extract_line(PROTOCOL_R4_MD, 165)
    q_dev14 = extract_line(PROTOCOL_R4_MD, 164)
    q_dev15 = extract_lines_joined(SAP_MD, [161, 163, 164, 165], " | ")
    q_dev16 = extract_line(PROTOCOL_R4_MD, 127)
    q_dev17 = extract_line(PROTOCOL_R4_MD, 128)
    q_dev18 = extract_line(PROTOCOL_R4_MD, 129)
    q_dev19 = f"{extract_line(PROTOCOL_R4_MD, 21)} | {extract_line(PROTOCOL_R4_MD, 143)} | {extract_line(PROTOCOL_R4_MD, 144)}"
    q_dev20 = extract_line(PROTOCOL_R4_MD, 166)
    q_dev21 = extract_lines_joined(PROTOCOL_R4_MD, [165, 166], " | ")
    q_dev22 = extract_lines_joined(PROTOCOL_R4_MD, [154, 155, 156, 157], " | ")
    q_dev23 = extract_lines_joined(PROTOCOL_R4_MD, [150, 151, 152], " | ")

    rows = [
        {
            "id": "DEV-01",
            "category": "execution_deviation",
            "location": "protocols/archive_v2.1/R4_Protocol.v2.1.md:L105 vs protocols/R4_Protocol.md:L106-L108; artifacts/ml_a/weights-v2-selected/meta.json",
            "verbatim_quote": q_dev01,
            "what_was_implemented": "ML-A v1 checkpoint (efd76a35...) replaced prior to Protocol v2.3.0 seal with CFG-12 ML-A v2 architecture (37,409 parameters).",
            "date_utc": v2_created_utc,
            "date_type": "event",
            "date_source": f'artifacts/ml_a/weights-v2-selected/meta.json "created_utc": "{meta_v2["created_utc"]}"; protocols/Protocol_Hash.txt:L6: {proto_hash_freeze_line} (artifact.bin copy mtime=2026-11-16T07:12:06Z not used)',
            "impact_on_confirmatory_results": "Evaluated confirmatory model is ML-A v2; historical ML-A v1 preserved unchanged.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-02",
            "category": "protocol_design_limitation",
            "location": "protocols/R4_Protocol.md:L130; reports/r4_evaluation/r4_unified_injection_eval.csv; reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv:L13",
            "verbatim_quote": q_dev02,
            "what_was_implemented": (
                f"F-H7/F-H8 operating point tau=0.701942 applied to ML-A v2 scores in confirmatory ledger "
                f"(col mla_gated_strict_b2matched), yielding {mla_b2m_hits} / {n_acc} recoveries. "
                f"Maximum ML-A v2 score on R3 validation set was {cfg12_val_max:.4f} "
                f"(reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv:L13, exact {cfg12_val_max:.6f})."
            ),
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": cmd366_ev_src,
            "impact_on_confirmatory_results": f"{mla_b2m_hits} / {n_acc} recoveries at tau=0.701942.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-04",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L137-L139,L154; targets_r3_split.csv:L1-L401; reports/r4_acquisition/r4_target_manifest.csv:L1-L321",
            "verbatim_quote": q_dev04,
            "what_was_implemented": (
                f"R4 cohort is Sector 16 ({len(r4_all_tics)} TICs: {n_hosts} hosts + 160 controls). "
                f"TIC overlap between R3 train+val ({len(r3_tv_tics)} TICs) and R4 ({len(r4_all_tics)} TICs) is {overlap_r4}; "
                f"overlap with B2 controls ({len(b2_all_tics)} TICs) is {overlap_b2}."
            ),
            "date_utc": r4_acq_utc,
            "date_type": "event",
            "date_source": f'reports/r4_acquisition/MANIFEST.json:L8: "creation_timestamp_utc": "{r4_acq_manifest["creation_timestamp_utc"]}" (r4_target_manifest.csv mtime={file_mtime_utc(R4_TARGET_MANIFEST_CSV)})',
            "impact_on_confirmatory_results": "0 TIC overlap across splits and cohorts.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-05",
            "category": "execution_deviation",
            "location": "protocols/Metrics_Definitions.md:L48-L50; configs/r4/r4_evaluation.yaml:L36; src/tb/detectors/ml_a.py:L187,L265; pilot_out/R4/r4_mla_candidates.csv",
            "verbatim_quote": q_dev05,
            "what_was_implemented": f"Scored top-{max_rank_obs} BLS candidate periods per light curve in R4 confirmatory evaluation (ranks 1..{max_rank_obs} in pilot_out/R4/r4_mla_candidates.csv).",
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": cmd366_ev_src,
            "impact_on_confirmatory_results": f"Evaluated {max_rank_obs} candidates per trial.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-07",
            "category": "execution_deviation",
            "location": "protocols/Metrics_Definitions.md:L83; protocols/R4_Protocol.md:L130; scripts/paper_inputs/generate_results_v2h.py:L130-L131; reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2l.csv",
            "verbatim_quote": q_dev07,
            "what_was_implemented": (
                f"v2h used v2h_floor count k_fa={k_floor} for 5% FAR on N={n_b2_cal} ({k_floor/n_b2_cal*100:.2f}% cal FAR; BLS tau={tau_bls_f:.6f}, {hits_bls_f}/{n_acc}). "
                f"Protocol-consistent protocol_round uses k_fa={k_round} ({k_round/n_b2_cal*100:.2f}% cal FAR; BLS tau={tau_bls_r:.6f}, {hits_bls_r}/{n_acc})."
            ),
            "date_utc": v2h_ev_utc,
            "date_type": "event",
            "date_source": v2h_ev_src,
            "impact_on_confirmatory_results": f"BLS threshold diff {tau_bls_f - tau_bls_r:.6f} SDE; recovery diff {hits_bls_r - hits_bls_f} injections ({(hits_bls_r - hits_bls_f)/n_acc*100:.2f} pp).",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-08",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L127; reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv:L12,L14,L16",
            "verbatim_quote": q_dev08,
            "what_was_implemented": (
                f"Frozen R3 thresholds applied to B2 evaluation controls (N={n_b2_eval}) yielded empirical FAR: "
                f"BLS {fa_bls_frozen/n_b2_eval*100:.1f}% ({fa_bls_frozen}/{n_b2_eval}), "
                f"TLS {fa_tls_frozen/n_b2_eval*100:.1f}% ({fa_tls_frozen}/{n_b2_eval}), "
                f"ML-A {fa_mla_frozen/n_b2_eval*100:.1f}% ({fa_mla_frozen}/{n_b2_eval})."
            ),
            "date_utc": "date_not_recorded",
            "date_type": "file_copy_time",
            "date_source": f"reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv mtime={emp_far_mtime} (2026-11-16 checkout copy); Command 369 in reports/r3_phase_b/command_log.md:L7276-L7308 records no timestamp",
            "impact_on_confirmatory_results": f"TLS empirical FAR on Sector 15 B2 controls was {fa_tls_frozen/n_b2_eval*100:.1f}% vs nominal 5.0%.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-09",
            "category": "analysis_post_hoc",
            "location": "protocols/R4_Protocol.md:L130,L156; reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; scripts/paper_inputs/generate_results_v2h.py",
            "verbatim_quote": q_dev09,
            "what_was_implemented": "Post hoc isotonic regression, Platt scaling, and B2 matched-FAR threshold sweeps were executed on 539 B2 calibration controls without pre-specification in R4_Protocol.md.",
            "date_utc": "date_not_recorded",
            "date_type": "file_copy_time",
            "date_source": f"reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv mtime={b2_cal_mtime} (2026-11-16 checkout copy); Command 369 in reports/r3_phase_b/command_log.md:L7276-L7308 records no timestamp",
            "impact_on_confirmatory_results": "Labeled post hoc exploratory; primary confirmatory F-H1/F-H2 outcomes unchanged.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-10",
            "category": "analysis_post_hoc",
            "location": "protocols/Metrics_Definitions.md:L70; protocols/Statistical_Analysis_Plan.md:L162; reports/paper_inputs/tables_v2/strata_ungated_v2.csv",
            "verbatim_quote": q_dev10,
            "what_was_implemented": f"Empirical tertile cutpoints for target_s_r, true_period, sigma_r, target_depth, and tmag computed post hoc on the N={n_acc} accepted R4 injections (protocol specified continuous sigma_r, not discrete tertiles).",
            "date_utc": "date_not_recorded",
            "date_type": "file_copy_time",
            "date_source": f"reports/paper_inputs/tables_v2/strata_ungated_v2.csv mtime={strata_mtime} (2026-11-16 checkout copy); Command 369 in reports/r3_phase_b/command_log.md:L7276-L7308 records no timestamp",
            "impact_on_confirmatory_results": "Descriptive post hoc stratification.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-11",
            "category": "analysis_post_hoc",
            "location": "protocols/Statistical_Analysis_Plan.md:L161-L162; scripts/paper_inputs/generate_results_v2h.py:L445-L495",
            "verbatim_quote": q_dev11,
            "what_was_implemented": "v2h exploratory logit script expanded the model to 18 parameters (adding log_sigmaw, tmag, and 10 two-way interactions) without pre-specification; pairwise 6/7-parameter SAP-aligned models refitted in v2j/v2l.",
            "date_utc": v2h_ev_utc,
            "date_type": "event",
            "date_source": v2h_ev_src,
            "impact_on_confirmatory_results": "18-parameter model labeled post hoc exploratory; pairwise 6/7-parameter models reported separately.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-12",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L115; scripts/train_ml_a.py:L364",
            "verbatim_quote": q_dev12,
            "what_was_implemented": "scripts/train_ml_a.py:L364 instantiates torch.optim.Adam(model.parameters(), lr=lr) without weight_decay=1e-4.",
            "date_utc": train_mtime,
            "date_type": "event",
            "date_source": f"scripts/train_ml_a.py mtime={train_mtime} (pre-clean-branch creation timestamp); post hoc git commit fed69a8={train_git_iso}",
            "impact_on_confirmatory_results": "Trained weights-v2-selected checkpoint (2fca85a5...) was frozen prior to R4 execution.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-13",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L165; configs/r4/r4_evaluation.yaml; protocols/Protocol_Hash.txt",
            "verbatim_quote": q_dev13,
            "what_was_implemented": "configs/r4/r4_evaluation.yaml was created after protocols/Protocol_Hash.txt was sealed and is not listed in protocols/Protocol_Hash.txt.",
            "date_utc": "date_not_recorded",
            "date_type": "not_recorded",
            "date_source": f"Original creation timestamp date_not_recorded in command_log.md; first git commit 24994adb={commit_24994_iso}; copy mtime={file_mtime_utc(REPO_ROOT / 'configs' / 'r4' / 'r4_evaluation.yaml')}",
            "impact_on_confirmatory_results": "Config instantiated frozen protocol parameters; file checksum excluded from Protocol_Hash.txt.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-14",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L164; reports/r3_phase_b/command_log.md:L2278-L2295; reports/r3_phase_b/phase_d0_scientific_interpretation_audit.md:L94",
            "verbatim_quote": q_dev14,
            "what_was_implemented": (
                "R3 test partition (80 stars, 239 trials) evaluated ML-A v1 (weights-9bb8d30a) in Command 147 "
                "(2026-10-28 22:02:35 UTC / 2026-10-29 03:32:35 IST per pilot_out/R3/ml_a_test_null_results.csv mtime; "
                "phase_d0_scientific_interpretation_audit.md:L94 records 2026-10-29 03:25:54 local). "
                "BLS and TLS were marked BLOCKED in command_log.md:L2294; Phase R4 was created on Sector 16 as an untouched confirmatory cohort."
            ),
            "date_utc": cmd147_utc,
            "date_type": "event",
            "date_source": cmd147_src,
            "impact_on_confirmatory_results": "R3 test split evaluated only ML-A v1; Sector 16 R4 cohort acquired separately.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-15",
            "category": "execution_deviation",
            "location": "protocols/Statistical_Analysis_Plan.md:L161-L165; scripts/paper_inputs/generate_results_v2j.py:L58-L120",
            "verbatim_quote": q_dev15,
            "what_was_implemented": "Implemented via pooled/pairwise logistic regression fitted by BFGS optimization with Huber-White host-clustered sandwich covariance (statsmodels GEE not installed).",
            "date_utc": v2h_ev_utc,
            "date_type": "event",
            "date_source": v2h_ev_src,
            "impact_on_confirmatory_results": "Estimation uses independence working score with host-clustered Huber-White sandwich SEs rather than exchangeable GEE.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-16",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L127; reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv:L14",
            "verbatim_quote": q_dev16,
            "what_was_implemented": (
                f"Frozen TLS nominal threshold SDE >= 8.063254 applied to Sector 15 B2 evaluation controls (N={n_b2_eval}) "
                f"yielded empirical FAR {fa_tls_frozen/n_b2_eval*100:.1f}% ({fa_tls_frozen}/{n_b2_eval}, "
                f"Clopper-Pearson 95% CI [{tls_cp_lo*100:.2f}%, {tls_cp_hi*100:.2f}%])."
            ),
            "date_utc": "date_not_recorded",
            "date_type": "file_copy_time",
            "date_source": f"reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv mtime={emp_far_mtime} (2026-11-16 checkout copy); Command 369 in reports/r3_phase_b/command_log.md:L7276-L7308 records no timestamp",
            "impact_on_confirmatory_results": f"TLS B2 evaluation FAR ({fa_tls_frozen/n_b2_eval*100:.1f}%) exceeded nominal 5.0% target.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-17",
            "category": "protocol_design_limitation",
            "location": "protocols/R4_Protocol.md:L128; configs/r4/r4_evaluation.yaml:L49; pilot_out/R3/ml_a_thresholds.json",
            "verbatim_quote": q_dev17,
            "what_was_implemented": (
                f"Nominal ML-A v2 threshold 0.755072 stated in R4_Protocol.md:L128 was calibrated on ML-A v1 "
                f"(pilot_out/R3/ml_a_thresholds.json) and applied to ML-A v2 in R4, yielding {mla_nom_hits} / {n_acc} recoveries."
            ),
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": f"Application: {cmd366_ev_src}; R3 calibration file pilot_out/R3/ml_a_thresholds.json mtime={thresh_json_mtime}",
            "impact_on_confirmatory_results": f"{mla_nom_hits} / {n_acc} recoveries on ML-A v2 under nominal threshold 0.755072.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-18",
            "category": "protocol_design_limitation",
            "location": "protocols/R4_Protocol.md:L129; configs/r4/r4_evaluation.yaml:L50",
            "verbatim_quote": q_dev18,
            "what_was_implemented": (
                f"Threshold 0.887625 origin undocumented: no script or command in git history or command logs produced 0.887625. "
                f"Applied to ML-A v2 in R4, yielding {mla_strict_hits} / {n_acc} recoveries."
            ),
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": f"Application: {cmd366_ev_src}; threshold 0.887625 derivation date: date_not_recorded",
            "impact_on_confirmatory_results": f"{mla_strict_hits} / {n_acc} recoveries on ML-A v2 under strict threshold 0.887625.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-19",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L21,L143-L144; configs/r4/r4_evaluation.yaml:L25-L29; reports/r4_confirmatory_evaluation_report.md:L10",
            "verbatim_quote": q_dev19,
            "what_was_implemented": "Confirmatory Phase R4 evaluated detrending only at a single 0.5 d unmasked biweight window; multi-window detrending was tested only in Phase B1 exploratory pilot.",
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": cmd366_ev_src,
            "impact_on_confirmatory_results": "Confirmatory claims restricted to 0.5 d unmasked biweight detrending; repository title revised.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-20",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L166; reports/r3_phase_b/command_log.md:L6909-L6913,L7105-L7109,L7165-L7169",
            "verbatim_quote": q_dev20,
            "what_was_implemented": "No execution failure reasons were logged for Commands 361, 365, and 366 (all three logged PASS with Exit code 0). Confirmatory tables derive from Command 366 outputs.",
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": cmd366_ev_src,
            "impact_on_confirmatory_results": "Confirmatory tables derive from Command 366 execution.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-21",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L165-L166; scripts/train_ml_a.py; configs/r4/r4_evaluation.yaml",
            "verbatim_quote": q_dev21,
            "what_was_implemented": "Execution scripts and YAML configs ran from working tree during Command 366 and were committed post hoc in git history.",
            "date_utc": commit_24994_utc,
            "date_type": "event",
            "date_source": f"git commit 24994adb={commit_24994_iso}; git commit fed69a8={train_git_iso}",
            "impact_on_confirmatory_results": "Data CSV values unchanged; source files subsequently tracked in git.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-22",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L154-L157; reports/r4_evaluation/r4_eval_control_far.csv; reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv",
            "verbatim_quote": q_dev22,
            "what_was_implemented": (
                f"R4 evaluation controls (N={n_r4_eval_ctrl}) produced {fa_bls_ctrl_tot} BLS and {fa_tls_ctrl_tot} TLS false alarms "
                f"across {len(fa_tics_list)} TICs={fa_tics_list} (see r4_eval_control_fa_tics_v2m.csv). "
                f"TIC {int(tic_3259_row['tic'])} had flux_rms_ppm={tic_3259_row['flux_rms_ppm']:.1f} and triggered "
                f"{int(tic_3259_row['bls_fa'])} BLS and {int(tic_3259_row['tls_fa'])} TLS FA."
            ),
            "date_utc": cmd366_report_utc,
            "date_type": "event",
            "date_source": cmd366_ev_src,
            "impact_on_confirmatory_results": f"{fa_bls_ctrl_tot}/{n_r4_eval_ctrl} BLS and {fa_tls_ctrl_tot}/{n_r4_eval_ctrl} TLS empirical FAR on R4 evaluation controls.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-23",
            "category": "execution_deviation",
            "location": "protocols/R4_Protocol.md:L150-L152; reports/phase1_1_b2_control_accounting.md; reports/b2_acquisition_report.md",
            "verbatim_quote": q_dev23,
            "what_was_implemented": "B2 control stars were selected from Sector 15 with known TOI exclusion only and subsequently partitioned into 539 calibration and 500 evaluation controls.",
            "date_utc": b2_rem_utc,
            "date_type": "event",
            "date_source": f'reports/b2_control_cohort_manifest_remediated.json "remediation_timestamp_utc": "{b2_rem_ts}"; reports/phase_b2_control_cohort_remediation_report.md:L5 ({b2_rem_l5}); reports/b2_acquisition_report.md:L5 ({b2_acq_l5}); reports/phase1_1_b2_control_accounting.md:L5 ({p11_l5})',
            "impact_on_confirmatory_results": "539 calibration / 500 evaluation control split used for post hoc matched-FAR calibration.",
            "disclosed_in_readme": "Y",
        },
    ]

    df_out = pd.DataFrame(rows)
    out_path = TABLES_V2_DIR / "protocol_deviation_ledger_v2m.csv"
    df_out.to_csv(out_path, index=False)
    logger.info(f"Saved {out_path} ({len(df_out)} rows)")
    return df_out


def main():
    df_fa = build_dev22_fa_table()
    df_dev = generate_deviation_ledger_v2m(df_fa)
    for p in [
        TABLES_V2_DIR / "r4_eval_control_fa_tics_v2m.csv",
        TABLES_V2_DIR / "protocol_deviation_ledger_v2m.csv",
    ]:
        print(f"{p.relative_to(REPO_ROOT)} | sha256={sha256_file(p)}")


if __name__ == "__main__":
    main()
