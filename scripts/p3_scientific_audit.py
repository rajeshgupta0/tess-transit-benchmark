"""Phase P3 Scientific Correction — Read-Only Metadata & Cohort Overlap Audit.

Audits:
1. Detailed metadata of all 624 local light curves (keys, sectors, cameras, CCDs, time, quality).
2. Historical TIC identity across R1, R2, R3, local pool, and checks for Sector 15 candidate targets.
3. Official TESS sector pointing metadata (Sector 14 vs Sector 15).
4. Frozen threshold provenance verification.
"""
from __future__ import annotations

import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(".")


def audit_local_light_curves() -> pd.DataFrame:
    """Inspect metadata of all 624 local light curves in pilot_out/lc/."""
    lc_dir = ROOT / "pilot_out" / "lc"
    files = sorted(list(lc_dir.glob("TIC*.npz")))
    print(f"Auditing {len(files)} light curve files in {lc_dir}...")

    # Load QC and Selected tables for cross-referencing
    qc_file = ROOT / "targets_r3_qc.csv"
    sel_file = ROOT / "targets_r3_selected.csv"
    qc_df = pd.read_csv(qc_file) if qc_file.exists() else pd.DataFrame()
    sel_df = pd.read_csv(sel_file) if sel_file.exists() else pd.DataFrame()

    qc_map = {}
    if not qc_df.empty and "tic" in qc_df.columns:
        for _, row in qc_df.iterrows():
            qc_map[int(row["tic"])] = row.to_dict()

    sel_map = {}
    if not sel_df.empty and "tic" in sel_df.columns:
        for _, row in sel_df.iterrows():
            sel_map[int(row["tic"])] = row.to_dict()

    records = []
    all_keys_observed = set()

    for f in files:
        tic = int(f.stem.replace("TIC", ""))
        size = f.stat().st_size
        data = np.load(f, allow_pickle=True)
        keys = list(data.keys())
        all_keys_observed.update(keys)

        time = data["time"] if "time" in data else np.array([])
        flux = data["flux"] if "flux" in data else np.array([])
        has_flux_err = "flux_err" in data
        has_cadence = "cadenceno" in data
        has_quality = "quality" in data

        # Check internal scalar or array metadata if present
        meta_dict = {}
        if "meta" in data:
            try:
                raw_m = str(data["meta"])
                if raw_m.startswith("{"):
                    meta_dict = json.loads(raw_m)
            except Exception:
                pass

        sector_npz = meta_dict.get("sector")
        camera_npz = meta_dict.get("camera")
        ccd_npz = meta_dict.get("ccd")
        ra_npz = meta_dict.get("ra")
        dec_npz = meta_dict.get("dec")
        tmag_npz = meta_dict.get("tmag")
        teff_npz = meta_dict.get("teff")
        radius_npz = meta_dict.get("radius")
        logg_npz = meta_dict.get("logg")
        crowdsap_npz = meta_dict.get("crowdsap")

        qc_row = qc_map.get(tic, {})
        sel_row = sel_map.get(tic, {})

        rec = {
            "tic": tic,
            "file_name": f.name,
            "file_size_bytes": size,
            "npz_keys": ";".join(keys),
            "n_cadences": len(time),
            "time_start_bjd": float(time[0]) if len(time) > 0 else np.nan,
            "time_end_bjd": float(time[-1]) if len(time) > 0 else np.nan,
            "time_span_days": float(time[-1] - time[0]) if len(time) > 0 else np.nan,
            "has_flux": len(flux) > 0,
            "has_flux_err": has_flux_err,
            "has_cadence": has_cadence,
            "has_quality": has_quality,
            "sector_in_meta": sector_npz,
            "camera_in_meta": camera_npz,
            "ccd_in_meta": ccd_npz,
            "tmag_in_meta": tmag_npz,
            "teff_in_meta": teff_npz,
            "radius_in_meta": radius_npz,
            "logg_in_meta": logg_npz,
            "crowdsap_in_meta": crowdsap_npz,
            "qc_sector": qc_row.get("sector", np.nan),
            "qc_camera": qc_row.get("camera", np.nan),
            "qc_ccd": qc_row.get("ccd", np.nan),
            "qc_ra": qc_row.get("ra", np.nan),
            "qc_dec": qc_row.get("dec", np.nan),
            "qc_tmag": qc_row.get("tmag", np.nan),
            "qc_passed": qc_row.get("passed", np.nan),
            "is_selected": tic in sel_map,
        }
        records.append(rec)

    audit_df = pd.DataFrame(records)
    out_csv = ROOT / "reports" / "ml_a_phase_p3_sector_metadata_audit.csv"
    audit_df.to_csv(out_csv, index=False)
    print(f"Saved sector metadata audit to {out_csv} ({len(audit_df)} rows)")
    print(f"All observed keys across 624 .npz files: {all_keys_observed}")
    return audit_df


