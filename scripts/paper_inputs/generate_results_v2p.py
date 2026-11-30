#!/usr/bin/env python3
"""
scripts/paper_inputs/generate_results_v2p.py
==========================================
Build protocol_deviation_ledger_v2p.csv from protocol_deviation_ledger_v2o.csv
WITHOUT modifying v2m or v2o outputs:
  - DEV-04, DEV-05, DEV-20 -> category = compliance_check
  - DEV-22, DEV-23         -> category = protocol_design_limitation
  - DEV-24                 -> category = exploratory_analysis (unchanged)
  - DEV-01 date_source     -> quotes protocols/Protocol_Hash.txt:L6 verbatim + UTC conversion (2026-11-12T13:15:00Z)
"""

from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LEDGER_V2O = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "protocol_deviation_ledger_v2o.csv"
LEDGER_V2P = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "protocol_deviation_ledger_v2p.csv"
PROTOCOL_HASH_TXT = REPO_ROOT / "protocols" / "Protocol_Hash.txt"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    l6 = PROTOCOL_HASH_TXT.read_text(encoding="utf-8").splitlines()[5].strip()
    assert l6 == "**Freeze Date:** 2026-11-12T18:45:00+05:30", f"Unexpected L6: {l6!r}"

    with open(LEDGER_V2O, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    reclassify = {
        "DEV-04": "compliance_check",
        "DEV-05": "compliance_check",
        "DEV-20": "compliance_check",
        "DEV-22": "protocol_design_limitation",
        "DEV-23": "protocol_design_limitation",
    }

    for r in rows:
        rid = r["id"]
        if rid in reclassify:
            r["category"] = reclassify[rid]
        if rid == "DEV-24":
            r["disclosed_in_readme"] = "Y"
        if rid == "DEV-01":
            r["date_source"] = (
                'artifacts/ml_a/weights-v2-selected/meta.json "created_utc": "2026-11-12T11:38:01.217557+00:00"; '
                f'protocols/Protocol_Hash.txt:L6 verbatim: "{l6}" (UTC: 2026-11-12T13:15:00Z)'
            )

    with open(LEDGER_V2P, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(r["category"] for r in rows)
    print(f"Wrote {LEDGER_V2P.relative_to(REPO_ROOT)} | rows={len(rows)} | sha256={sha256_file(LEDGER_V2P)}")
    print("Category counts:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
