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
    """Create MANIFEST.json once; if it exists, VERIFY checksums instead of rewriting.
    Stores portable POSIX paths (forward slashes) across Windows and Linux.
    """
    raw_path = Path(raw_dir)
    files = sorted(Path(p).as_posix() for p in raw_path.rglob("*.fits"))
    cur = {f: sha256(f) for f in files}
    if Path(path).exists():
        old = json.loads(Path(path).read_text())
        # Normalize old file paths to POSIX for cross-platform matching
        old_files = {Path(k).as_posix(): v for k, v in old.get("files", {}).items()}
        bad = [f for f, h in old_files.items() if f in cur and cur[f] != h]
        new = [f for f in cur if f not in old_files]
        if new or any(k != Path(k).as_posix() for k in old.get("files", {})):
            old_files.update({f: cur[f] for f in new})
            old["files"] = old_files
            Path(path).write_text(json.dumps(old, indent=1))
        return dict(ok=not bad, modified=bad, added=len(new))
    Path(path).write_text(json.dumps(dict(versions=versions, files=cur), indent=1))
    for f in files:
        if os.path.exists(f):
            os.chmod(f, stat.S_IREAD)
    return dict(ok=True, modified=[], added=len(cur))

def verify_manifest(manifest_path, raw_dir=None):
    """Verify SHA-256 hashes of all files listed in MANIFEST.json portably.
    Returns dict(ok=bool, verified=int, missing=list, modified=list, extra=list).
    """
    mp = Path(manifest_path)
    if not mp.exists():
        return dict(ok=False, verified=0, missing=[], modified=[], extra=[], error="manifest_not_found")
    data = json.loads(mp.read_text())
    files = data.get("files", {})
    verified = 0
    missing = []
    modified = []
    for rel_path, expected_hash in files.items():
        p = Path(rel_path)
        if not p.exists():
            missing.append(Path(rel_path).as_posix())
            continue
        actual_hash = sha256(p)
        if actual_hash != expected_hash:
            modified.append(Path(rel_path).as_posix())
        else:
            verified += 1
    extra = []
    if raw_dir is not None and Path(raw_dir).exists():
        disk_files = {Path(p).as_posix() for p in Path(raw_dir).rglob("*.fits")}
        manifest_files = {Path(k).as_posix() for k in files}
        extra = sorted(disk_files - manifest_files)
    ok = (len(missing) == 0 and len(modified) == 0)
    return dict(ok=ok, verified=verified, missing=missing, modified=modified, extra=extra)