def audit_cohort_overlaps() -> pd.DataFrame:
    """Inspect all known project target lists and build TIC-level overlap table."""
    print("\nAuditing TIC-level cohort overlaps across historical phases...")

    # 1. R3 targets
    split_file = ROOT / "pilot_out" / "R3" / "split.csv"
    sel_file = ROOT / "targets_r3_selected.csv"
    qc_file = ROOT / "targets_r3_qc.csv"
    cand_file = ROOT / "targets_r3_candidates.csv"
    toi_file = ROOT / "data" / "raw" / "toi.csv"

    split_df = pd.read_csv(split_file) if split_file.exists() else pd.DataFrame()
    sel_df = pd.read_csv(sel_file) if sel_file.exists() else pd.DataFrame()
    qc_df = pd.read_csv(qc_file) if qc_file.exists() else pd.DataFrame()
    cand_df = pd.read_csv(cand_file) if cand_file.exists() else pd.DataFrame()
    toi_df = pd.read_csv(toi_file) if toi_file.exists() else pd.DataFrame()

    r3_train = set(split_df[split_df["split"] == "train"]["tic_id"].astype(int)) if "split" in split_df else set()
    r3_val = set(split_df[split_df["split"] == "val"]["tic_id"].astype(int)) if "split" in split_df else set()
    r3_test = set(split_df[split_df["split"] == "test"]["tic_id"].astype(int)) if "split" in split_df else set()
    r3_selected = set(sel_df["tic"].astype(int)) if "tic" in sel_df else set()
    r3_qc = set(qc_df["tic"].astype(int)) if "tic" in qc_df else set()
    r3_polled = set(cand_df["tic"].astype(int)) if "tic" in cand_df else set()

    toi_set = set()
    if not toi_df.empty:
        for c in ["tic", "TIC", "tid", "TIC ID"]:
            if c in toi_df.columns:
                toi_set = set(toi_df[c].dropna().astype(int))
                break

    # 2. Local light curve pool
    lc_dir = ROOT / "pilot_out" / "lc"
    local_lc_tics = set(int(f.stem.replace("TIC", "")) for f in lc_dir.glob("TIC*.npz"))
    local_reserve = local_lc_tics - (r3_train | r3_val | r3_test)

    # 3. R2 targets
    r2_tics = set()
    r2_dir = ROOT / "independent_review_R2_export"
    if r2_dir.exists():
        for csv_f in r2_dir.glob("**/*.csv"):
            try:
                temp = pd.read_csv(csv_f)
                for col in ["tic", "TIC", "tid", "target_id"]:
                    if col in temp.columns:
                        r2_tics.update(temp[col].dropna().astype(int))
            except Exception:
                pass

    # Also check pilot_r2.yaml or configs
    r2_yaml = ROOT / "configs" / "pilot" / "pilot_r2.yaml"
    if r2_yaml.exists():
        try:
            with open(r2_yaml, "r") as f:
                content = f.read()
            import re
            r2_matches = re.findall(r"TIC\s*(\d+)", content)
            r2_tics.update(int(m) for m in r2_matches)
        except Exception:
            pass

    # 4. R1 targets
    r1_tics = set()
    for root_f in [ROOT / "injection_results.csv", ROOT / "null_results.csv", ROOT / "qc_table.csv"]:
        if root_f.exists():
            try:
                temp = pd.read_csv(root_f)
                for col in ["tic", "TIC", "tid"]:
                    if col in temp.columns:
                        r1_tics.update(temp[col].dropna().astype(int))
            except Exception:
                pass

    # 5. Check if any Sector 15 candidate file exists anywhere in repo
    sec15_files = list(ROOT.glob("**/*sec*15*")) + list(ROOT.glob("**/*s0015*"))
    sec15_files = [p for p in sec15_files if ".git" not in str(p) and "reports" not in str(p)]
    print(f"Sector 15 target files in repository: {sec15_files}")

    all_known_tics = sorted(list(r3_polled | r3_qc | r3_selected | local_lc_tics | r2_tics | r1_tics))
    print(f"Total unique project TICs cataloged across all historical phases: {len(all_known_tics)}")

    records = []
    for tic in all_known_tics:
        in_train = tic in r3_train
        in_val = tic in r3_val
        in_test = tic in r3_test
        in_sel = tic in r3_selected
        in_qc = tic in r3_qc
        in_polled = tic in r3_polled
        in_local = tic in local_lc_tics
        in_res = tic in local_reserve
        in_r2 = tic in r2_tics
        in_r1 = tic in r1_tics
        is_toi = tic in toi_set

        memberships = []
        if in_train: memberships.append("R3_train")
        if in_val: memberships.append("R3_val")
        if in_test: memberships.append("R3_test_quarantined")
        if in_res: memberships.append("R3_local_reserve")
        elif in_sel: memberships.append("R3_selected_other")
        elif in_qc: memberships.append("R3_qc_pool")
        elif in_polled: memberships.append("R3_polled_only")
        if in_r2: memberships.append("R2")
        if in_r1: memberships.append("R1")
        if is_toi: memberships.append("KNOWN_TOI")

        records.append({
            "tic": tic,
            "in_r1": in_r1,
            "in_r2": in_r2,
            "in_r3_train": in_train,
            "in_r3_val": in_val,
            "in_r3_test_quarantined": in_test,
            "in_r3_selected": in_sel,
            "in_r3_qc_pool": in_qc,
            "in_r3_polled_candidates": in_polled,
            "in_local_lc_pool": in_local,
            "in_local_reserve": in_res,
            "is_known_toi": is_toi,
            "in_proposed_sector15": "UNAVAILABLE_NOT_ACQUIRED",
            "cohort_membership": ";".join(memberships),
        })

    overlap_df = pd.DataFrame(records)
    out_csv = ROOT / "reports" / "ml_a_phase_p3_tic_overlap_verification.csv"
    overlap_df.to_csv(out_csv, index=False)
    print(f"Saved TIC overlap verification to {out_csv} ({len(overlap_df)} rows)")

    # Print summary statistics
    print("\nSummary Counts across Cohorts:")
    print(f"  - R1 TICs: {len(r1_tics)}")
    print(f"  - R2 TICs: {len(r2_tics)}")
    print(f"  - R3 Train: {len(r3_train)}")
    print(f"  - R3 Val: {len(r3_val)}")
    print(f"  - R3 Test (QUARANTINED): {len(r3_test)}")
    print(f"  - R3 Selected: {len(r3_selected)}")
    print(f"  - R3 QC Evaluated: {len(r3_qc)}")
    print(f"  - R3 Polled Candidates: {len(r3_polled)}")
    print(f"  - Local LC files: {len(local_lc_tics)}")
    print(f"  - Local Reserve: {len(local_reserve)}")
    print(f"  - Known TOIs in catalog: {len(toi_set)}")
    print(f"  - Overlap between R3 Test and R3 Train: {len(r3_test & r3_train)}")
    print(f"  - Overlap between R3 Test and R3 Val: {len(r3_test & r3_val)}")
    print(f"  - Overlap between R3 Test and Local Reserve: {len(r3_test & local_reserve)}")
    print(f"  - Overlap between R3 Test and TOI catalog: {len(r3_test & toi_set)}")

    return overlap_df


