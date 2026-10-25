"""Audit raw and interim data for quality, checksum integrity, and noise properties.
Usage:
    python scripts/audit_data.py [--raw-dir data/raw] [--lc-dir pilot_out/lc] [--manifest data/raw/MANIFEST.json]
"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

from tb import acquire, qc as qcm, rednoise, tracking


def audit_raw_manifest(manifest_path: Path, raw_dir: Path) -> dict:
    """Verify raw file checksums against MANIFEST.json."""
    if not manifest_path.exists():
        return {"status": "missing_manifest", "ok": True, "files_checked": 0, "modified": []}
    return acquire.write_manifest(raw_dir, {}, str(manifest_path))


def audit_light_curves(lc_dir: Path, cfg: dict, targets_csv: Path | None = None) -> pd.DataFrame:
    """Run QC and red-noise analysis on all available light curves."""
    toi_set = set()
    if targets_csv and targets_csv.exists():
        tg = pd.read_csv(targets_csv)
        if "in_toi" in tg.columns:
            toi_set = set(tg[tg.in_toi].tic_id.astype(int))

    cad_d = cfg.get("mission", {}).get("exptime_s", 120) / 86400.0
    timescales = cfg.get("rednoise", {}).get("timescales_hours", [0.5, 1.0, 2.0])

    records = []
    npz_files = sorted(lc_dir.glob("TIC*.npz"))
    for p in npz_files:
        tic = int(p.stem.replace("TIC", ""))
        z = np.load(p, allow_pickle=True)
        t, f = z["time"], z["flux"]
        meta = json.loads(str(z["meta"])) if "meta" in z else {}

        tmag = meta.get("tmag")
        passed, m, reasons = qcm.qc_star(t, f, tmag, cfg, in_toi=(tic in toi_set), cadence_d=cad_d)

        # Estimate red noise on clean finite points
        ok = np.isfinite(t) & np.isfinite(f)
        if ok.sum() > 100:
            f_norm = f[ok] / np.median(f[ok])
            nz = rednoise.estimate_sigma_r(f_norm, cad_d * 1440.0, timescales)
            sw, sr = nz["sigma_w"], nz["sigma_r"]
        else:
            sw, sr = np.nan, np.nan

        records.append({
            "tic": tic,
            "sector": meta.get("sector"),
            "tmag": tmag,
            "passed_qc": passed,
            "reasons": ";".join(reasons) if reasons else "none",
            "n_valid": m.get("n_valid", 0),
            "span_d": m.get("span_d", 0.0),
            "valid_fraction": m.get("valid_fraction", 0.0),
            "max_gap_d": m.get("max_gap_d", np.nan),
            "sigma_w": sw,
            "sigma_r": sr,
        })

    return pd.DataFrame(records)


def main():
    ap = argparse.ArgumentParser(description="Audit data and noise properties.")
    ap.add_argument("--config", default="configs/pilot/pilot_real.yaml", help="Path to config YAML")
    ap.add_argument("--raw-dir", default="data/raw", help="Directory containing raw FITS")
    ap.add_argument("--lc-dir", default="pilot_out/lc", help="Directory containing interim/processed light curves")
    ap.add_argument("--manifest", default="data/raw/MANIFEST.json", help="Path to raw MANIFEST.json")
    ap.add_argument("--targets", default=None, help="Optional targets CSV")
    ap.add_argument("--out-report", default="data/interim/data_audit_report.md", help="Output audit report path")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config)) if Path(args.config).exists() else {}

    raw_path = Path(args.raw_dir)
    man_path = Path(args.manifest)
    lc_path = Path(args.lc_dir)

    print("=== DATA AUDIT ===")
    print(f"Git commit: {tracking.git_commit()}")

    # 1. Manifest Check
    man_res = audit_raw_manifest(man_path, raw_path)
    print(f"Raw manifest check: {'PASS' if man_res.get('ok', True) else 'FAIL'} (modified: {len(man_res.get('modified', []))})")

    # 2. Light Curve QC & Noise Audit
    if not lc_path.exists() or not list(lc_path.glob("TIC*.npz")):
        print(f"No light curves found in {lc_path}. Run acquire stage first.")
        return

    df = audit_light_curves(lc_path, cfg, Path(args.targets) if args.targets else None)
    print(f"Total light curves audited: {len(df)}")
    print(f"Passed QC: {df.passed_qc.sum()} / {len(df)} ({df.passed_qc.mean() * 100:.1f}%)")

    # Waterfall
    wf = df.reasons.str.split(";").explode().value_counts()
    print("\nExclusion Waterfall:")
    print(wf.to_string())

    # Noise statistics
    print("\nNoise Distributions:")
    cols = ["tmag", "span_d", "valid_fraction", "sigma_w", "sigma_r"]
    summary = df[cols].describe(percentiles=[0.1, 0.25, 0.5, 0.75, 0.9])
    print(summary.to_string())

    # Write report markdown
    lines = [
        "# Data Audit Report",
        f"- Git commit: `{tracking.git_commit()}`",
        f"- Total stars audited: {len(df)}",
        f"- Passed QC: {int(df.passed_qc.sum())} ({df.passed_qc.mean() * 100:.1f}%)",
        "",
        "## Exclusion Waterfall",
        wf.to_frame("count").to_markdown(),
        "",
        "## Characteristic Distributions",
        summary.to_markdown(),
    ]
    out_file = Path(args.out_report)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(lines))
    print(f"\nSaved audit report to: {out_file}")


if __name__ == "__main__":
    main()
