"""Acquire authentic TESS Sector 14 light curves and execute QC verification for R3 Phase A.
Halts deterministically when exactly 400 unique stars pass all QC criteria.
Outputs:
  - targets_r3_qc.csv
  - targets_r3_selected.csv
  - r3_acquisition_manifest.json
  - Updates data/raw/MANIFEST.json
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import time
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
    config_path = "configs/pilot/pilot_real.yaml"
    cfg = yaml.safe_load(open(config_path))
    
    out_dir = Path(cfg.get("out_dir", "pilot_out"))
    lc_dir = out_dir / "lc"
    lc_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = Path("data/raw/lightkurve")
    raw_dir.mkdir(parents=True, exist_ok=True)

    cad_d = cfg["mission"]["exptime_s"] / 86400.0
    sector = 14
    target_passing_count = 400

    print("=== R3 Phase A: Real-Data Expansion & QC Pipeline ===")
    print(f"Target QC-passing cohort size: {target_passing_count}")
    print(f"Sector: {sector}, Cadence: {cfg['mission']['exptime_s']}s SPOC PDCSAP")

    # Load candidate list
    cand_path = Path("targets_r3_candidates.csv")
    if not cand_path.exists():
        print(f"Error: {cand_path} does not exist.")
        sys.exit(1)
    cand_df = pd.read_csv(cand_path)
    print(f"Loaded {len(cand_df)} candidates from {cand_path}.")

    # Load authentic TOI set
    toi_path = Path("data/raw/toi.csv")
    toi_df = pd.read_csv(toi_path)
    toi_col = [c for c in toi_df.columns if c.strip().lower().startswith("tic")][0]
    toi_set = set(toi_df[toi_col].dropna().astype(int))
    print(f"Loaded {len(toi_set)} TOIs from {toi_path}.")

    # Function to load light curve from disk
    def load_lc(tic):
        z = np.load(lc_dir / f"TIC{tic}.npz", allow_pickle=True)
        return z["time"], z["flux"], json.loads(str(z["meta"]))

    # Function to download with retry
    def download_with_retry(tic, max_retries=3):
        for attempt in range(1, max_retries + 1):
            try:
                d = acquire.download_star(tic, sector, cfg, raw_dir)
                return d, "ok"
            except Exception as e:
                err_type = type(e).__name__
                if attempt < max_retries:
                    time.sleep(2.0 * attempt)
                else:
                    return None, f"error:{err_type}"
        return None, "retry_exhausted"

    qc_rows = []
    selected_stars = []
    evaluated_count = 0
    download_count = 0

    t_start = time.time()

    for idx, row in cand_df.iterrows():
        tic = int(row["tic_id"])
        cand_tmag = float(row["tmag"]) if pd.notna(row["tmag"]) else None
        is_toi = (tic in toi_set) or bool(row.get("in_toi", False))
        ra = float(row.get("ra", np.nan))
        dec = float(row.get("dec", np.nan))

        evaluated_count += 1
        npz_file = lc_dir / f"TIC{tic}.npz"

        # Check if already downloaded
        if npz_file.exists():
            try:
                time_arr, flux_arr, meta = load_lc(tic)
            except Exception as e:
                # Corrupt npz, re-download
                time_arr = flux_arr = meta = None
        else:
            time_arr = flux_arr = meta = None

        if time_arr is None:
            # Check Tmag bounds before downloading
            tmin = float(cfg["selection"]["tmag_min"])
            tmax = float(cfg["selection"]["tmag_max"])
            if cand_tmag is None or not np.isfinite(cand_tmag) or cand_tmag < tmin or cand_tmag > tmax:
                qc_rows.append({
                    "tic": tic, "sector": sector, "camera": None, "ccd": None,
                    "passed": False, "reasons": "tmag_out_of_range",
                    "n_valid": 0, "span_d": 0.0, "valid_fraction": 0.0,
                    "max_gap_d": np.inf, "median_flux": np.nan, "tmag": cand_tmag,
                    "ra": ra, "dec": dec
                })
                continue

            if cfg["qc"]["require_not_in_toi"] and is_toi:
                qc_rows.append({
                    "tic": tic, "sector": sector, "camera": None, "ccd": None,
                    "passed": False, "reasons": "known_toi",
                    "n_valid": 0, "span_d": 0.0, "valid_fraction": 0.0,
                    "max_gap_d": np.inf, "median_flux": np.nan, "tmag": cand_tmag,
                    "ra": ra, "dec": dec
                })
                continue

            # Download star
            d, status = download_with_retry(tic)
            download_count += 1
            if d is None:
                qc_rows.append({
                    "tic": tic, "sector": sector, "camera": None, "ccd": None,
                    "passed": False, "reasons": f"download_failed:{status}",
                    "n_valid": 0, "span_d": 0.0, "valid_fraction": 0.0,
                    "max_gap_d": np.inf, "median_flux": np.nan, "tmag": cand_tmag,
                    "ra": ra, "dec": dec
                })
                continue

            # Save npz
            meta = {k: (None if (isinstance(v, float) and not np.isfinite(v)) else v) for k, v in d.items() if k not in ("time", "flux")}
            np.savez(npz_file, time=d["time"], flux=d["flux"], meta=json.dumps(meta, default=str))
            time_arr, flux_arr = d["time"], d["flux"]

        # Run QC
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

        if ok:
            selected_stars.append(qc_row)
            if len(selected_stars) >= target_passing_count:
                print(f"\n>>> TARGET REACHED: Exactly {target_passing_count} unique stars passed QC! Halting acquisition. <<<")
                break

        if evaluated_count % 25 == 0 or len(selected_stars) % 25 == 0:
            elapsed = time.time() - t_start
            print(f"[PROGRESS] Evaluated: {evaluated_count}/{len(cand_df)} | Downloaded: {download_count} | QC Passed: {len(selected_stars)}/{target_passing_count} | Elapsed: {elapsed:.1f}s")

    # Save QC Table
    qc_df = pd.DataFrame(qc_rows)
    qc_out_path = Path("targets_r3_qc.csv")
    qc_df.to_csv(qc_out_path, index=False)
    print(f"\nSaved full QC evaluation table ({len(qc_df)} stars) to {qc_out_path}.")

    # Save Selected Cohort
    selected_df = pd.DataFrame(selected_stars[:target_passing_count])
    selected_out_path = Path("targets_r3_selected.csv")
    selected_df.to_csv(selected_out_path, index=False)
    print(f"Saved exactly {len(selected_df)} selected QC-passing stars to {selected_out_path}.")

    # Update raw MANIFEST.json
    import astropy, lightkurve
    man = acquire.write_manifest(raw_dir, dict(lightkurve=lightkurve.__version__, astropy=astropy.__version__), "data/raw/MANIFEST.json")
    print(f"Updated data/raw/MANIFEST.json: ok={man['ok']}, added={man['added']}, modified={len(man['modified'])}")

    # Scan raw FITS files corresponding to selected stars
    fits_files = sorted(raw_dir.rglob("*.fits"))
    fits_manifest = {}
    for p in fits_files:
        posix_p = p.as_posix()
        sz = p.stat().st_size
        h = sha256(p)
        fits_manifest[posix_p] = {
            "sha256": h,
            "size_bytes": sz,
            "mtime_utc": datetime.datetime.fromtimestamp(p.stat().st_mtime, tz=datetime.timezone.utc).isoformat()
        }

    # Camera/CCD summary for selected cohort
    cam_summary = qcm.camera_ccd_summary(selected_df)
    cam_dist = cam_summary.to_dict(orient="records") if cam_summary is not None and not cam_summary.empty else []

    # Build R3 acquisition manifest
    r3_manifest = {
        "manifest_version": "1.0",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "mission": cfg["mission"],
        "sector": sector,
        "n_candidates_evaluated": len(qc_df),
        "n_candidates_downloaded": download_count,
        "n_qc_passed": len(selected_df),
        "target_cohort_size": target_passing_count,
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

    # Summary report to console
    print("\n=== SUMMARY OF R3 PHASE A TARGET COHORT ===")
    print(f"Total candidates evaluated: {len(qc_df)}")
    print(f"Total unique stars passing QC: {len(selected_df)}")
    print(f"Tmag range of selected cohort: [{selected_df['tmag'].min():.2f}, {selected_df['tmag'].max():.2f}]")
    print(f"Median valid fraction: {selected_df['valid_fraction'].median():.4f}")
    print(f"TOIs in selected cohort: {int((selected_df['tic'].isin(toi_set)).sum())} (must be 0)")
    print(f"Total raw FITS files tracked: {len(fits_manifest)}")

if __name__ == "__main__":
    main()
