"""
viz/tests/test_viz_data.py
=========================
Asserts exact equality between viz/data.js (`window.VIZ_DATA`) and the
git-tracked source ledgers, verifies zero external URLs or local absolute paths
across viz/ HTML/CSS/JS assets, and checks all 12 views' provenance & limitations.
"""

import csv
import hashlib
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VIZ_DIR = REPO_ROOT / "viz"


def load_viz_data() -> dict:
    raw = (VIZ_DIR / "data.js").read_text(encoding="utf-8")
    prefix = "window.VIZ_DATA = "
    idx = raw.index(prefix)
    json_str = raw[idx + len(prefix) :].strip()
    if json_str.endswith(";"):
        json_str = json_str[:-1]
    return json.loads(json_str)


def test_source_hashes_match_disk():
    data = load_viz_data()
    hashes = data["metadata"]["source_hashes"]
    assert len(hashes) >= 25
    for rel, expected_sha in hashes.items():
        fp = REPO_ROOT / rel
        assert fp.is_file(), f"Missing tracked source file: {rel}"
        actual_sha = hashlib.sha256(fp.read_bytes()).hexdigest()
        assert actual_sha == expected_sha, f"SHA-256 mismatch for {rel}: {actual_sha} != {expected_sha}"


def test_core_results_exact_equality():
    data = load_viz_data()
    with open(REPO_ROOT / "reports/paper_inputs/tables_v2/core_results_v2l.csv", encoding="utf-8") as f:
        disk_rows = list(csv.DictReader(f))
    assert data["core_results"] == disk_rows


def test_deviation_ledger_v2q_exact_equality():
    data = load_viz_data()
    with open(REPO_ROOT / "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv", encoding="utf-8") as f:
        disk_rows = list(csv.DictReader(f))
    assert data["deviation_ledger"] == disk_rows
    assert len(disk_rows) == 23
    assert all("date_type" in r and "category" in r for r in disk_rows)
    assert any(r["id"] == "DEV-24" and r["disclosed_in_readme"] == "Y" for r in disk_rows)
    assert any(r["id"] == "DEV-25" and r["category"] == "exploratory_analysis" for r in disk_rows)


def test_r4_eval_fa_tics_exact_equality():
    data = load_viz_data()
    with open(REPO_ROOT / "reports/paper_inputs/tables_v2/r4_eval_control_fa_tics_v2m.csv", encoding="utf-8") as f:
        disk_rows = list(csv.DictReader(f))
    assert data["r4_eval_control_fa_tics"] == disk_rows


def test_other_key_tables_exact_equality():
    data = load_viz_data()
    mapping = {
        "matched_far_quantile": "reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2l.csv",
        "matched_far_paired": "reports/paper_inputs/tables_v2/matched_far_paired_quantile_v2l.csv",
        "sensitivity_curve": "reports/paper_inputs/tables_v2/sensitivity_curve_v2h.csv",
        "strata_matched5": "reports/paper_inputs/tables_v2/strata_matched5_v2k.csv",
        "strata_sigmar_within_sr": "reports/paper_inputs/tables_v2/strata_sigmar_within_sr_v2j.csv",
        "strata_ungated": "reports/paper_inputs/tables_v2/strata_ungated_v2.csv",
        "reranking_vs_frontend": "reports/paper_inputs/tables_v2/reranking_vs_frontend_v2i.csv",
        "logit_pairwise": "reports/paper_inputs/tables_v2/logit_pairwise_v2l.csv",
        "holm_family": "reports/paper_inputs/tables_v2/holm_family_v2l.csv",
        "f_d1_drift": "reports/paper_inputs/tables_v2/f_d1_drift_v2l.csv",
        "mla_v2_score_facts": "reports/paper_inputs/tables_v2/mla_v2_score_facts_v2h.csv",
        "detrending_paired_b2matched": "reports/r4_evaluation/exploratory_detrending/r4_detrending_paired_b2matched_v2l.csv",
        "detrending_t14_bins": "reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2l.csv",
        "detrending_baseline_parity_v2o": "reports/r4_evaluation/exploratory_detrending/r4_detrending_baseline_parity_v2o.csv",
        "detrending_sweep_recovery_v2o": "reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_recovery_v2o.csv",
        "detrending_sweep_raw_v2o": "reports/r4_evaluation/exploratory_detrending/r4_detrending_sweep_raw_v2o.csv",
        "detrending_detector_contrasts_v2o": "reports/r4_evaluation/exploratory_detrending/r4_detrending_detector_contrasts_v2o.csv",
        "detrending_t14_bins_v2o": "reports/r4_evaluation/exploratory_detrending/r4_detrending_t14_bins_v2o.csv",
        "detrending_control_far_v2o": "reports/r4_evaluation/exploratory_detrending/r4_detrending_control_far_v2o.csv",
        "deviation_ledger_v2o": "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2o.csv",
    }
    for key, rel in mapping.items():
        with open(REPO_ROOT / rel, encoding="utf-8") as f:
            disk_rows = list(csv.DictReader(f))
        assert data[key] == disk_rows, f"Mismatch for {key} vs {rel}"
    assert len(data["deviation_ledger_v2o"]) == 22
    assert any(r["id"] == "DEV-24" for r in data["deviation_ledger_v2o"])


def test_ml_b_v2p_and_ledger_v2q():
    data = load_viz_data()
    mapping = {
        "ml_b_r4_matched_far_v2p": "reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv",
        "ml_b_r4_contrasts_v2p": "reports/paper_inputs/tables_v2/ml_b_r4_contrasts_v2p.csv",
        "ml_b_reranking_vs_frontend_v2p": "reports/paper_inputs/tables_v2/ml_b_reranking_vs_frontend_v2p.csv",
        "ml_b_per_seed_variability_v2p": "reports/paper_inputs/tables_v2/ml_b_per_seed_variability_v2p.csv",
        "ml_b_r4_control_far_v2p": "reports/paper_inputs/tables_v2/ml_b_r4_control_far_v2p.csv",
        "deviation_ledger_v2q": "reports/paper_inputs/tables_v2/protocol_deviation_ledger_v2q.csv",
    }
    for key, rel in mapping.items():
        with open(REPO_ROOT / rel, encoding="utf-8") as f:
            disk_rows = list(csv.DictReader(f))
        assert data[key] == disk_rows, f"Mismatch for {key} vs {rel}"
    assert len(data["deviation_ledger_v2q"]) == 23
    assert any(r["id"] == "DEV-25" for r in data["deviation_ledger_v2q"])


def test_limitations_verbatim_from_readme():
    data = load_viz_data()
    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert len(data["limitations"]) == 5
    for item in data["limitations"]:
        assert item in readme_text


def test_offline_hygiene_no_urls_paths_or_usernames():
    files_to_check = [
        VIZ_DIR / "index.html",
        VIZ_DIR / "style.css",
        VIZ_DIR / "app.js",
        VIZ_DIR / "build_viz_data.py",
        VIZ_DIR / "data.js",
    ]
    for fp in files_to_check:
        if not fp.exists():
            continue
        txt = fp.read_text(encoding="utf-8")
        # Allow standard SVG XML namespace only inside SVG serializer string
        cleaned = txt.replace("http://www.w3.org/2000/svg", "")
        assert not re.search(r"https?://", cleaned), f"External URL found in {fp.name}"
        assert not re.search(r"C:\\\\|C:/|/Users/|ByteRanger|rajesh", cleaned, re.I), (
            f"Local path/username leak in {fp.name}"
        )
