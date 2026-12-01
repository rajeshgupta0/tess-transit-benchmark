"""Phase B1 — Pre-Execution Verification and Scientific Readiness Auditor.

Performs all 8 mandatory pre-execution checks before Phase B1 execution:
1. Verify master experimental protocol.
2. Verify B2 deliverables and manifests.
3. Verify Sector 15 injection manifest and 236 accepted injections.
4. Verify 80 original host light curves.
5. Verify ML-A checkpoint, BLS, and TLS modules.
6. Verify Wotan biweight detrending functionality.
7. Verify command log numbering (continue from Command 336).
8. Audit existing B1 artifacts/state.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import torch

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PROTOCOLS = ROOT / "protocols"
PILOT_OUT = ROOT / "pilot_out"
INJ_DIR = PILOT_OUT / "P3_independent_cohort" / "injections"
LC_DIR = PILOT_OUT / "P3_independent_cohort" / "lc"


def sha256_file(path: Path | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    print("=" * 80)
    print("EXOAI-TESS PHASE B1: PRE-EXECUTION READINESS VERIFICATION")
    print(f"Timestamp: {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
    print("=" * 80)

    # 1. Master Protocol Verification
    proto_p = PROTOCOLS / "sector15_r4_experimental_protocol.md"
    assert proto_p.exists(), f"Missing master protocol: {proto_p}"
    print(f"[CHECK 1] Master Protocol: {proto_p.name} (SHA-256: {sha256_file(proto_p)[:16]}...)")

    # 2. B2 Deliverables Verification
    b2_manifest_p = REPORTS / "b2_control_cohort_manifest.json"
    b2_cal_p = REPORTS / "b2_calibration_manifest.csv"
    b2_eval_p = REPORTS / "b2_evaluation_manifest.csv"
    assert b2_manifest_p.exists() and b2_cal_p.exists() and b2_eval_p.exists(), "Missing B2 deliverables!"
    with open(b2_manifest_p) as f:
        b2_meta = json.load(f)["cohort_accounting"]
    assert b2_meta["total_unique_controls"] == 1000
    assert b2_meta["calibration_controls_count"] == 500
    assert b2_meta["evaluation_controls_count"] == 500
    print(f"[CHECK 2] B2 Presumed-Negative Controls: 1,000 unique stars (500 cal / 500 eval) verified.")

    # 3. Sector 15 Injection Manifest & Injections
    inj_m_p = REPORTS / "ml_a_phase_p3_sector15_injection_manifest.json"
    assert inj_m_p.exists(), f"Missing injection manifest: {inj_m_p}"
    with open(inj_m_p) as f:
        inj_data = json.load(f)
    accepted_injs = inj_data["accepted_injections"]
    assert len(accepted_injs) == 236, f"Expected 236 accepted injections, found {len(accepted_injs)}"

    missing_injs = 0
    for inj in accepted_injs:
        p = ROOT / inj["injected_npz_path"]
        if not p.exists():
            missing_injs += 1
    assert missing_injs == 0, f"Found {missing_injs} missing injection files!"
    print(f"[CHECK 3] Sector 15 Accepted Injections: Exactly {len(accepted_injs)} / 236 verified on disk.")

    # 4. Sector 15 Injection Host Light Curves
    cohort_m_p = REPORTS / "ml_a_phase_p3_sector15_final_cohort_manifest.json"
    assert cohort_m_p.exists(), f"Missing cohort manifest: {cohort_m_p}"
    with open(cohort_m_p) as f:
        cohort_data = json.load(f)
    host_stars = cohort_data["injection_host_cohort"]
    assert len(host_stars) == 80, f"Expected 80 host stars, found {len(host_stars)}"

    missing_hosts = 0
    for h in host_stars:
        p = LC_DIR / f"TIC{h['tic_id']}.npz"
        if not p.exists():
            missing_hosts += 1
    assert missing_hosts == 0, f"Found {missing_hosts} missing host files!"
    print(f"[CHECK 4] Sector 15 Host Stars: Exactly {len(host_stars)} / 80 verified on disk.")

    # 5. Checkpoints & Detectors Verification
    ckpt_p = ROOT / "artifacts" / "ml_a" / "m3_candidate_aligned_v1" / "artifact.bin"
    assert ckpt_p.exists(), f"Missing ML-A checkpoint: {ckpt_p}"
    ckpt_sha = sha256_file(ckpt_p)
    expected_sha = "EFD76A355B00054A9C1393B9D03E0BBBFAA6AE617731D58DBB06C673B600290C"
    assert ckpt_sha == expected_sha, f"ML-A checkpoint hash mismatch! {ckpt_sha} vs {expected_sha}"
    from astropy.timeseries import BoxLeastSquares
    from transitleastsquares import transitleastsquares
    from tb.detectors.ml_a import TransitCNN
    print(f"[CHECK 5] Detectors & Checkpoint: ML-A checkpoint verified (SHA-256: {ckpt_sha[:16]}...). BLS and TLS importable.")

    # 6. Wotan Biweight & Detrending Verification
    import wotan
    from tb import preprocess
    t_test = np.linspace(0, 27, 1000)
    f_test = 1.0 + 0.001 * np.random.randn(len(t_test))
    flat, trend = wotan.flatten(t_test, f_test, method="biweight", window_length=0.5, return_trend=True)
    assert len(flat) == 1000 and np.all(np.isfinite(flat))
    print(f"[CHECK 6] Detrending Module: Wotan biweight verified operational.")

    # 7. Command Log Numbering Verification
    cmd_log_p = REPORTS / "r3_phase_b" / "command_log.md"
    assert cmd_log_p.exists(), f"Missing command log: {cmd_log_p}"
    log_txt = cmd_log_p.read_text(encoding="utf-8")
    assert "### Command 336" in log_txt, "Command 336 missing from command log!"
    assert "### Command 338" not in log_txt, "Command 338 already exists in command log!"
    print(f"[CHECK 7] Command Log: Latest verified entry is Command 336/337. Next command is Command 338.")

    # 8. Existing B1 Artifacts Audit
    b1_files = list(REPORTS.glob("b1_*"))
    print(f"[CHECK 8] Existing B1 Deliverables in reports/: {len(b1_files)} files found.")
    for bf in b1_files:
        print(f"  Existing: {bf.name}")

    print("\n" + "=" * 80)
    print("PHASE B1 PRE-EXECUTION VERIFICATION: ALL 8 GATES PASS")
    print("=" * 80)


if __name__ == "__main__":
    main()
