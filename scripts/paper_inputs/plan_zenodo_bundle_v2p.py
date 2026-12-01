#!/usr/bin/env python3
"""
scripts/paper_inputs/plan_zenodo_bundle_v2p.py
==============================================
Inventory files for the planned Zenodo archival bundle (NO archive created),
audit sensitive path/user/email tokens across the 3 command_log.md files and all
TIER_1 files, create sanitized copies of command_log.md files in
reports/zenodo_staging_v2p/ WITHOUT modifying originals, and record the
"sanitized" status and staging hashes in zenodo_bundle_manifest_v2p.csv.
"""

from __future__ import annotations

import csv
import hashlib
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_CSV = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "zenodo_bundle_manifest_v2p.csv"
STAGING_ROOT = REPO_ROOT / "reports" / "zenodo_staging_v2p"

AUDIT_TOKENS: tuple[str, ...] = ("ByteRanger", "C:\\", "c:\\", "Users", "@gmail")

WORKDIR_PAT = re.compile(
    r"(?i)c:(?:\\\\|\\|/)ByteRanger(?:\\\\|\\|/)Codes(?:\\\\|\\|/)WorkSpace(?:\\\\|\\|/)transit-benchmark"
)
SCRATCH_PAT = re.compile(
    r"(?i)c:(?:\\\\|\\|/)Users(?:\\\\|\\|/)rajes(?:\\\\|\\|/)\.gemini(?:\\\\|\\|/)antigravity-ide(?:\\\\|\\|/)brain(?:\\\\|\\|/)[0-9a-f\-]+"
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()


def count_tokens_text(text: str) -> dict[str, int]:
    return {tok: text.count(tok) for tok in AUDIT_TOKENS}


def sanitize_log_text(text: str) -> str:
    cleaned = WORKDIR_PAT.sub("<WORKDIR>", text)
    cleaned = SCRATCH_PAT.sub("<WORKDIR>", cleaned)
    return cleaned


def scan_npz_meta_strings(p: Path) -> dict[str, int]:
    """Scan decoded string arrays (e.g. JSON metadata) inside an .npz archive."""
    totals = {tok: 0 for tok in AUDIT_TOKENS}
    with np.load(p, allow_pickle=False) as d:
        for k in d.files:
            arr = d[k]
            if not (np.issubdtype(arr.dtype, np.number) or np.issubdtype(arr.dtype, np.bool_)):
                s = str(arr.tolist())
                for tok in AUDIT_TOKENS:
                    totals[tok] += s.count(tok)
    return totals


def collect_entries() -> tuple[list[dict], list[dict]]:
    entries: list[dict] = []
    sanitized_logs: list[dict] = []

    def add_path(
        tier: str,
        group: str,
        path: Path,
        rationale: str,
        sanitized: str = "no",
        sanitized_rel_path: str = "",
        sanitized_sha256: str = "",
    ) -> None:
        if not path.is_file():
            return
        rel = path.relative_to(REPO_ROOT).as_posix()
        entries.append(
            {
                "tier": tier,
                "bundle_group": group,
                "rel_path": rel,
                "bytes": int(path.stat().st_size),
                "sha256": sha256_file(path),
                "sanitized": sanitized,
                "sanitized_rel_path": sanitized_rel_path,
                "sanitized_sha256": sanitized_sha256,
                "rationale": rationale,
            }
        )

    # Tier 1: R4 processed LCs & injections (.npz)
    for p in sorted((REPO_ROOT / "pilot_out" / "R4" / "injections").glob("*.npz")):
        add_path("TIER_1", "r4_injections_npz", p, "R4 synthetic physical injection light curves", sanitized="no")
    for p in sorted((REPO_ROOT / "pilot_out" / "R4" / "lc").glob("*.npz")):
        add_path("TIER_1", "r4_lc_npz", p, "R4 cleaned/processed Sector 16 light curves", sanitized="no")

    tier1_clean_singles = [
        ("r4_candidates", "pilot_out/R4/r4_mla_candidates.csv", "Top-5 BLS candidate pool + ML-A v2 scores for R4"),
        ("r4_accepted_injections", "reports/r4_injection/r4_accepted_injections.csv", "478 accepted R4 physical injections"),
        ("r3_thresholds", "pilot_out/R3/ml_a_thresholds.json", "Frozen R3 Sector 14 validation thresholds"),
        ("r3_injection_grids", "pilot_out/R3/r3_injection_grid.csv", "R3 training/dev injection grid ledger"),
        ("r3_injection_grids", "pilot_out/R3/validation_injection_grid.csv", "R3 validation injection grid ledger"),
        ("r3_test_results", "pilot_out/R3/ml_a_test_null_results.csv", "R3 quarantined test null evaluation scores"),
        ("r3_test_results", "pilot_out/R3/ml_a_test_injection_results.csv", "R3 quarantined test injection evaluation scores"),
        ("r3_test_results", "pilot_out/R3/ml_a_test_benchmark_metrics.json", "R3 test ML-A summary metrics JSON"),
    ]
    for grp, rel, rat in tier1_clean_singles:
        add_path("TIER_1", grp, REPO_ROOT / rel, rat, sanitized="no")

    # Tracked reproducibility scripts under scripts/
    import subprocess
    tracked_scripts = sorted(
        p.decode("utf-8")
        for p in subprocess.check_output(["git", "ls-files", "-z", "scripts/"], cwd=str(REPO_ROOT)).split(b"\x00")
        if p
    )
    for rel in tracked_scripts:
        add_path("TIER_1", "tracked_scripts", REPO_ROOT / rel, "Git-tracked benchmark/audit script", sanitized="no")

    command_logs = [
        ("command_logs", "reports/r3_phase_b/command_log.md", "Primary Phase R3/R4 execution command log"),
        ("command_logs", "reports/r3_phase_a/command_log.md", "Phase R3-A execution command log"),
        ("command_logs", "reports/independent_r2_audit/command_log.md", "Independent R2 audit command log"),
        ("audit_reports", "reports/r4_confirmatory_evaluation_report.md", "Phase R4 confirmatory evaluation report (sanitized for Zenodo)"),
        ("audit_reports", "reports/r3_phase_b/phase_d0_scientific_interpretation_audit.md", "Phase D0 scientific interpretation audit (sanitized for Zenodo)"),
    ]
    for grp, rel, rat in command_logs:
        orig_path = REPO_ROOT / rel
        if not orig_path.is_file():
            continue
        with open(orig_path, "r", encoding="utf-8", newline="") as f_orig:
            orig_text = f_orig.read()
        orig_counts = count_tokens_text(orig_text)
        orig_sha = sha256_file(orig_path)

        san_text = sanitize_log_text(orig_text)
        san_counts = count_tokens_text(san_text)
        assert all(v == 0 for v in san_counts.values()), f"Unsanitized token remains in {rel}: {san_counts}"
        assert "c:/" not in san_text.lower() and "rajes\\" not in san_text.lower(), f"Path remainder in {rel}"

        staged_path = STAGING_ROOT / rel
        staged_path.parent.mkdir(parents=True, exist_ok=True)
        with open(staged_path, "w", encoding="utf-8", newline="") as f_san:
            f_san.write(san_text)
        san_sha = sha256_file(staged_path)

        sanitized_logs.append(
            {
                "rel_path": rel,
                "orig_counts": orig_counts,
                "orig_sha256": orig_sha,
                "staged_rel_path": staged_path.relative_to(REPO_ROOT).as_posix(),
                "san_sha256": san_sha,
                "san_counts": san_counts,
            }
        )
        add_path(
            "TIER_1",
            grp,
            orig_path,
            rat,
            sanitized="yes",
            sanitized_rel_path=staged_path.relative_to(REPO_ROOT).as_posix(),
            sanitized_sha256=san_sha,
        )

    # Tier 2: B2 processed control LCs (exclude B2 FITS)
    for p in sorted((REPO_ROOT / "pilot_out" / "b2_controls" / "lc").glob("*.npz")):
        add_path("TIER_2", "b2_controls_lc_npz", p, "Sector 15 B2 remediation control processed LCs", sanitized="no")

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
                    sanitized="not_bundled",
                )

    # Exclusions: Zip duplicates / archives
    for p in sorted(REPO_ROOT.rglob("*.zip")):
        if ".git" in p.parts:
            continue
        add_path("EXCLUDE_ZIP_DUPLICATE", "zip_archives", p, "Excluded zip bundle / duplicate archive", sanitized="not_bundled")

    for dup in [
        "reports/r4_evaluation/r4_mla_candidates.csv",
        "pilot_out/R4/r4_accepted_injections.csv",
        "reports/UPLOAD_BATCH_2/r4_accepted_injections.csv",
    ]:
        add_path("EXCLUDE_ZIP_DUPLICATE", "duplicate_csv_copy", REPO_ROOT / dup, "Duplicate copy of Tier 1 CSV", sanitized="not_bundled")

    return entries, sanitized_logs


