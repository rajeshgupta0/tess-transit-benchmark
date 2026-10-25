"""Real TESS data acquisition (SPOC 2-min PDCSAP) via lightkurve. Raw FITS are never edited."""
import hashlib, json, os, stat
from pathlib import Path
import numpy as np

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""): h.update(b)
    return h.hexdigest()

def download_star(tic, sector, cfg, raw_dir):
    import lightkurve as lk                                      # lazy import
    m = cfg["mission"]
    kw = dict(mission="TESS", author=m["author"], exptime=m["exptime_s"])
    if sector is not None: kw["sector"] = sector
    res = lk.search_lightcurve(f"TIC {tic}", **kw)
    if len(res) == 0: return None
    lc = res[0].download(flux_column=m["flux_column"], quality_bitmask=m["quality_bitmask"], download_dir=str(raw_dir))
    meta = lc.meta
    return dict(tic=int(tic), sector=int(meta.get("SECTOR", -1)), camera=meta.get("CAMERA"), ccd=meta.get("CCD"),
                tmag=float(meta.get("TESSMAG", np.nan)), teff=meta.get("TEFF"), radius=meta.get("RADIUS"), logg=meta.get("LOGG"),
                crowdsap=meta.get("CROWDSAP"), time=lc.time.value, flux=lc.flux.value.filled(np.nan) if hasattr(lc.flux.value, "filled") else lc.flux.value)

def write_manifest(raw_dir, versions, path):
    """Create MANIFEST.json once; if it exists, VERIFY checksums instead of rewriting."""
    files = sorted(str(p) for p in Path(raw_dir).rglob("*.fits"))
    cur = {f: sha256(f) for f in files}
    if Path(path).exists():
        old = json.loads(Path(path).read_text())
        bad = [f for f, h in old["files"].items() if f in cur and cur[f] != h]
        new = [f for f in cur if f not in old["files"]]
        if new:                                                  # append new files, never alter old entries
            old["files"].update({f: cur[f] for f in new}); Path(path).write_text(json.dumps(old, indent=1))
        return dict(ok=not bad, modified=bad, added=len(new))
    Path(path).write_text(json.dumps(dict(versions=versions, files=cur), indent=1))
    for f in files: os.chmod(f, stat.S_IREAD)
    return dict(ok=True, modified=[], added=len(cur))
