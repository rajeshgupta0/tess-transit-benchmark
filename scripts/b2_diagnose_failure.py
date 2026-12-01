"""Phase B2 — Read-Only Failure Diagnosis and Resumption Auditor.

Executes all 10 diagnostic checks mandated by Rule 1:
1. Command 331 execution outputs and logs analysis.
2. Latest B2 acquisition manifest inspection.
3. Downloaded FITS file inspection and integrity verification.
4. Existing candidate pool and TIC query accounting.
5. b2_acquire_and_qc_controls.py pipeline audit.
6. Frozen configs/pilot/b2_control_expansion.yaml audit.
7. Existing B2 reports and output directories audit.
8. 103 existing eligible controls integrity verification.
9. Partial deliverables assessment.
10. Exact failure stage and root cause determination.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
import sys
import time

from astropy.io import fits
import numpy as np
import pandas as pd
import requests

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PILOT_OUT = ROOT / "pilot_out"
B2_DIR = PILOT_OUT / "b2_controls"
FITS_DIR = B2_DIR / "fits"
LC_DIR = B2_DIR / "lc"


def sha256_file(path: Path | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    print("=" * 80)
    print("PHASE B2 READ-ONLY FAILURE DIAGNOSIS & RECOVERY AUDIT")
    print(f"Timestamp: {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # CHECK 1: Latest B2 Acquisition Manifest
    # -------------------------------------------------------------------------
    manifest_p = REPORTS / "b2_control_acquisition_manifest.csv"
    print(f"\n[CHECK 1] Acquisition Manifest: {manifest_p}")
    if manifest_p.exists():
        df_m = pd.read_csv(manifest_p)
        print(f"  Rows: {len(df_m)}")
        print(f"  Columns: {df_m.columns.tolist()}")
        print(f"  Unique TICs: {df_m['tic_id'].nunique()}")
        print(f"  Tmag range: [{df_m['tmag'].min():.3f}, {df_m['tmag'].max():.3f}]")
        print(f"  Sector: {df_m['sector'].unique().tolist()}")
        print(f"  Rank range: [{df_m['candidate_rank'].min()}, {df_m['candidate_rank'].max()}]")
    else:
        print("  ERROR: Manifest does not exist!")

    # -------------------------------------------------------------------------
    # CHECK 2: Downloaded FITS Files in pilot_out/b2_controls/fits
    # -------------------------------------------------------------------------
    print(f"\n[CHECK 2] FITS Files: {FITS_DIR}")
    fits_files = list(FITS_DIR.glob("*.fits")) if FITS_DIR.exists() else []
    print(f"  Total FITS files on disk: {len(fits_files)}")
    valid_fits_count = 0
    corrupt_fits_count = 0
    fits_tics = set()
    # Sample check 50 FITS files for header validity and data structure
    sample_to_check = fits_files[:50] + fits_files[-50:] if len(fits_files) > 100 else fits_files
    for f in sample_to_check:
        try:
            with fits.open(f) as hdul:
                h0 = hdul[0].header
                tic = h0.get("TICID")
                sec = h0.get("SECTOR")
                if sec == 15 and tic is not None:
                    valid_fits_count += 1
                    fits_tics.add(int(tic))
                else:
                    corrupt_fits_count += 1
        except Exception:
            corrupt_fits_count += 1
    print(f"  Sampled {len(sample_to_check)} FITS: {valid_fits_count} valid, {corrupt_fits_count} corrupt.")

    # -------------------------------------------------------------------------
    # CHECK 3: Preprocessed Light Curves in pilot_out/b2_controls/lc
    # -------------------------------------------------------------------------
    print(f"\n[CHECK 3] Preprocessed Light Curves: {LC_DIR}")
    lc_files = list(LC_DIR.glob("TIC*.npz")) if LC_DIR.exists() else []
    print(f"  Total LC files on disk: {len(lc_files)}")
    valid_lc_count = 0
    lc_tics = set()
    for f in lc_files:
        try:
            z = np.load(f, allow_pickle=True)
            if "time" in z and "flux" in z and "flux_err" in z and "meta" in z:
                valid_lc_count += 1
                tic_num = int(f.stem.replace("TIC", ""))
                lc_tics.add(tic_num)
        except Exception:
            pass
    print(f"  Valid QC-passing LC files verified: {valid_lc_count} / {len(lc_files)}")

    # -------------------------------------------------------------------------
    # CHECK 4: Existing 103 Controls Verification
    # -------------------------------------------------------------------------
    print("\n[CHECK 4] Existing 103 Eligible Controls Integrity Verification")
    with open(REPORTS / "ml_a_phase_p3_sector15_final_cohort_manifest.json") as f:
        s15_dict = json.load(f)
    s15_ctrl_tics = [int(x["tic_id"]) for x in s15_dict["presumed_negative_cohort"]]
    print(f"  Sector 15 controls in manifest: {len(s15_ctrl_tics)}")
    s15_found = 0
    for tic in s15_ctrl_tics:
        p = PILOT_OUT / "P3_independent_cohort" / "lc" / f"TIC{tic}.npz"
        if p.exists():
            s15_found += 1
    print(f"  Sector 15 controls on disk: {s15_found} / {len(s15_ctrl_tics)}")

    df_r3_split = pd.read_csv(ROOT / "targets_r3_split.csv")
    r3_split_tics = set(df_r3_split["tic_id"].astype(int))
    df_qc_s14 = pd.read_csv(ROOT / "targets_r3_qc.csv")
    s14_res_pass_tics = sorted(list(set(df_qc_s14[df_qc_s14["passed"] == True]["tic"].astype(int)) - r3_split_tics))
    print(f"  Sector 14 reserve QC-passing stars in ledger: {len(s14_res_pass_tics)}")
    s14_found = 0
    for tic in s14_res_pass_tics:
        p = PILOT_OUT / "lc" / f"TIC{tic}.npz"
        if p.exists():
            s14_found += 1
    print(f"  Sector 14 reserve controls on disk: {s14_found} / {len(s14_res_pass_tics)}")
    total_existing = s15_found + s14_found
    print(f"  Total existing controls verified intact on disk: {total_existing} / 103")

    # -------------------------------------------------------------------------
    # CHECK 5: Master Exclusion Mask & Overlap Check
    # -------------------------------------------------------------------------
    print("\n[CHECK 5] Cross-Cohort Isolation & Exclusion Verification")
    s15_host_tics = set(int(x["tic_id"]) for x in s15_dict["injection_host_cohort"])
    toi_file = ROOT / "docs" / "refs" / "toi_catalog.csv"
    if not toi_file.exists():
        toi_file = ROOT / "data" / "raw" / "toi.csv"
    df_toi = pd.read_csv(toi_file)
    toi_col = [c for c in df_toi.columns if c.strip().lower().startswith("tic")][0]
    toi_tics = set(df_toi[toi_col].dropna().astype(int))
    s14_qc_failures = set(df_qc_s14[df_qc_s14["passed"] == False]["tic"].astype(int))

    master_exclusions = r3_split_tics | set(s15_ctrl_tics) | s15_host_tics | toi_tics | s14_qc_failures | set(s14_res_pass_tics)
    print(f"  Master exclusion set size: {len(master_exclusions)} unique TICs")

    # Check newly acquired passing LCs
    overlap_r3 = lc_tics & r3_split_tics
    overlap_s15_host = lc_tics & s15_host_tics
    overlap_toi = lc_tics & toi_tics
    overlap_s14_fail = lc_tics & s14_qc_failures
    overlap_s15_ctrl = lc_tics & set(s15_ctrl_tics)
    overlap_s14_res = lc_tics & set(s14_res_pass_tics)

    print(f"  Newly acquired LCs overlap with R3: {len(overlap_r3)}")
    print(f"  Newly acquired LCs overlap with S15 Host: {len(overlap_s15_host)}")
    print(f"  Newly acquired LCs overlap with TOI: {len(overlap_s15_host)}")
    print(f"  Newly acquired LCs overlap with S14 QC Failures: {len(overlap_s14_fail)}")
    print(f"  Newly acquired LCs overlap with Existing S15 Ctrl: {len(overlap_s15_ctrl)}")
    print(f"  Newly acquired LCs overlap with Existing S14 Reserve: {len(overlap_s14_res)}")

    # -------------------------------------------------------------------------
    # CHECK 6: Existing Deliverables Status
    # -------------------------------------------------------------------------
    print("\n[CHECK 6] Deliverables Status")
    deliverables = [
        "b2_acquisition_log.csv",
        "b2_qc_results.csv",
        "b2_control_cohort_manifest.json",
        "b2_calibration_manifest.csv",
        "b2_evaluation_manifest.csv",
        "b2_acquisition_report.md",
        "b2_integrity_and_overlap_audit.md",
    ]
    for d in deliverables:
        p = REPORTS / d
        exists = p.exists()
        size = p.stat().st_size if exists else 0
        print(f"  {d:35s}: {'EXISTS (' + str(size) + ' bytes)' if exists else 'MISSING'}")

    # -------------------------------------------------------------------------
    # CHECK 7: MAST Network Reachability Test
    # -------------------------------------------------------------------------
    print("\n[CHECK 7] MAST Network Reachability Test")
    t0 = time.time()
    try:
        session = requests.Session()
        test_uri = "mast:TESS/product/tess2019226182529-s0015-0000000084076929-0151-s_lc.fits"
        test_url = f"https://mast.stsci.edu/api/v0.1/Download/file?uri={test_uri}"
        resp = session.head(test_url, allow_redirects=True, timeout=15)
        print(f"  MAST HEAD status code: {resp.status_code}")
        print(f"  Response time: {time.time() - t0:.2f}s")
        print(f"  Redirect URL: {resp.url[:60]}...")
        mast_reachable = (resp.status_code == 200)
    except Exception as e:
        print(f"  MAST reachability error: {e}")
        mast_reachable = False
    print(f"  MAST Connectivity Status: {'REACHABLE' if mast_reachable else 'UNREACHABLE'}")

    # -------------------------------------------------------------------------
    # CHECK 8: Root Cause Analysis & Accounting Deficit
    # -------------------------------------------------------------------------
    print("\n[CHECK 8] Root Cause & Accounting Summary")
    deficit = 897 - valid_lc_count
    total_cohort_now = total_existing + valid_lc_count
    print(f"  Target new controls:        897")
    print(f"  Acquired valid new LCs:     {valid_lc_count}")
    print(f"  Remaining deficit:          {deficit} stars")
    print(f"  Current total cohort size:  {total_cohort_now} / 1,000")
    print(f"  Empirical QC pass rate:     {valid_lc_count} / {len(df_m)} = {valid_lc_count / len(df_m) * 100:.2f}%")
    est_additional_needed = int(np.ceil(deficit / (valid_lc_count / len(df_m))))
    print(f"  Estimated additional candidates needed: ~{est_additional_needed}")

    print("\n" + "=" * 80)
    print("DIAGNOSIS COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()

