"""Build a candidate target list from the TIC around a sky position (needs network + astroquery).
python scripts/make_targets.py --ra 270 --dec 66 --radius-deg 6 --n 400 --out targets.csv
Optionally drop known TOIs: --toi toi.csv (download the ExoFOP TOI table yourself; column 'TIC ID')."""
import argparse, pandas as pd
ap = argparse.ArgumentParser()
ap.add_argument("--ra", type=float, required=True); ap.add_argument("--dec", type=float, required=True)
ap.add_argument("--radius-deg", type=float, default=6.0); ap.add_argument("--n", type=int, default=400)
ap.add_argument("--tmag", nargs=2, type=float, default=[8.0, 13.0]); ap.add_argument("--toi"); ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
from astroquery.mast import Catalogs
from astropy.coordinates import SkyCoord
import astropy.units as u
cat = Catalogs.query_region(SkyCoord(a.ra, a.dec, unit="deg"), radius=a.radius_deg * u.deg, catalog="TIC").to_pandas()
cat = cat[(cat.Tmag >= a.tmag[0]) & (cat.Tmag <= a.tmag[1]) & (cat.objType == "STAR")]
cat = cat[["ID", "Tmag", "Teff", "rad", "logg", "ra", "dec"]].rename(columns={"ID": "tic_id"}).drop_duplicates("tic_id")
cat["in_toi"] = False
if a.toi:
    toi = pd.read_csv(a.toi); col = [c for c in toi.columns if c.strip().lower().startswith("tic")][0]
    cat["in_toi"] = cat.tic_id.astype(int).isin(set(toi[col].astype(int)))
cat = cat.sample(min(a.n, len(cat)), random_state=a.seed)
cat.to_csv(a.out, index=False); print(len(cat), "targets;", int(cat.in_toi.sum()), "flagged as TOI")