def verify_threshold_provenance():
    """Verify frozen thresholds in pilot_out/R3/ml_a_thresholds.json and calibration_manifest.json."""
    print("\n=== Verifying Frozen Threshold Provenance ===")
    t_file = ROOT / "pilot_out" / "R3" / "ml_a_thresholds.json"
    c_file = ROOT / "reports" / "r3_phase_b" / "calibration_manifest.json"

    with open(t_file, "r") as f:
        t_data = json.load(f)
    with open(c_file, "r") as f:
        c_data = json.load(f)

    print("ml_a_thresholds.json contents:")
    for far_key, val in t_data.items():
        print(f"  FAR {far_key}: threshold = {val.get('threshold')}, obs_k = {val.get('obs_k')}, n = {val.get('n')}, emp_far = {val.get('emp_far')}")

    print("\ncalibration_manifest.json contents:")
    cal = c_data.get("calibrated_thresholds", {})
    for det in ["bls", "tls"]:
        print(f"  {det.upper()} thresholds:")
        for far_key, val in cal.get(det, {}).items():
            print(f"    FAR {far_key}: threshold = {val.get('threshold')}, false_positives = {val.get('false_positives')}, empirical_far = {val.get('empirical_far')}")


if __name__ == "__main__":
    audit_local_light_curves()
    audit_cohort_overlaps()
    verify_threshold_provenance()
