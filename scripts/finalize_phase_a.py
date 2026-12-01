"""Finalize R3 Phase A deliverables:
  - targets_r3_qc.csv
  - targets_r3_selected.csv (exactly 400 unique stars)
  - r3_acquisition_manifest.json
  - Updates data/raw/MANIFEST.json and verifies it
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tb import acquire, qc as qcm

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()

def main():
    cfg = yaml.safe_load(open("configs/pilot/pilot_real.yaml"))
    lc_dir = Path("pilot_out/lc")
    raw_dir = Path("data/raw/lightkurve")
    cad_d = cfg["mission"]["exptime_s"] / 86400.0
    sector = 14
    target_cohort_size = 400

    print("=== FINALIZING R3 PHASE A DELIVERABLES ===")

    # Load candidate list
    cand_df = pd.read_csv("targets_r3_candidates.csv")
    print(f"Loaded {len(cand_df)} candidates from targets_r3_candidates.csv.")

    # Load authentic TOI catalog
    toi_df = pd.read_csv("data/raw/toi.csv")
    toi_col = [c for c in toi_df.columns if c.strip().lower().startswith("tic")][0]
    toi_set = set(toi_df[toi_col].dropna().astype(int))
    print(f"Loaded {len(toi_set)} TOIs from data/raw/toi.csv.")

    qc_rows = []
    selected_stars = []

    # Iterate through candidates in deterministic order
    for idx, row in cand_df.iterrows():
        tic = int(row["tic_id"])
        cand_tmag = float(row["tmag"]) if pd.notna(row["tmag"]) else None
        is_toi = (tic in toi_set) or bool(row.get("in_toi", False))
        ra = float(row.get("ra", np.nan))
        dec = float(row.get("dec", np.nan))

        npz_file = lc_dir / f"TIC{tic}.npz"
        if not npz_file.exists():
            # Check reasons why it wasn't acquired
            reasons = []
            tmin = float(cfg["selection"]["tmag_min"])
            tmax = float(cfg["selection"]["tmag_max"])
            if cand_tmag is None or not np.isfinite(cand_tmag) or cand_tmag < tmin or cand_tmag > tmax:
                reasons.append("tmag_out_of_range")
            if is_toi:
                reasons.append("known_toi")
            if not reasons:
                reasons.append("not_downloaded")

            qc_rows.append({
                "tic": tic, "sector": sector, "camera": None, "ccd": None,
                "passed": False, "reasons": ";".join(reasons),
                "n_valid": 0, "span_d": 0.0, "valid_fraction": 0.0,
                "max_gap_d": np.inf, "median_flux": np.nan, "tmag": cand_tmag,
                "ra": ra, "dec": dec
            })
            continue

        # Load light curve
        try:
            z = np.load(npz_file, allow_pickle=True)
            time_arr, flux_arr, meta = z["time"], z["flux"], json.loads(str(z["meta"]))
        except Exception as e:
            qc_rows.append({
                "tic": tic, "sector": sector, "camera": None, "ccd": None,
                "passed": False, "reasons": f"corrupt_file:{type(e).__name__}",
                "n_valid": 0, "span_d": 0.0, "valid_fraction": 0.0,
                "max_gap_d": np.inf, "median_flux": np.nan, "tmag": cand_tmag,
                "ra": ra, "dec": dec
            })
            continue

        tmag = float(meta.get("tmag")) if meta.get("tmag") is not None and np.isfinite(meta.get("tmag")) else cand_tmag
        cam = meta.get("camera")
        ccd = meta.get("ccd")
        cam_int = int(cam) if cam is not None and str(cam).isdigit() else (None if cam is None else str(cam))
        ccd_int = int(ccd) if ccd is not None and str(ccd).isdigit() else (None if ccd is None else str(ccd))

        ok, m, why = qcm.qc_star(time_arr, flux_arr, tmag, cfg, in_toi=is_toi, cadence_d=cad_d)

        qc_row = {
            "tic": tic,
            "sector": meta.get("sector", sector),
            "camera": cam_int,
            "ccd": ccd_int,
            "passed": ok,
            "reasons": ";".join(why),
            "ra": ra,
            "dec": dec,
            **m
        }
        qc_rows.append(qc_row)

        if ok and len(selected_stars) < target_cohort_size:
            selected_stars.append(qc_row)

    qc_df = pd.DataFrame(qc_rows)
    qc_out_path = Path("targets_r3_qc.csv")
    qc_df.to_csv(qc_out_path, index=False)
    print(f"Saved full QC evaluation table: {len(qc_df)} rows to {qc_out_path}.")

    # Save exactly 400 selected stars
    selected_df = pd.DataFrame(selected_stars)
    if len(selected_df) != target_cohort_size:
        print(f"ERROR: Expected exactly {target_cohort_size} passing stars, but found {len(selected_df)}!")
        sys.exit(1)

    selected_out_path = Path("targets_r3_selected.csv")
    selected_df.to_csv(selected_out_path, index=False)
    print(f"Saved EXACTLY {len(selected_df)} selected stars to {selected_out_path}.")

    # Update data/raw/MANIFEST.json
    import astropy, lightkurve
    man = acquire.write_manifest(raw_dir, dict(lightkurve=lightkurve.__version__, astropy=astropy.__version__), "data/raw/MANIFEST.json")
    print(f"Updated data/raw/MANIFEST.json: ok={man['ok']}, added={man['added']}, modified={len(man['modified'])}")

    # Verify data/raw/MANIFEST.json
    v_res = acquire.verify_manifest("data/raw/MANIFEST.json", raw_dir)
    print(f"Verification of data/raw/MANIFEST.json: ok={v_res['ok']}, verified={v_res['verified']}, missing={len(v_res['missing'])}, modified={len(v_res['modified'])}, extra={len(v_res['extra'])}")

    # Track all raw FITS files
    fits_files = sorted(raw_dir.rglob("*.fits"))
    fits_manifest = {}
    for p in fits_files:
        posix_p = Path(p).as_posix()
        sz = p.stat().st_size
        h = sha256(p)
        fits_manifest[posix_p] = {
            "sha256": h,
            "size_bytes": sz,
            "mtime_utc": datetime.datetime.fromtimestamp(p.stat().st_mtime, tz=datetime.timezone.utc).isoformat()
        }

    # Camera/CCD summary
    cam_summary = qcm.camera_ccd_summary(selected_df)
    cam_dist = cam_summary.to_dict(orient="records") if cam_summary is not None and not cam_summary.empty else []

    # Write r3_acquisition_manifest.json
    r3_manifest = {
        "manifest_version": "1.0",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "mission": cfg["mission"],
        "sector": sector,
        "n_candidates_evaluated": len(qc_df),
        "n_unique_qc_passed_available": int(qc_df["passed"].sum()),
        "n_selected_cohort": len(selected_df),
        "target_cohort_size": target_cohort_size,
        "camera_ccd_distribution": cam_dist,
        "tmag_statistics": {
            "min": float(selected_df["tmag"].min()),
            "max": float(selected_df["tmag"].max()),
            "mean": float(selected_df["tmag"].mean()),
            "median": float(selected_df["tmag"].median()),
            "std": float(selected_df["tmag"].std())
        },
        "valid_fraction_statistics": {
            "min": float(selected_df["valid_fraction"].min()),
            "max": float(selected_df["valid_fraction"].max()),
            "median": float(selected_df["valid_fraction"].median())
        },
        "toi_count_in_selected": int((selected_df["tic"].isin(toi_set)).sum()),
        "raw_fits_count": len(fits_manifest),
        "raw_fits_files": fits_manifest
    }
    manifest_out = Path("r3_acquisition_manifest.json")
    manifest_out.write_text(json.dumps(r3_manifest, indent=2))
    print(f"Saved R3 acquisition manifest to {manifest_out}.")

    # Print Exclusion Waterfall
    reasons_series = qc_df[~qc_df["passed"]]["reasons"].dropna().astype(str).str.split(";").explode()
    reasons_series = reasons_series[reasons_series.str.strip().str.len() > 0]
    print("\n--- Exclusion Waterfall ---")
    print(reasons_series.value_counts().to_string())

    print("\n=== R3 PHASE A VALIDATION GATES ===")
    print(f"[GATE 1] Exactly 400 unique stars in selected cohort: {len(selected_df) == 400 and selected_df['tic'].is_unique} ({len(selected_df)} stars)")
    print(f"[GATE 2] Zero TOIs in selected cohort: {(selected_df['tic'].isin(toi_set)).sum() == 0}")
    print(f"[GATE 3] Valid fraction >= 0.80 for all stars: {(selected_df['valid_fraction'] >= 0.80).all()} (min: {selected_df['valid_fraction'].min():.4f})")
    print(f"[GATE 4] Max gap <= 6.0 days for all stars: {(selected_df['max_gap_d'] <= 6.0).all()} (max: {selected_df['max_gap_d'].max():.4f} d)")
    print(f"[GATE 5] Min points >= 10,000 for all stars: {(selected_df['n_valid'] >= 10000).all()} (min: {selected_df['n_valid'].min()})")
    print(f"[GATE 6] Tmag in [8.0, 13.0] for all stars: {((selected_df['tmag'] >= 8.0) & (selected_df['tmag'] <= 13.0)).all()} ([{selected_df['tmag'].min():.2f}, {selected_df['tmag'].max():.2f}])")
    print(f"[GATE 7] Raw FITS manifest verified: {v_res['ok']} ({v_res['verified']} files verified)")

if __name__ == "__main__":
    main()
