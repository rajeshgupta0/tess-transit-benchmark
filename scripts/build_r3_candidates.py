"""Build targets_r3_candidates.csv for R3 Phase A.
Combines existing targets from targets.csv with additional authentic Sector 14 SPOC 2-min targets.
Cross-references against data/raw/toi.csv.
"""
import datetime
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from astroquery.mast import Observations, Catalogs

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    seed = 20261026
    rng = np.random.default_rng(seed)
    
    print("1. Loading existing targets from targets.csv...")
    orig_tg = pd.read_csv("targets.csv")
    orig_tics = set(orig_tg["tic_id"].astype(int))
    print(f"Loaded {len(orig_tg)} existing targets ({len(orig_tics)} unique TICs).")

    print("2. Loading authentic TOI catalog from data/raw/toi.csv...")
    toi_df = pd.read_csv("data/raw/toi.csv")
    toi_col = [c for c in toi_df.columns if c.strip().lower().startswith("tic")][0]
    toi_tics = set(toi_df[toi_col].dropna().astype(int))
    print(f"Loaded {len(toi_tics)} unique TOI TICs from {toi_col}.")

    print("3. Querying all authentic Sector 14 SPOC targets from MAST Observations...")
    obs = Observations.query_criteria(obs_collection="TESS", sequence_number=14, provenance_name="SPOC")
    df_obs = obs.to_pandas()
    all_s14_tics = [int(x) for x in df_obs["target_name"].dropna().unique() if str(x).isdigit()]
    print(f"Found {len(all_s14_tics)} unique SPOC targets in Sector 14.")

    # Filter out already existing TICs
    new_candidates = [t for t in all_s14_tics if t not in orig_tics]
    print(f"{len(new_candidates)} new SPOC candidate targets available.")

    # Shuffle deterministically
    shuffled_new = rng.permutation(new_candidates).tolist()

    # Query TIC in batches of 500 to find ~750 new valid candidates with Tmag in [8.0, 13.0]
    target_new_count = 750
    valid_new_rows = []
    batch_size = 500
    idx = 0

    print(f"4. Querying TIC metadata in batches to collect {target_new_count} valid new candidates...")
    while len(valid_new_rows) < target_new_count and idx < len(shuffled_new):
        batch = shuffled_new[idx:idx + batch_size]
        idx += batch_size
        print(f"Querying TIC batch of {len(batch)} targets (progress: {len(valid_new_rows)}/{target_new_count})...")
        res = Catalogs.query_criteria(catalog="TIC", ID=batch).to_pandas()
        
        # Check objType STAR if present
        star_mask = (res["objType"] == "STAR") if "objType" in res.columns else pd.Series(True, index=res.index)
        tmag_col = "Tmag" if "Tmag" in res.columns else "tmag"
        tmag_mask = res[tmag_col].notna() & (res[tmag_col] >= 8.0) & (res[tmag_col] <= 13.0)
        
        filtered = res[star_mask & tmag_mask].copy()
        for _, row in filtered.iterrows():
            tic = int(row["ID"])
            valid_new_rows.append({
                "tic_id": tic,
                "in_toi": tic in toi_tics,
                "ra": float(row["ra"]),
                "dec": float(row["dec"]),
                "tmag": float(row[tmag_col]),
                "teff": float(row["Teff"]) if "Teff" in row and pd.notna(row["Teff"]) else None,
                "rad": float(row["rad"]) if "rad" in row and pd.notna(row["rad"]) else None,
                "logg": float(row["logg"]) if "logg" in row and pd.notna(row["logg"]) else None
            })
            if len(valid_new_rows) >= target_new_count:
                break

    print(f"Collected {len(valid_new_rows)} new valid candidate stars.")

    # Convert existing targets into same structure
    # For existing targets, ensure in_toi matches authentic toi catalog
    orig_rows = []
    for _, row in orig_tg.iterrows():
        tic = int(row["tic_id"])
        orig_rows.append({
            "tic_id": tic,
            "in_toi": tic in toi_tics,
            "ra": float(row["ra"]),
            "dec": float(row["dec"]),
            "tmag": float(row["tmag"]) if "tmag" in row and pd.notna(row["tmag"]) else None,
            "teff": float(row["teff"]) if "teff" in row and pd.notna(row["teff"]) else None,
            "rad": float(row["rad"]) if "rad" in row and pd.notna(row["rad"]) else None,
            "logg": float(row["logg"]) if "logg" in row and pd.notna(row["logg"]) else None
        })

    all_rows = orig_rows + valid_new_rows
    candidate_df = pd.DataFrame(all_rows).drop_duplicates("tic_id").reset_index(drop=True)
    out_path = Path("targets_r3_candidates.csv")
    candidate_df.to_csv(out_path, index=False)
    print(f"Saved {len(candidate_df)} candidates to {out_path}.")

    prov = {
        "dataset": "targets_r3_candidates",
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "seed": seed,
        "n_original_targets": len(orig_tg),
        "n_new_targets": len(valid_new_rows),
        "n_total_candidates": len(candidate_df),
        "n_unique_tic": int(candidate_df["tic_id"].nunique()),
        "n_toi_flagged": int(candidate_df["in_toi"].sum()),
        "tmag_min": float(candidate_df["tmag"].min()),
        "tmag_max": float(candidate_df["tmag"].max()),
        "tmag_median": float(candidate_df["tmag"].median()),
        "sector": 14,
        "source": "MAST SPOC Sector 14 Observations + TIC Catalog"
    }
    prov_path = Path("targets_r3_candidates.provenance.json")
    prov_path.write_text(json.dumps(prov, indent=2))
    print(f"Saved provenance to {prov_path}.")

if __name__ == "__main__":
    main()
