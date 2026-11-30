#!/usr/bin/env python3
"""
scripts/paper_inputs/generate_results_v2q.py
==========================================
Build protocol_deviation_ledger_v2q.csv from protocol_deviation_ledger_v2p.csv
WITHOUT modifying v2m, v2o, or v2p outputs:
  - Appends DEV-25 (exploratory ML-B baseline evaluation under ML_B_Preregistration_v2p.md)
  - Computes summary counts dynamically from ml_b_r4_matched_far_v2p.csv and ml_b_r4_contrasts_v2p.csv
  - Uses file_mtime from ml_b_r4_matched_far_v2p.csv for date_utc/date_type
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import json
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LEDGER_V2P = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "protocol_deviation_ledger_v2p.csv"
LEDGER_V2Q = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "protocol_deviation_ledger_v2q.csv"
PROTOCOL_R4 = REPO_ROOT / "protocols" / "R4_Protocol.md"
MATCHED_FAR_CSV = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "ml_b_r4_matched_far_v2p.csv"
CONTRASTS_CSV = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "ml_b_r4_contrasts_v2p.csv"
META_JSON = REPO_ROOT / "artifacts" / "ml_b" / "r4_eval_run_metadata_v2p.json"
STAGE1_JSON = REPO_ROOT / "artifacts" / "ml_b" / "stage1_summary_v2p.json"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    proto_lines = PROTOCOL_R4.read_text(encoding="utf-8").splitlines()
    quote_l109 = proto_lines[108].strip()
    assert "Dual-branch 1D convolutional neural network" in quote_l109, f"Unexpected L109: {quote_l109!r}"

    meta = json.loads(META_JSON.read_text(encoding="utf-8"))
    stage1 = json.loads(STAGE1_JSON.read_text(encoding="utf-8"))

    with open(MATCHED_FAR_CSV, encoding="utf-8", newline="") as f:
        matched_rows = list(csv.DictReader(f))
    with open(CONTRASTS_CSV, encoding="utf-8", newline="") as f:
        contrast_rows = list(csv.DictReader(f))

    m5 = {r["detector"]: r for r in matched_rows if r["operating_point"] == "Matched 5.0% FAR"}
    raw1 = {r["detector"]: r for r in matched_rows if r["operating_point"] == "Raw Top-1"}
    c5 = {r["contrast"]: r for r in contrast_rows if float(r["target_far"]) == 0.05}

    mlb1_seed = stage1["selected_ml_b1_seed"]
    mlb0_seed = stage1["selected_ml_b0_seed"]
    c_mlb1_bls = c5["ML-B1 vs BLS"]
    c_mlb1_mla = c5["ML-B1 vs ML-A v2"]
    c_mlb1_mlb0 = c5["ML-B1 vs ML-B0"]

    mtime_dt = datetime.datetime.fromtimestamp(MATCHED_FAR_CSV.stat().st_mtime, tz=datetime.timezone.utc)
    mtime_iso = mtime_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    with open(LEDGER_V2P, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [r for r in reader if r["id"] != "DEV-25"]

    for r in rows:
        if r["id"] == "DEV-24":
            r["disclosed_in_readme"] = "Y"

    what_impl = (
        f"Exploratory post hoc ML-B ablation pre-registered in protocols/exploratory/ML_B_Preregistration_v2p.md "
        f"(commit {meta['prereg_commit'][:7]}, sha256 {meta['prereg_sha256'][:12]}...) prior to R4 access. "
        f"Only the pre-registration was committed before the R4 run; the ML-B training and evaluation scripts were "
        f"committed afterwards (a38949c), tied to the pre-registration by its SHA-256 in stage1_summary_v2p.json "
        f"and by the assertion in the evaluation script. "
        f"ML-B1 (TransitCNN + 8 TRAIN-standardized BLS features, R3-val selected seed {mlb1_seed}) and ML-B0 "
        f"(L2 LogisticRegression on 8 BLS features only, selected seed {mlb0_seed}) trained on R3 train/val (no R3-test/R4) "
        f"and evaluated once on R4 (N={m5['ML-B1']['n_total']}): matched-5% FAR (protocol_round, B2 N=539) recovered "
        f"ML-B1 {m5['ML-B1']['k_hits']}/{m5['ML-B1']['n_total']} ({float(m5['ML-B1']['rate_pct']):.2f}%), "
        f"ML-B0 {m5['ML-B0']['k_hits']}/{m5['ML-B0']['n_total']} ({float(m5['ML-B0']['rate_pct']):.2f}%), vs frozen "
        f"BLS {m5['BLS']['k_hits']}/{m5['BLS']['n_total']}, TLS {m5['TLS']['k_hits']}/{m5['TLS']['n_total']}, "
        f"ML-A v2 {m5['ML-A v2']['k_hits']}/{m5['ML-A v2']['n_total']} "
        f"(raw Top-1: ML-B1 {raw1['ML-B1']['k_hits']}, ML-B0 {raw1['ML-B0']['k_hits']}). "
        f"Matched-5% contrasts: ML-B1 vs ML-A v2 {float(c_mlb1_mla['delta_pp']):+.2f} pp (McNemar p={float(c_mlb1_mla['mcnemar_p']):.3e}); "
        f"ML-B1 vs BLS {float(c_mlb1_bls['delta_pp']):+.2f} pp (p={float(c_mlb1_bls['mcnemar_p']):.4f}); "
        f"ML-B1 vs ML-B0 {float(c_mlb1_mlb0['delta_pp']):+.2f} pp (p={float(c_mlb1_mlb0['mcnemar_p']):.4f})."
    )

    dev25 = {
        "id": "DEV-25",
        "category": "exploratory_analysis",
        "location": (
            "protocols/R4_Protocol.md:L109; protocols/exploratory/ML_B_Preregistration_v2p.md; "
            "scripts/train_ml_b_v2p.py; scripts/r4_evaluation/evaluate_ml_b_r4_v2p.py; "
            "reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv"
        ),
        "verbatim_quote": quote_l109,
        "what_was_implemented": what_impl,
        "date_utc": mtime_iso,
        "date_type": "file_mtime",
        "date_source": (
            f"reports/paper_inputs/tables_v2/ml_b_r4_matched_far_v2p.csv file mtime={mtime_iso}; "
            f"prereg commit {meta['prereg_commit']} ({meta['prereg_commit_iso']}); "
            f"r4_eval_run_metadata_v2p.json eval_utc={meta['eval_utc']}"
        ),
        "impact_on_confirmatory_results": (
            "Labeled EXPLORATORY (post hoc ablation); primary Phase R4 confirmatory outcomes "
            "(F-H1..F-H8) and frozen artifacts/ml_a/* unchanged."
        ),
        "disclosed_in_readme": "Y",
    }
    rows.append(dev25)

    with open(LEDGER_V2Q, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(r["category"] for r in rows)
    print(f"Wrote {LEDGER_V2Q.relative_to(REPO_ROOT)} | rows={len(rows)} | sha256={sha256_file(LEDGER_V2Q)}")
    print("Category counts:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
