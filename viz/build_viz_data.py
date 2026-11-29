"""
viz/build_viz_data.py
=====================
Reads ONLY git-tracked CSV/JSON/Markdown/protocol files in the repository and emits:
  - viz/data.js (`window.VIZ_DATA = ...;`)

Zero external URLs, zero CDN references, zero local absolute paths, zero hardcoded
narrative claims. Every caption, badge, and footer provenance hash comes directly
from the tracked repository artifacts.
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
VIZ_DIR = Path(__file__).resolve().parent

SOURCE_FILES = [
    "reports/r4_evaluation/r4_unified_injection_eval.csv",
    "reports/r4_evaluation/r4_detector_comparison.csv",
    "reports/r4_evaluation/r4_eval_control_far.csv",
    "reports/r4_evaluation/r4_cal_control_diagnostic.csv",
    "reports/paper_inputs/tables_v2/core_results_v2l.csv",
    "reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2l.csv",
    "reports/paper_inputs/tables_v2/matched_far_paired_quantile_v2l.csv",
    "reports/paper_inputs/tables_v2/sensitivity_curve_v2h.csv",
    "reports/paper_inputs/tables_v2/strata_matched5_v2k.csv",
    "reports/paper_inputs/tables_v2/strata_sigmar_within_sr_v2j.csv",
    "reports/paper_inputs/tables_v2/strata_ungated_v2.csv",
    "reports/paper_inputs/tables_v2/reranking_vs_frontend_v2i.csv",
    "reports/paper_inputs/tables_v2/logit_pairwise_v2l.csv",
    "reports/paper_inputs/tables_v2/holm_family_v2l.csv",
    "reports/paper_inputs/tables_v2/f_d1_drift_v2l.csv",
    "reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv",
    "reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv",
    "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv",
    "reports/paper_inputs/tables_v2/checked_no_deviations_v2l.csv",
    "reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv",
    "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv",
    "reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_b2matched_v2l.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_nominal_v2l.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2l.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_summary_v2l.json",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_baseline_parity_v2o.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_raw_v2o.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_detector_contrasts_v2o.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2o.csv",
    "reports/r4_evaluation/exploratory_detrending/r4_detrending_control_far_v2o.csv",
    "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv",
    "reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv",
    "reports/paper_inputs/tables_v2/ml_b_r4_contrasts_v2p.csv",
    "reports/paper_inputs/tables_v2/ml_b_reranking_vs_frontend_v2p.csv",
    "reports/paper_inputs/tables_v2/ml_b_per_seed_variability_v2p.csv",
    "reports/paper_inputs/tables_v2/ml_b_r4_control_far_v2p.csv",
    "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv",
    "protocols/R4_Protocol.md",
    "protocols/Metrics_Definitions.md",
    "protocols/Statistical_Analysis_Plan.md",
    "README.md",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def read_csv_records(rel_path: str) -> list[dict]:
    with open(REPO_ROOT / rel_path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def extract_readme_limitations() -> list[str]:
    lines = (REPO_ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    out = []
    in_lim = False
    for line in lines:
        if line.strip().startswith("## 7. Limitations"):
            in_lim = True
            continue
        if in_lim:
            if line.strip().startswith("---"):
                break
            if re.match(r"^\d+\.\s+\*\*", line.strip()):
                out.append(line.strip())
    return out


def extract_readme_title() -> str:
    first_line = (REPO_ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0]
    return first_line.lstrip("# ").strip()


def extract_protocol_glossary() -> list[dict]:
    def lines_range(rel: str, start: int, end: int) -> str:
        all_lines = (REPO_ROOT / rel).read_text(encoding="utf-8").splitlines()
        return "\n".join(all_lines[start - 1 : end]).strip()

    return [
        {
            "term": "Strict Top-1 Recovery & Tolerance",
            "source": "protocols/Metrics_Definitions.md:L16-L25",
            "quote": lines_range("protocols/Metrics_Definitions.md", 16, 25),
        },
        {
            "term": "Lenient Recovery (Harmonics 0.5x, 1x, 2x)",
            "source": "protocols/Metrics_Definitions.md:L30-L38",
            "quote": lines_range("protocols/Metrics_Definitions.md", 30, 38),
        },
        {
            "term": "Candidate Pool Capture & 3-Stage Forensic Funnel",
            "source": "protocols/Metrics_Definitions.md:L47-L58",
            "quote": lines_range("protocols/Metrics_Definitions.md", 47, 58),
        },
        {
            "term": "Photometric White Noise (sigma_w), Red Noise (sigma_r), & SNR (S_r)",
            "source": "protocols/Metrics_Definitions.md:L63-L75",
            "quote": lines_range("protocols/Metrics_Definitions.md", 63, 75),
        },
        {
            "term": "Empirical Star-Level FAR & Clopper-Pearson Exact CI",
            "source": "protocols/Metrics_Definitions.md:L81-L89",
            "quote": lines_range("protocols/Metrics_Definitions.md", 81, 89),
        },
        {
            "term": "Primary Confirmatory Hypotheses (F-H1, F-H2) & Pre-Specified Decision Rule",
            "source": "protocols/R4_Protocol.md:L43-L52; protocols/Statistical_Analysis_Plan.md:L98-L108",
            "quote": lines_range("protocols/R4_Protocol.md", 43, 52) + "\n\n" + lines_range("protocols/Statistical_Analysis_Plan.md", 98, 108),
        },
        {
            "term": "Confirmatory Detrending & Control Separation Governance",
            "source": "protocols/R4_Protocol.md:L142-L157",
            "quote": lines_range("protocols/R4_Protocol.md", 142, 157),
        },
        {
            "term": "SAP Section 4 Logistic GEE & Non-Equivalence Mandate",
            "source": "protocols/Statistical_Analysis_Plan.md:L159-L174",
            "quote": lines_range("protocols/Statistical_Analysis_Plan.md", 159, 174),
        },
    ]


def compute_score_distributions() -> list[dict]:
    df_r4 = pd.read_csv(REPO_ROOT / "reports/r4_evaluation/r4_unified_injection_eval.csv")
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"]
    df_b2_cal = pd.read_csv(REPO_ROOT / "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv")
    df_b2_eval = pd.read_csv(REPO_ROOT / "reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv")
    df_r4_eval_ctrl = pd.read_csv(REPO_ROOT / "reports/r4_evaluation/r4_eval_control_far.csv")
    df_r4_cal_ctrl = pd.read_csv(REPO_ROOT / "reports/r4_evaluation/r4_cal_control_diagnostic.csv")

    cohorts = [
        ("R4 Accepted Injections (Sector 16)", "N=478", acc["mla_score"].dropna().to_numpy(dtype=float), "reports/r4_evaluation/r4_unified_injection_eval.csv"),
        ("R4 Evaluation Controls (Sector 16)", "N=80", df_r4_eval_ctrl["mla_max_score"].dropna().to_numpy(dtype=float), "reports/r4_evaluation/r4_eval_control_far.csv"),
        ("R4 Calibration Controls (Sector 16)", "N=80", df_r4_cal_ctrl["mla_max_score"].dropna().to_numpy(dtype=float), "reports/r4_evaluation/r4_cal_control_diagnostic.csv"),
        ("B2 Calibration Controls (Sector 15)", "N=539", df_b2_cal["mla_v2_score"].dropna().to_numpy(dtype=float), "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv"),
        ("B2 Evaluation Controls (Sector 15)", "N=500", df_b2_eval["mla_v2_score"].dropna().to_numpy(dtype=float), "reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv"),
    ]
    out = []
    for name, n_label, arr, src in cohorts:
        out.append({
            "cohort": name,
            "n_label": n_label,
            "n": int(len(arr)),
            "min": float(np.min(arr)),
            "p05": float(np.percentile(arr, 5)),
            "q25": float(np.percentile(arr, 25)),
            "median": float(np.percentile(arr, 50)),
            "q75": float(np.percentile(arr, 75)),
            "p95": float(np.percentile(arr, 95)),
            "max": float(np.max(arr)),
            "gt_056": int(np.sum(arr >= 0.56)),
            "source_file": src,
        })
    return out


def compute_r4_cohort_summary() -> dict:
    df_r4 = pd.read_csv(REPO_ROOT / "reports/r4_evaluation/r4_unified_injection_eval.csv")
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"]
    rej = df_r4[df_r4["attempt_status"] != "ACCEPTED"]
    host_counts = acc.groupby("tic_id").size().value_counts().sort_index().to_dict()
    sigmar_zeros = int((acc["sigma_r"].astype(float) == 0.0).sum())
    sigmar_zero_tics = int(acc.loc[acc["sigma_r"].astype(float) == 0.0, "tic_id"].nunique())
    sr_lt_107 = acc[acc["target_s_r"].astype(float) < 10.7]
    return {
        "total_attempts": int(len(df_r4)),
        "accepted_injections": int(len(acc)),
        "rejected_injections": int(len(rej)),
        "unique_hosts": int(acc["tic_id"].nunique()),
        "hosts_with_3": int(host_counts.get(3, 0)),
        "hosts_with_2": int(host_counts.get(2, 0)),
        "hosts_with_1": int(host_counts.get(1, 0)),
        "sigma_r_zero_count": sigmar_zeros,
        "sigma_r_zero_pct": float(sigmar_zeros / len(acc) * 100.0),
        "sigma_r_zero_tics": sigmar_zero_tics,
        "sr_lt_107_n": int(len(sr_lt_107)),
        "sr_lt_107_bls_raw": int(sr_lt_107["bls_strict_top1"].astype(bool).sum()),
        "sr_lt_107_tls_raw": int(sr_lt_107["tls_strict_top1"].astype(bool).sum()),
        "sr_lt_107_mla_raw": int(sr_lt_107["mla_strict_top1"].astype(bool).sum()),
        "sr_lt_107_bls_nom": int(sr_lt_107["bls_gated_strict_far005"].astype(bool).sum()),
        "sr_lt_107_tls_nom": int(sr_lt_107["tls_gated_strict_far005"].astype(bool).sum()),
        "sr_lt_107_mla_nom": int(sr_lt_107["mla_gated_strict_far005"].astype(bool).sum()),
    }


def build_data() -> dict:
    hashes = {rel: sha256_file(REPO_ROOT / rel) for rel in SOURCE_FILES}
    short_hashes = {rel: sha[:12] for rel, sha in hashes.items()}

    detrend_summary = json.loads(
        (REPO_ROOT / "reports/r4_evaluation/exploratory_detrending/r4_detrending_summary_v2l.json").read_text(encoding="utf-8")
    )

    payload = {
        "metadata": {
            "title": extract_readme_title(),
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source_hashes": hashes,
            "source_short_hashes": short_hashes,
        },
        "limitations": extract_readme_limitations(),
        "glossary": extract_protocol_glossary(),
        "r4_cohort_summary": compute_r4_cohort_summary(),
        "score_distributions": compute_score_distributions(),
        "core_results": read_csv_records("reports/paper_inputs/tables_v2/core_results_v2l.csv"),
        "r4_detector_comparison": read_csv_records("reports/r4_evaluation/r4_detector_comparison.csv"),
        "matched_far_quantile": read_csv_records("reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2l.csv"),
        "matched_far_paired": read_csv_records("reports/paper_inputs/tables_v2/matched_far_paired_quantile_v2l.csv"),
        "sensitivity_curve": read_csv_records("reports/paper_inputs/tables_v2/sensitivity_curve_v2h.csv"),
        "strata_matched5": read_csv_records("reports/paper_inputs/tables_v2/strata_matched5_v2k.csv"),
        "strata_sigmar_within_sr": read_csv_records("reports/paper_inputs/tables_v2/strata_sigmar_within_sr_v2j.csv"),
        "strata_ungated": read_csv_records("reports/paper_inputs/tables_v2/strata_ungated_v2.csv"),
        "reranking_vs_frontend": read_csv_records("reports/paper_inputs/tables_v2/reranking_vs_frontend_v2i.csv"),
        "logit_pairwise": read_csv_records("reports/paper_inputs/tables_v2/logit_pairwise_v2l.csv"),
        "holm_family": read_csv_records("reports/paper_inputs/tables_v2/holm_family_v2l.csv"),
        "f_d1_drift": read_csv_records("reports/paper_inputs/tables_v2/f_d1_drift_v2l.csv"),
        "r4_empirical_far": read_csv_records("reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv"),
        "mla_v2_score_facts": read_csv_records("reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv"),
        "detrending_paired_b2matched": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_b2matched_v2l.csv"),
        "detrending_paired_nominal": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_nominal_v2l.csv"),
        "detrending_t14_bins": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2l.csv"),
        "detrending_summary": detrend_summary,
        "detrending_baseline_parity_v2o": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_baseline_parity_v2o.csv"),
        "detrending_sweep_recovery_v2o": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv"),
        "detrending_sweep_raw_v2o": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_raw_v2o.csv"),
        "detrending_detector_contrasts_v2o": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_detector_contrasts_v2o.csv"),
        "detrending_t14_bins_v2o": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2o.csv"),
        "detrending_control_far_v2o": read_csv_records("reports/r4_evaluation/exploratory_detrending/r4_detrending_control_far_v2o.csv"),
        "deviation_ledger": read_csv_records("reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2m.csv"),
        "deviation_ledger_v2o": read_csv_records("reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv"),
        "ml_b_r4_matched_far_v2p": read_csv_records("reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv"),
        "ml_b_r4_contrasts_v2p": read_csv_records("reports/paper_inputs/tables_v2/ml_b_r4_contrasts_v2p.csv"),
        "ml_b_reranking_vs_frontend_v2p": read_csv_records("reports/paper_inputs/tables_v2/ml_b_reranking_vs_frontend_v2p.csv"),
        "ml_b_per_seed_variability_v2p": read_csv_records("reports/paper_inputs/tables_v2/ml_b_per_seed_variability_v2p.csv"),
        "ml_b_r4_control_far_v2p": read_csv_records("reports/paper_inputs/tables_v2/ml_b_r4_control_far_v2p.csv"),
        "deviation_ledger_v2q": read_csv_records("reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv"),
        "checked_no_deviations": read_csv_records("reports/paper_inputs/tables_v2/checked_no_deviations_v2l.csv"),
        "r4_eval_control_fa_tics": read_csv_records("reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv"),
    }
    return payload


def main() -> None:
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_data()
    out_js = VIZ_DIR / "data.js"
    js_text = "// Auto-generated by viz/build_viz_data.py from tracked ledgers.\nwindow.VIZ_DATA = " + json.dumps(payload, indent=2) + ";\n"
    out_js.write_text(js_text, encoding="utf-8")
    print(f"Wrote {out_js.relative_to(REPO_ROOT)} ({len(js_text)} bytes, sha256={sha256_file(out_js)})")


if __name__ == "__main__":
    main()
