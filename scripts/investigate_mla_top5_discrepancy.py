#!/usr/bin/env python3
"""
Forensic investigation of Sector 15 ML-A Top-5 recovery discrepancy (166/236 = 70.34% vs 148/236 = 62.71%).
"""
import json
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PILOT_OUT = ROOT / "pilot_out"

def main():
    print("=" * 80)
    print("FORENSIC INVESTIGATION: SECTOR 15 ML-A TOP-5 DISCREPANCY")
    print("=" * 80)

    # 1. Search for 148 and 166 in reports
    print("\n--- Searching for references in reports/ and pilot_out/ ---")
    patterns = [
        re.compile(r"148\s*/\s*236"),
        re.compile(r"62\.71%?"),
        re.compile(r"166\s*/\s*236"),
        re.compile(r"70\.34%?"),
    ]

    found_refs = []
    for ext in ["*.md", "*.json", "*.csv"]:
        for p in list(REPORTS.rglob(ext)) + list(PILOT_OUT.rglob(ext)):
            # Skip trial results csv itself to avoid clutter
            if p.name == "b1_detrending_trial_results.csv":
                continue
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                for line_no, line in enumerate(txt.splitlines(), 1):
                    for pat in patterns:
                        if pat.search(line):
                            found_refs.append((p.relative_to(ROOT), line_no, line.strip()))
                            break
            except Exception:
                pass

    print(f"Found {len(found_refs)} relevant lines:")
    for path, line_no, text in found_refs[:30]:
        print(f"  {path}:{line_no} -> {text[:100]}")

    # 2. Inspect original P3.6 artifacts in pilot_out/P3_independent_cohort/
    print("\n--- Inspecting P3.5/P3.6 Historical Sector 15 Artifacts ---")
    p3_mla_inj_p = PILOT_OUT / "P3_independent_cohort" / "ml_a_injection_results.csv"
    if p3_mla_inj_p.exists():
        df_p3 = pd.read_csv(p3_mla_inj_p)
        print(f"Loaded {p3_mla_inj_p}: {len(df_p3)} rows")
        print(f"Columns: {list(df_p3.columns)}")
        for col in df_p3.columns:
            if "top" in col.lower() or "strict" in col.lower() or "rec" in col.lower():
                print(f"  {col}: sum = {df_p3[col].sum() if df_p3[col].dtype == bool or df_p3[col].dtype == int else 'non-numeric'}")

    p3_metrics_p = PILOT_OUT / "P3_independent_cohort" / "ml_a_sector15_metrics.json"
    if p3_metrics_p.exists():
        with open(p3_metrics_p, "r", encoding="utf-8") as f:
            m = json.load(f)
        print(f"\nP3 Metrics JSON ({p3_metrics_p.name}):")
        print(json.dumps(m, indent=2))

    p3_comp_p = PILOT_OUT / "P3_independent_cohort" / "ml_a_bls_tls_comparison.csv"
    if p3_comp_p.exists():
        df_comp = pd.read_csv(p3_comp_p)
        print(f"\nP3 Comparison CSV ({p3_comp_p.name}): {len(df_comp)} rows")
        print(df_comp.to_string())

    # 3. Inspect Phase B1 results under biweight_0.5d_unmasked and oracle_masked
    print("\n--- Inspecting Phase B1 Ledger ---")
    b1_trials_p = REPORTS / "b1_detrending_trial_results.csv"
    df_b1 = pd.read_csv(b1_trials_p)
    df_b1_unm = df_b1[df_b1["config_name"] == "biweight_0.5d_unmasked"]
    df_b1_ora = df_b1[df_b1["config_name"] == "biweight_0.5d_oracle_masked"]

    print(f"B1 biweight_0.5d_unmasked (N = {len(df_b1_unm)}):")
    print(f"  BLS strict Top-1: {df_b1_unm['bls_strict_top1'].sum()} / {len(df_b1_unm)} ({df_b1_unm['bls_strict_top1'].mean()*100:.2f}%)")
    print(f"  BLS strict Top-5: {df_b1_unm['bls_strict_top5'].sum()} / {len(df_b1_unm)} ({df_b1_unm['bls_strict_top5'].mean()*100:.2f}%)")
    print(f"  TLS strict:       {df_b1_unm['tls_strict'].sum()} / {len(df_b1_unm)} ({df_b1_unm['tls_strict'].mean()*100:.2f}%)")
    print(f"  ML-A strict Top-1: {df_b1_unm['ml_a_strict_top1'].sum()} / {len(df_b1_unm)} ({df_b1_unm['ml_a_strict_top1'].mean()*100:.2f}%)")
    print(f"  ML-A strict Top-5: {df_b1_unm['ml_a_strict_top5'].sum()} / {len(df_b1_unm)} ({df_b1_unm['ml_a_strict_top5'].mean()*100:.2f}%)")

    print(f"\nB1 biweight_0.5d_oracle_masked (N = {len(df_b1_ora)}):")
    print(f"  BLS strict Top-1: {df_b1_ora['bls_strict_top1'].sum()} / {len(df_b1_ora)} ({df_b1_ora['bls_strict_top1'].mean()*100:.2f}%)")
    print(f"  TLS strict:       {df_b1_ora['tls_strict'].sum()} / {len(df_b1_ora)} ({df_b1_ora['tls_strict'].mean()*100:.2f}%)")
    print(f"  ML-A strict Top-1: {df_b1_ora['ml_a_strict_top1'].sum()} / {len(df_b1_ora)} ({df_b1_ora['ml_a_strict_top1'].mean()*100:.2f}%)")
    print(f"  ML-A strict Top-5: {df_b1_ora['ml_a_strict_top5'].sum()} / {len(df_b1_ora)} ({df_b1_ora['ml_a_strict_top5'].mean()*100:.2f}%)")

if __name__ == "__main__":
    main()