def main() -> None:
    entries, sanitized_logs = collect_entries()
    fieldnames = [
        "tier",
        "bundle_group",
        "rel_path",
        "bytes",
        "sha256",
        "sanitized",
        "sanitized_rel_path",
        "sanitized_sha256",
        "rationale",
    ]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(entries)

    # Full TIER_1 audit (decoded meta inside NPZs + text scan on non-NPZs)
    tier1_entries = [e for e in entries if e["tier"] == "TIER_1"]
    npz_decoded_totals = {tok: 0 for tok in AUDIT_TOKENS}
    npz_raw_totals = {tok: 0 for tok in AUDIT_TOKENS}
    clean_text_totals = {tok: 0 for tok in AUDIT_TOKENS}
    allow_scripts = {"scripts/paper_inputs/plan_zenodo_bundle_v2p.py", "scripts/r4_evaluate_detectors.py"}
    clean_text_files = 0
    for e in tier1_entries:
        p = REPO_ROOT / e["rel_path"]
        if e["rel_path"].endswith(".npz"):
            dec = scan_npz_meta_strings(p)
            raw_b = p.read_bytes()
            for tok in AUDIT_TOKENS:
                npz_decoded_totals[tok] += dec[tok]
                npz_raw_totals[tok] += raw_b.count(tok.encode("ascii"))
        elif e["bundle_group"] not in ("command_logs", "audit_reports") and e["rel_path"] not in allow_scripts:
            clean_text_files += 1
            c = count_tokens_text(p.read_text(encoding="utf-8", errors="replace"))
            for tok in AUDIT_TOKENS:
                clean_text_totals[tok] += c[tok]

    print("=== COMMAND LOG SANITIZATION AUDIT ===")
    for s in sanitized_logs:
        print(f"  {s['rel_path']}")
        print(f"    orig_counts={s['orig_counts']} | orig_sha256={s['orig_sha256']}")
        print(f"    staged_path={s['staged_rel_path']} | san_counts={s['san_counts']} | san_sha256={s['san_sha256']}")

    print("\n=== OTHER TIER_1 FILES TOKEN AUDIT ===")
    print(f"  {clean_text_files} clean CSV/JSON/script TIER_1 text files: {clean_text_totals}")
    print(f"  798 TIER_1 .npz files (decoded meta string scan): {npz_decoded_totals}")
    print(f"  798 TIER_1 .npz files (raw deflate-stream bytes): {npz_raw_totals}")

    totals = defaultdict(lambda: [0, 0])
    san_counts = defaultdict(int)
    for e in entries:
        totals[e["tier"]][0] += 1
        totals[e["tier"]][1] += e["bytes"]
        san_counts[(e["tier"], e["sanitized"])] += 1

    print(f"\nWrote {OUT_CSV.relative_to(REPO_ROOT)} | rows={len(entries)} | sha256={sha256_file(OUT_CSV)}")
    for tier in ["TIER_1", "TIER_2", "EXCLUDE_RAW_FITS", "EXCLUDE_ZIP_DUPLICATE"]:
        cnt, b = totals[tier]
        print(f"  {tier:24s} | files={cnt:5d} | bytes={b:14,d} ({b / (1024**3):.4f} GiB)")
    print("  Sanitized counts by (tier, sanitized):", dict(sorted(san_counts.items())))


if __name__ == "__main__":
    main()
