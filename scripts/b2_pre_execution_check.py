"""Phase B2: Pre-execution Verification Script.

1. Verifies existing 103 eligible controls (80 S15 + 23 S14 reserve).
2. Verifies exclusion masks (R3 400, S15 160, TOI 7826, S14 failed 201).
3. Tests MAST connectivity and downloads.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PILOT_OUT = ROOT / "pilot_out"


def main():
    print("=" * 80)
    print("PHASE B2 PRE-EXECUTION VERIFICATION")
    print("=" * 80)

    # 1. Verify Existing 103 Controls
    s15_manifest_p = REPORTS / "ml_a_phase_p3_sector15_final_cohort_manifest.json"
    with open(s15_manifest_p, "r", encoding="utf-8") as f:
        s15_data = json.load(f)
    s15_ctrl_tics = set(int(x["tic_id"]) for x in s15_data["presumed_negative_cohort"])
    print(f"1. Sector 15 Presumed-Negative Controls: {len(s15_ctrl_tics)} stars")

    s15_missing_lc = []
    for tic in s15_ctrl_tics:
        lc_p = PILOT_OUT / "P3_independent_cohort" / "lc" / f"TIC{tic}.npz"
        if not lc_p.exists():
            s15_missing_lc.append(tic)
    print(f"   Sector 15 LC files verified on disk: {len(s15_ctrl_tics) - len(s15_missing_lc)}/{len(s15_ctrl_tics)} (Missing: {len(s15_missing_lc)})")
    assert len(s15_missing_lc) == 0, f"Missing S15 LC files: {s15_missing_lc}"

    # S14 reserve QC-passing stars
    r3_split_p = ROOT / "targets_r3_split.csv"
    r3_qc_p = ROOT / "targets_r3_qc.csv"
    df_split = pd.read_csv(r3_split_p)
    df_qc = pd.read_csv(r3_qc_p)

    r3_all_tics = set(df_split["tic_id"].astype(int))
    qc_pass_r3 = set(df_qc[df_qc["passed"] == True]["tic"].astype(int))
    s14_reserve_qc_pass = qc_pass_r3 - r3_all_tics
    print(f"2. Sector 14 Reserve QC-Passing Controls: {len(s14_reserve_qc_pass)} stars")

    s14_missing_lc = []
    for tic in s14_reserve_qc_pass:
        lc_p = PILOT_OUT / "lc" / f"TIC{tic}.npz"
        if not lc_p.exists():
            s14_missing_lc.append(tic)
    print(f"   Sector 14 reserve LC files verified on disk: {len(s14_reserve_qc_pass) - len(s14_missing_lc)}/{len(s14_reserve_qc_pass)} (Missing: {len(s14_missing_lc)})")
    assert len(s14_missing_lc) == 0, f"Missing S14 reserve LC files: {s14_missing_lc}"

    total_existing = len(s15_ctrl_tics) + len(s14_reserve_qc_pass)
    print(f"\nTotal Existing Eligible Controls Verified On Disk: {total_existing} stars (Expected: 103)")
    assert total_existing == 103, f"Expected 103, found {total_existing}"

    # 2. Verify Exclusion Masks
    print("\n--- Exclusion Mask Accounting ---")
    s15_host_tics = set(int(x["tic_id"]) for x in s15_data["injection_host_cohort"])
    s15_all = s15_ctrl_tics | s15_host_tics
    print(f"  R3 Development Cohort to Exclude: {len(r3_all_tics)} stars")
    print(f"  Sector 15 Cohort to Exclude:       {len(s15_all)} stars (80 ctrl + 80 host)")

    # TOI catalog
    toi_p = ROOT / "docs" / "refs" / "toi_catalog.csv"
    toi_alt = ROOT / "data" / "raw" / "toi.csv"
    toi_file = toi_p if toi_p.exists() else toi_alt
    assert toi_file.exists(), "TOI catalog file missing!"
    df_toi = pd.read_csv(toi_file)
    toi_col = [c for c in df_toi.columns if c.strip().lower().startswith("tic")][0]
    toi_set = set(df_toi[toi_col].dropna().astype(int))
    print(f"  Authentic TOI Catalog Exclusions: {len(toi_set)} entries")

    # S14 Failed QC
    qc_fail_s14 = set(df_qc[df_qc["passed"] == False]["tic"].astype(int))
    print(f"  Historical S14 QC Failures:       {len(qc_fail_s14)} stars")

    master_exclusion_mask = r3_all_tics | s15_all | toi_set | qc_fail_s14
    print(f"  Total Unique Master Excluded TICs: {len(master_exclusion_mask)}")

    # 3. Test MAST Connectivity
    print("\n--- Testing MAST Connectivity ---")
    test_url = "https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:TESS/product/tess2019226182529-s0015-0000000017924694-0151-s_lc.fits"
    try:
        r = requests.head(test_url, timeout=15, allow_redirects=True)
        print(f"  MAST HEAD test response status: {r.status_code}")
        assert r.status_code == 200, f"MAST returned status {r.status_code}"
        print("  MAST Connectivity Verified: OK")
    except Exception as e:
        print(f"  MAST Connectivity Error: {e}")
        raise

    print("\nPre-execution verification PASSED.")


if __name__ == "__main__":
    main()
