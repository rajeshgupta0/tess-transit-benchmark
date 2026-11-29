#!/usr/bin/env python3
"""
scripts/paper_inputs/plan_zenodo_bundle_v2p.py
==============================================
Inventory files for the planned Zenodo archival bundle (NO archive created).
Tiers:
  - TIER_1: R4 injections (.npz) + R4 processed lc (.npz), r4_mla_candidates.csv,
            r4_accepted_injections.csv, R3 thresholds/test results, command_log.md files
  - TIER_2: B2 processed control light curves (pilot_out/b2_controls/lc/*.npz)
  - EXCLUDE_RAW_FITS: raw FITS downloads (replaced by MAST TIC/Sector identifier manifests)
  - EXCLUDE_ZIP_DUPLICATE: local zip archives / duplicate bundles
"""

from __future__ import annotations

import csv
import hashlib
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_CSV = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "zenodo_bundle_manifest_v2p.csv"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()


def collect_entries() -> list[dict]:
    entries: list[dict] = []

    def add_path(tier: str, group: str, path: Path, rationale: str) -> None:
        if not path.is_file():
            return
        rel = path.relative_to(REPO_ROOT).as_posix()
        entries.append({
            "tier": tier,
            "bundle_group": group,
            "rel_path": rel,
            "bytes": int(path.stat().st_size),
            "sha256": sha256_file(path),
            "rationale": rationale,
        })

    # Tier 1: R4 processed LCs, injections, candidates, accepted injections
    for p in sorted((REPO_ROOT / "pilot_out" / "R4" / "injections").glob("*.npz")):
        add_path("TIER_1", "r4_injections_npz", p, "R4 synthetic physical injection light curves")
    for p in sorted((REPO_ROOT / "pilot_out" / "R4" / "lc").glob("*.npz")):
        add_path("TIER_1", "r4_lc_npz", p, "R4 cleaned/processed Sector 16 light curves")

    tier1_singles = [
        ("r4_candidates", "pilot_out/R4/r4_mla_candidates.csv", "Top-5 BLS candidate pool + ML-A v2 scores for R4"),
        ("r4_accepted_injections", "reports/r4_injection/r4_accepted_injections.csv", "478 accepted R4 physical injections"),
        ("r3_thresholds", "pilot_out/R3/ml_a_thresholds.json", "Frozen R3 Sector 14 validation thresholds"),
        ("r3_test_results", "pilot_out/R3/ml_a_test_null_results.csv", "R3 quarantined test null evaluation scores"),
        ("r3_test_results", "pilot_out/R3/ml_a_test_injection_results.csv", "R3 quarantined test injection evaluation scores"),
        ("r3_test_results", "pilot_out/R3/ml_a_test_benchmark_metrics.json", "R3 test ML-A summary metrics JSON"),
        ("command_logs", "reports/r3_phase_b/command_log.md", "Primary Phase R3/R4 execution command log"),
        ("command_logs", "reports/r3_phase_a/command_log.md", "Phase R3-A execution command log"),
        ("command_logs", "reports/independent_r2_audit/command_log.md", "Independent R2 audit command log"),
    ]
    for grp, rel, rat in tier1_singles:
        add_path("TIER_1", grp, REPO_ROOT / rel, rat)

    # Tier 2: B2 processed control LCs (exclude B2 FITS)
    for p in sorted((REPO_ROOT / "pilot_out" / "b2_controls" / "lc").glob("*.npz")):
        add_path("TIER_2", "b2_controls_lc_npz", p, "Sector 15 B2 remediation control processed LCs")

    # Exclusions: Raw FITS (MAST identifier manifests replace raw FITS)
    for fits_dir, grp in [
        (REPO_ROOT / "pilot_out" / "R4" / "fits", "raw_fits_r4"),
        (REPO_ROOT / "pilot_out" / "b2_controls" / "fits", "raw_fits_b2"),
        (REPO_ROOT / "data" / "raw", "raw_fits_data_raw"),
    ]:
        for p in sorted(fits_dir.rglob("*")):
            if p.is_file():
                add_path(
                    "EXCLUDE_RAW_FITS",
                    grp,
                    p,
                    "Excluded raw TESS SPOC FITS; re-acquirable via MAST identifier manifests",
                )

    # Exclusions: Zip duplicates / archives
    for p in sorted(REPO_ROOT.rglob("*.zip")):
        if ".git" in p.parts:
            continue
        add_path("EXCLUDE_ZIP_DUPLICATE", "zip_archives", p, "Excluded zip bundle / duplicate archive")

    # Also track canonical vs duplicate r4_mla_candidates / r4_accepted_injections copies if present
    for dup in [
        "reports/r4_evaluation/r4_mla_candidates.csv",
        "pilot_out/R4/r4_accepted_injections.csv",
        "reports/UPLOAD_BATCH_2/r4_accepted_injections.csv",
    ]:
        add_path("EXCLUDE_ZIP_DUPLICATE", "duplicate_csv_copy", REPO_ROOT / dup, "Duplicate copy of Tier 1 CSV")

    return entries


def main() -> None:
    entries = collect_entries()
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["tier", "bundle_group", "rel_path", "bytes", "sha256", "rationale"])
        w.writeheader()
        w.writerows(entries)

    totals = defaultdict(lambda: [0, 0])
    for e in entries:
        totals[e["tier"]][0] += 1
        totals[e["tier"]][1] += e["bytes"]

    print(f"Wrote {OUT_CSV.relative_to(REPO_ROOT)} | rows={len(entries)} | sha256={sha256_file(OUT_CSV)}")
    for tier in ["TIER_1", "TIER_2", "EXCLUDE_RAW_FITS", "EXCLUDE_ZIP_DUPLICATE"]:
        cnt, b = totals[tier]
        print(f"  {tier:24s} | files={cnt:5d} | bytes={b:14,d} ({b / (1024**3):.4f} GiB)")


if __name__ == "__main__":
    main()
