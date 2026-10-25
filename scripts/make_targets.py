"""Build a candidate target list from the TIC around a sky position (needs network + astroquery).
python scripts/make_targets.py --ra 270 --dec 66 --radius-deg 6 --n 400 --out targets.csv
Optionally drop known TOIs: --toi toi.csv (download the ExoFOP TOI table yourself; column 'TIC ID')."""
"""Build a candidate target list from the TIC around a sky position (needs network + astroquery).
python scripts/make_targets.py --ra 270 --dec 66 --radius-deg 6 --n 400 --out targets.csv
Optionally drop known TOIs: --toi toi.csv (download the ExoFOP TOI table yourself; column 'TIC ID')."""
import argparse, json, datetime
from pathlib import Path
import pandas as pd
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--ra", type=float, required=True); ap.add_argument("--dec", type=float, required=True)
ap.add_argument("--radius-deg", type=float, default=6.0); ap.add_argument("--n", type=int, default=400)
ap.add_argument("--tmag", nargs=2, type=float, default=[8.0, 13.0]); ap.add_argument("--toi"); ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()

from astroquery.mast import Catalogs
from astropy.coordinates import SkyCoord
import astropy.units as u

raw_cat = Catalogs.query_region(SkyCoord(a.ra, a.dec, unit="deg"), radius=a.radius_deg * u.deg, catalog="TIC").to_pandas()
n_raw = len(raw_cat)
n_missing_tmag = int(raw_cat["Tmag"].isna().sum()) if "Tmag" in raw_cat.columns else n_raw

cat = raw_cat[(raw_cat.objType == "STAR")] if "objType" in raw_cat.columns else raw_cat
cat = cat[cat.Tmag.notna() & (cat.Tmag >= a.tmag[0]) & (cat.Tmag <= a.tmag[1])]
n_filtered = len(cat)

cols = [c for c in ["ID", "Tmag", "Teff", "rad", "logg", "ra", "dec"] if c in cat.columns]
cat = cat[cols].rename(columns={"ID": "tic_id", "Tmag": "tmag"}).drop_duplicates("tic_id")
cat["in_toi"] = False
if a.toi and Path(a.toi).exists():
    toi = pd.read_csv(a.toi)
    col = [c for c in toi.columns if c.strip().lower().startswith("tic")][0]
    cat["in_toi"] = cat.tic_id.astype(int).isin(set(toi[col].astype(int)))

sample_n = min(a.n, len(cat))
cat = cat.sample(sample_n, random_state=a.seed).sort_values("tic_id")
cat.to_csv(a.out, index=False)

prov = dict(
    catalog="TIC", query_ra=a.ra, query_dec=a.dec, radius_deg=a.radius_deg,
    tmag_range=list(a.tmag), n_raw_candidates=n_raw, n_missing_tmag=n_missing_tmag,
    n_passing_tmag=n_filtered, n_output=len(cat), n_toi_flagged=int(cat.in_toi.sum()),
    seed=a.seed, query_time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
)
prov_file = Path(a.out).with_suffix(".provenance.json")
prov_file.write_text(json.dumps(prov, indent=2))

print(f"Candidate count: {n_raw}; Missing Tmag: {n_missing_tmag}; Tmag in [{a.tmag[0]}, {a.tmag[1]}]: {n_filtered}; Output: {len(cat)} targets ({int(cat.in_toi.sum())} TOIs)")

