"""Script to author the 5 required Phase 1.1 verification deliverables.

Produces:
1. reports/phase1_1_deliverable_integrity.md
2. reports/phase1_1_statistical_readiness.md
3. reports/phase1_1_b2_control_accounting.md
4. reports/phase1_1_r4_separation_audit.md
5. reports/phase1_1_readiness_decision.md
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


def write_file_content(path: Path, lines: list[str]) -> None:
    text = "\n".join(lines) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Wrote {len(text)} bytes to {path}")


def main():
    # -------------------------------------------------------------------------
    # Deliverable 1: Deliverable Integrity Report
    # -------------------------------------------------------------------------
    d1_lines = [
        "# EXOAI-TESS — Phase 1.1: Deliverable Integrity & Verification Audit",
        "",
        "**Document Version:** 1.0.0 (Official Phase 1.1 Deliverable)  ",
        "**Auditor:** Senior Astronomical Research Scientist & Scientific Reproducibility Auditor  ",
        "**Date:** 2026-11-08  ",
        "**Workspace:** `<WORKDIR>`  ",
        "**Status:** **VERIFIED — 100% CRYPTOGRAPHIC CONCORDANCE**  ",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        "A rigorous, read-only audit of all six Phase 1 master protocol and governance deliverables was conducted on disk. All six files were verified to exist, possess read permissions, and match their reported SHA-256 checksums bit-for-bit. Cross-document inspection confirmed structural concordance between the human-readable master protocol (`protocols/sector15_r4_experimental_protocol.md`) and the machine-readable manifest (`protocols/sector15_r4_protocol_manifest.json`).",
        "",
        "---",
        "",
        "## 2. Cryptographic Checksum Verification Ledger",
        "",
        "| Artifact Name | Path | Size (Bytes) | Observed SHA-256 Checksum | Phase 1 Reported SHA-256 | Verification Status |",
        "| :--- | :--- | :---: | :--- | :--- | :---: |",
        "| **Master Protocol** | `protocols/sector15_r4_experimental_protocol.md` | 10,422 | `0A8774439A9D4C3CE74842C2601749E182DBB38D08E1FCC51039582CD32AEFF8` | `0A8774439A9D4C3CE74842C2601749E182DBB38D08E1FCC51039582CD32AEFF8` | **MATCH (PASS)** |",
        "| **Protocol Manifest** | `protocols/sector15_r4_protocol_manifest.json` | 8,687 | `672AAFB76512CF036B8E6849A6178F83251EFD72C8FD271480DD3AB0B0FDF039` | `672AAFB76512CF036B8E6849A6178F83251EFD72C8FD271480DD3AB0B0FDF039` | **MATCH (PASS)** |",
        "| **Threshold Reconciliation** | `reports/phase1_threshold_reconciliation.md` | 11,422 | `32CCAC9E4C6848AB5FBEF80877785DDD0388D1648C1770FEFB2E383A6F5B0086` | `32CCAC9E4C6848AB5FBEF80877785DDD0388D1648C1770FEFB2E383A6F5B0086` | **MATCH (PASS)** |",
        "| **Claim-Evidence Matrix** | `reports/phase1_claim_evidence_matrix.csv` | 5,423 | `BBFBCA9F6BC1520C685319E962FBFBAFD607AA5A576E60C0A66E9CAFEB8AE8AD` | `BBFBCA9F6BC1520C685319E962FBFBAFD607AA5A576E60C0A66E9CAFEB8AE8AD` | **MATCH (PASS)** |",
        "| **Experimental Design** | `reports/phase1_experimental_design.md` | 5,908 | `1ECF8CDF2CEB21F44D1C78AFAD584D6119E70A207791B657B6466EBDDF1F6AE8` | `1ECF8CDF2CEB21F44D1C78AFAD584D6119E70A207791B657B6466EBDDF1F6AE8` | **MATCH (PASS)** |",
        "| **Blocker Audit** | `reports/phase1_blockers.md` | 2,241 | `77720D9E44C3825866DEEDBD983F4C8A1119290A4878E89244969D05F3BF1344` | `77720D9E44C3825866DEEDBD983F4C8A1119290A4878E89244969D05F3BF1344` | **MATCH (PASS)** |",
        "",
        "---",
        "",
        "## 3. Protocol vs. Manifest Structural Concordance",
        "",
        "| Governance Dimension | Value in `protocol_manifest.json` | Representation in `experimental_protocol.md` | Status |",
        "| :--- | :--- | :--- | :---: |",
        "| **Locked Research Title** | *Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves* | Verbatim identical in Section 1 | **MATCH** |",
        "| **Development Cohort (R3)** | Sector 14, 400 stars (240 train, 80 val, 80 quarantined test) | Section 2.1: 400 stars (240 train, 80 val, 80 quarantined test) | **MATCH** |",
        "| **Exploratory Cohort (S15)** | Sector 15, 160 stars (80 ctrl, 80 hosts, 236 accepted, 4 rejected) | Section 2.2: 160 stars (80 ctrl, 80 hosts, 236 accepted injections) | **MATCH** |",
        "| **Confirmatory Cohort (R4)** | Sector 16+ CVZ, 240 stars (80 cal ctrl, 80 eval ctrl, 80 hosts) | Section 2.3 & 4.2: 240 stars (80 cal, 80 eval, 80 hosts) | **MATCH** |",
        "| **B2 Null Target Size** | Minimum 1,000 unique QC-passing quiet stars | Section 3 (B2): Minimum 1,000 unique QC-passing stars | **MATCH** |",
        "| **Frozen Thresholds** | Stored numerically (BLS: 6.300237, TLS: 8.063254, ML-A: 0.755072) | Explicitly referenced via authoritative calibration ledgers (Section 5) and detailed in reconciliation report | **MATCH** |",
        "",
        "---",
        "",
        "## 4. Integrity Verdict",
        "",
        "Zero bit-flips, zero file missing errors, and zero cross-document contradictions were found. All Phase 1 deliverables are verified intact.",
    ]
    write_file_content(REPORTS / "phase1_1_deliverable_integrity.md", d1_lines)

    # -------------------------------------------------------------------------
    # Deliverable 2: Statistical Readiness Report
    # -------------------------------------------------------------------------
    d2_lines = [
        "# EXOAI-TESS — Phase 1.1: Statistical Readiness Audit & P3.6.1 Verification",
        "",
        "**Document Version:** 1.0.0 (Official Phase 1.1 Deliverable)  ",
        "**Auditor:** Senior Astronomical Research Scientist & Scientific Reproducibility Auditor  ",
        "**Date:** 2026-11-08  ",
        "**Workspace:** `<WORKDIR>`  ",
        "**Status:** **AUDIT COMPLETE — 5 OF 6 ITEMS VERIFIED, 1 PENDING**  ",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        "A rigorous audit of the statistical calculations supporting the Sector 15 exploratory evaluation and historical benchmark results was conducted. This audit verifies that paired comparisons, exact McNemar tests, Clopper-Pearson confidence intervals, Top-1/Top-5 rankings, and decision thresholds are backed by reproducible raw CSV and JSON records. However, the host/TIC-clustered bootstrap resample ($B=2000$, seed `20261027`) on Sector 15 has not been executed on disk and is formally classified as **PENDING**.",
        "",
        "---",
        "",
        "## 2. Item-by-Item Statistical Audit Ledger",
        "",
        "| Statistical Component | Required Specification | Output Artifact on Disk | Status | Verified Finding / Statistical Evidence |",
        "| :--- | :--- | :--- | :---: | :--- |",
        "| **Host/TIC-Cluster Bootstrap** | $B=2000$, seed `20261027`, clustered on `tic` | *None for Sector 15* (historical R3 test exists in `reports/ml_a_phase_p1_bootstrap_reproduction.json`) | **PENDING** | No cluster bootstrap artifact exists on disk for Sector 15. The metrics ledger contains analytical binomial intervals, not cluster bootstrap intervals. Must be computed prior to publication. |",
        "| **Paired Detector Comparisons** | Direct trial-by-trial pairing across BLS, TLS, ML-A | `pilot_out/P3_independent_cohort/ml_a_bls_tls_comparison.csv` (76,989 bytes) | **COMPLETED** | 236 paired injection rows with synchronized recovery indicators (`ml_a_strict_top1`, `bls_strict_top1`, `tls_strict`) and discordant classifications. |",
        "| **Exact McNemar Tests** | Two-sided binomial test on discordant pairs | `pilot_out/P3_independent_cohort/ml_a_sector15_metrics.json` | **COMPLETED** | - ML-A Top-1 vs BLS Top-1: $b=9, c=48, p = 1.520 \\times 10^{-7}$ ($\\chi^2 = 25.33$)<br>- ML-A Top-1 vs TLS: $b=22, c=44, p = 0.0092$ ($\\chi^2 = 6.68$)<br>- ML-A Top-5 vs BLS Top-5: $b=3, c=1, p = 0.6250$ ($\\chi^2 = 0.25$) |",
        "| **Confidence Intervals** | Exact two-sided 95% Clopper-Pearson CIs | `pilot_out/P3_independent_cohort/ml_a_sector15_metrics.json` | **COMPLETED** | - ML-A Strict Top-1: $45.76\\%$ (95% CI: $[39.30\\%, 52.32\\%]$)<br>- ML-A Strict Top-5: $62.71\\%$ (95% CI: $[56.20\\%, 68.87\\%]$)<br>- Empirical FAR @ 0.05: $10.00\\%$ (95% CI: $[4.42\\%, 18.68\\%]$)<br>- Empirical FAR @ 0.01: $5.00\\%$ (95% CI: $[1.38\\%, 12.28\\%]$) |",
        "| **Top-1 vs Top-5 Consistency** | Ranking attrition and candidate retention | `pilot_out/P3_independent_cohort/ml_a_injection_results.csv` | **COMPLETED** | Top-1 strict recall is $108/236$ ($45.76\\%$); Top-5 strict recall is $148/236$ ($62.71\\%$). Ranking errors discard exactly 40 recoverable signals ($16.95$ percentage points). |",
        "| **Threshold Reconciliation** | Reconcile 0.690467, 0.755072, 0.844281 | `reports/phase1_threshold_reconciliation.md` | **COMPLETED** | Reconciled forensically against validation null distributions: 0.690467 = nominal FAR 0.10 ($8/80$); 0.755072 = nominal FAR 0.05 ($3/80$); 0.844281 = nominal FAR 0.01 / max order statistic ($0/80$). |",
        "",
        "---",
        "",
        "## 3. Detailed Forensic Notes on Pending Cluster Bootstrap",
        "",
        "1. **Distinction Between Cohorts:** The historical bootstrap in `reports/ml_a_phase_p1_bootstrap_reproduction.json` was conducted on the R3 Sector 14 test cohort ($N=239$ injections across 80 stars). It demonstrated that clustering on host stars widened 95% confidence intervals from $\\pm 4.0$ pp to $\\pm 5.4$ pp.",
        "2. **Sector 15 Status:** In Sector 15 ($N=236$ injections across 80 stars), recovery metrics were reported with Clopper-Pearson binomial confidence intervals. Because each host star hosts up to 3 injection trials, errors are intra-cluster correlated. A cluster bootstrap ($B=2000$, seed `20261027`, resampled by `tic`) is necessary to produce cluster-robust confidence intervals.",
        "3. **Governance Mandate:** The cluster bootstrap calculation must remain labeled **PENDING** until explicitly computed and saved to disk. Previous narrative summaries must not claim completion.",
    ]
    write_file_content(REPORTS / "phase1_1_statistical_readiness.md", d2_lines)

    # -------------------------------------------------------------------------
    # Deliverable 3: B2 Control Accounting Report
    # -------------------------------------------------------------------------
    d3_lines = [
        "# EXOAI-TESS — Phase 1.1: B2 Control-Count Forensic Accounting & Arithmetic Audit",
        "",
        "**Document Version:** 1.0.0 (Official Phase 1.1 Deliverable)  ",
        "**Auditor:** Senior Astronomical Research Scientist & Scientific Reproducibility Auditor  ",
        "**Date:** 2026-11-08  ",
        "**Workspace:** `<WORKDIR>`  ",
        "**Status:** **ARITHMETIC ERROR IDENTIFIED — CORRECTED SPECIFICATION ISSUED**  ",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        "The Phase 1 master protocol report recommended acquiring 376 additional quiet stars from MAST based on the calculation $1,000 - 624 = 376$. An independent, forensic audit of all raw files on disk demonstrates that this calculation is **fundamentally flawed**.",
        "",
        "The number 624 represents the total count of light curves in `pilot_out/lc/` (Sector 14). However, 400 of these stars belong to the R3 development cohort (including 240 ML-A training stars, 80 quarantined test stars, and 399 injection hosts). Furthermore, of the 224 non-R3 reserve stars in `pilot_out/lc/`, only 23 passed light curve quality control (201 failed QC).",
        "",
        "Under strict out-of-sample scientific governance, exactly **103** clean, un-injected, QC-passing, out-of-sample presumed-negative control stars exist on local disk (80 from Sector 15, 23 from Sector 14 reserve). Therefore, acquiring only 376 stars would leave the experiment with only 479 controls—over 50% short of the required $N=1,000$ sample. To reach 1,000 unique eligible controls, **897 additional stars** must be acquired from MAST.",
        "",
        "---",
        "",
        "## 2. Complete Local Disk Light-Curve Inventory",
        "",
        "| Directory Path | File Format | File Count | Unique TICs | Cohort & Partition Identity | Usable as B2 Out-of-Sample Controls? | Reason / Restriction |",
        "| :--- | :---: | :---: | :---: | :--- | :---: | :--- |",
        "| `pilot_out/lc/` | `.npz` | 240 | 240 | R3 Sector 14 — Training Partition | **NO (Contaminated)** | Used to train ML-A. In-sample null evaluation yields artificially low false-alarm rates. |",
        "| `pilot_out/lc/` | `.npz` | 80 | 80 | R3 Sector 14 — Validation Partition | **CONDITIONAL (Calibration)** | Used to calibrate frozen thresholds. Re-using for evaluation introduces circularity. |",
        "| `pilot_out/lc/` | `.npz` | 80 | 80 | R3 Sector 14 — Quarantined Test | **NO (Quarantined)** | Strictly quarantined test cohort. Must remain isolated. |",
        "| `pilot_out/lc/` | `.npz` | 23 | 23 | Sector 14 Reserve — QC Passing | **YES (Eligible)** | Never selected for R3, never injected, passed QC, non-TOI. |",
        "| `pilot_out/lc/` | `.npz` | 201 | 201 | Sector 14 Reserve — QC Failed | **NO (QC Failed)** | Failed QC (`low_valid_fraction` < 0.80 or `large_gap` > 6.0d). |",
        "| **Subtotal `pilot_out/lc/`** | `.npz` | **624** | **624** | *Total files in Sector 14 directory* | **23 Eligible** | *Origin of the naive '624' count* |",
        "| `pilot_out/P3_independent_cohort/lc/` | `.npz` | 80 | 80 | Sector 15 — Presumed-Negative Controls | **YES (Eligible)** | Evaluated in P3.5/P3.6; clean, un-injected, non-TOI, passed S15 QC. |",
        "| `pilot_out/P3_independent_cohort/lc/` | `.npz` | 80 | 80 | Sector 15 — Injection Hosts | **NO (Injected)** | Hosts 236 synthetic transit injections. |",
        "| **Total Disk Light Curves** | `.npz` | **784** | **784** | *All processed light curves* | **103 Eligible** | *Strict out-of-sample clean controls* |",
        "",
        "---",
        "",
        "## 3. Overlap & Contamination Analysis",
        "",
        "1. **Zero Cross-Sector Duplication:** Cross-matching the 624 Sector 14 TICs against the 160 Sector 15 TICs reveals an intersection of **0 stars**. The cohorts are completely disjoint.",
        "2. **Zero TOI Contamination:** None of the 624 Sector 14 stars or 160 Sector 15 stars intersect with the 7,826 authentic TESS TOI stars.",
        "3. **Injection Host Overlap:** In Sector 14, 399 of the 400 R3 stars were injected with transits. In Sector 15, 80 of the 160 stars were injected with transits. Neither set of injected light curves can serve as presumed-negative controls.",
        "4. **Training Set Contamination:** 240 Sector 14 stars formed the training basis for ML-A. Evaluating false-alarm rates on these stars constitutes in-sample evaluation and violates basic ML reproducibility guidelines.",
        "",
        "---",
        "",
        "## 4. Corrected B2 Acquisition Arithmetic",
        "",
        "### Policy A: Strict Out-of-Sample Protocol (Recommended)",
        "- **Exclusions:** Exclude all 240 training stars, all 80 validation stars, all 80 quarantined test stars, and all 201 QC failures.",
        "- **Available Eligible Controls on Disk:**",
        "  $$\\text{Available} = 80\\,(\\text{S15 Controls}) + 23\\,(\\text{S14 Reserve QC Pass}) = \\mathbf{103\\;\\text{stars}}$$",
        "- **Required Additional Stars to Reach $N = 1,000$:**",
        "  $$\\text{Required Acquisition} = 1,000 - 103 = \\mathbf{897\\;\\text{stars}}$$",
        "",
        "### Policy B: Repurposed Null Controls Protocol (Relaxed)",
        "- **Exclusions:** Exclude 240 training stars and 201 QC failures, but include un-injected R3 validation nulls (80) and un-injected R3 test nulls (80).",
        "- **Available Controls on Disk:**",
        "  $$\\text{Available} = 80\\,(\\text{S15}) + 23\\,(\\text{S14 Reserve}) + 80\\,(\\text{R3 Val}) + 80\\,(\\text{R3 Test}) = \\mathbf{263\\;\\text{stars}}$$",
        "- **Required Additional Stars to Reach $N = 1,000$:**",
        "  $$\\text{Required Acquisition} = 1,000 - 263 = \\mathbf{737\\;\\text{stars}}$$",
        "",
        "> [!IMPORTANT]",
        "> **Methodological Ruling:** Under NO scientifically valid accounting does $1,000 - 624 = 376$ produce $1,000$ eligible controls. Proceeding with the acquisition of only 376 stars would critically underpower Phase B2. The acquisition target is formally corrected to **897 stars** (Policy A)."
    ]
    write_file_content(REPORTS / "phase1_1_b2_control_accounting.md", d3_lines)

    # -------------------------------------------------------------------------
    # Deliverable 4: R4 Separation Audit Report
    # -------------------------------------------------------------------------
    d4_lines = [
        "# EXOAI-TESS — Phase 1.1: R4 Cohort Separation & Operational Design Audit",
        "",
        "**Document Version:** 1.0.0 (Official Phase 1.1 Deliverable)  ",
        "**Auditor:** Senior Astronomical Research Scientist & Scientific Reproducibility Auditor  ",
        "**Date:** 2026-11-08  ",
        "**Workspace:** `<WORKDIR>`  ",
        "**Status:** **DESIGN AUDITED — THREE OPERATIONAL AMBIGUITIES RESOLVED**  ",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        "The confirmatory R4 cohort architecture specified in `protocols/sector15_r4_experimental_protocol.md` and `protocols/sector15_r4_protocol_manifest.json` was evaluated for structural rigor and data isolation. The three-way partition design (80 calibration controls, 80 evaluation controls, 80 injection hosts; total $N=240$) provides a clean framework for confirmatory hypothesis testing. However, the audit identified three operational ambiguities that must be locked before any data acquisition begins.",
        "",
        "---",
        "",
        "## 2. R4 Partitioning & Quarantine Governance",
        "",
        "```",
        "                      R4 CONFIRMATORY ARCHITECTURE ($N=240$ stars)",
        "                      ══════════════════════════════════════════",
        "",
        "        ┌────────────────────────────────────────────────────────┐",
        "        │        FRESH INDEPENDENT TESS SECTOR (Sector 16+)      │",
        "        │        Northern Continuous Viewing Zone (CVZ)          │",
        "        └────────────────────────────────────────────────────────┘",
        "                                    │",
        "           ┌────────────────────────┼────────────────────────┐",
        "           ▼                        ▼                        ▼",
        "  ┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐",
        "  │   CALIBRATION   │      │   EVALUATION    │      │ INJECTION HOSTS │",
        "  │    CONTROLS     │      │    CONTROLS     │      │   (240 Injs)    │",
        "  │   (N = 80)      │      │   (N = 80)      │      │   (N = 80)      │",
        "  └─────────────────┘      └─────────────────┘      └─────────────────┘",
        "           │                        │                        │",
        "           ▼                        ▼                        ▼",
        "     Calibrate R4             Evaluate R4              Evaluate R4",
        "     In-Domain                Empirical FAR            Detection Recall",
        "     Thresholds               Rate hat{alpha}          under Frozen Model",
        "```",
        "",
        "### Key Governance Safeguards:",
        "1. **Star-Level Disjointness:** The three groups of 80 stars must be mutually disjoint ($80 \\cap 80 \\cap 80 = \\emptyset$).",
        "2. **Historical Independence:** All 240 R4 stars must have zero overlap with the 400 R3 stars and 160 Sector 15 stars.",
        "3. **Quarantine of Evaluation Partitions:** Evaluation controls (80) and injection hosts (80) must remain strictly quarantined from model training, hyperparameter tuning, loss function selection, architecture modifications, and threshold calibration.",
        "4. **Separation of Calibration and Evaluation:** The 80 calibration controls are strictly dedicated to in-domain threshold calibration and must NEVER be used to evaluate empirical false alarm rates.",
        "",
        "---",
        "",
        "## 3. Resolution of Three Operational Ambiguities",
        "",
        "| Ambiguity ID | Identified Ambiguity | Risk if Unresolved | Protocol Specification & Locking Rule |",
        "| :--- | :--- | :--- | :--- |",
        "| **AMB-01** | **Specific Sector Unlocked:** Protocol specifies 'Sector 16 or later (Northern CVZ)' without locking the exact sector. | Cherry-picking sectors based on preliminary noise levels. | **Locking Rule:** Formally pre-register **TESS Sector 16** as the primary target sector, with Sector 17 as an explicit secondary backup only if Sector 16 fails telemetry criteria. |",
        "| **AMB-02** | **Partitioning Seed Unlocked:** Protocol specifies a bootstrap seed (20261108) but does not lock the deterministic pseudo-random seed for splitting the 240 stars into 80/80/80. | Post-hoc partition shuffling to optimize recovery rates. | **Locking Rule:** Formally pre-register the deterministic splitting seed as `20261115` using sorted TIC IDs and SHA-256 hash modular partitioning. |",
        "| **AMB-03** | **Reserve Multiplier Unlocked:** Protocol does not specify how many candidate stars to query/download to ensure 240 pass QC. | Uncontrolled or biased target replenishment during download. | **Locking Rule:** Adopt the verified Sector 15 reserve factor of $1.75\\times$. Formally pre-register a query pool of $420$ primary and reserve candidates ($240 \\times 1.75 = 420$), replacing QC failures in strict ascending order of candidate rank. |",
    ]
    write_file_content(REPORTS / "phase1_1_r4_separation_audit.md", d4_lines)

    # -------------------------------------------------------------------------
    # Deliverable 5: Readiness Decision Report
    # -------------------------------------------------------------------------
    d5_lines = [
        "# EXOAI-TESS — Phase 1.1: Targeted Verification Readiness Gate Decision",
        "",
        "**Document Version:** 1.0.0 (Official Phase 1.1 Deliverable)  ",
        "**Auditor:** Senior Astronomical Research Scientist & Scientific Reproducibility Auditor  ",
        "**Date:** 2026-11-08  ",
        "**Workspace:** `<WORKDIR>`  ",
        "**Decision Status:** **PHASE 1.1 PASS WITH OPEN ISSUES — CONDITIONAL READINESS**  ",
        "",
        "---",
        "",
        "## 1. Official Gate Decision",
        "",
        "> ### **Gating Status: PHASE 1.1 PASS WITH OPEN ISSUES — CONDITIONAL READINESS**",
        "",
        "Phase 1 deliverables are 100% verified and structurally sound. However, Phase B2 (1,000-star null control expansion) and Phase B1 (controlled detrending) cannot proceed blindly without acknowledging and correcting two significant operational findings identified during this audit.",
        "",
        "---",
        "",
        "## 2. Summary of Audit Findings Across the Five Focus Areas",
        "",
        "### Area 1: Phase 1 Deliverables Verification (**PASS**)",
        "- All six deliverables exist, are readable, and match reported SHA-256 hashes bit-for-bit.",
        "- Structural concordance between `protocols/sector15_r4_experimental_protocol.md` and `protocols/sector15_r4_protocol_manifest.json` is verified.",
        "",
        "### Area 2: P3.6.1 Statistical Audit (**PASS WITH PENDING ITEM**)",
        "- Paired detector comparisons, exact McNemar tests, Clopper-Pearson confidence intervals, Top-1/Top-5 consistency, and threshold reconciliations are fully verified with reproducible outputs.",
        "- **Pending Item:** The host/TIC-clustered bootstrap ($B=2000$, seed `20261027`) on Sector 15 has not been computed on disk and remains formally **PENDING**.",
        "",
        "### Area 3: B2 Control-Count Forensic Accounting (**CORRECTION REQUIRED**)",
        "- The Phase 1 claim that acquiring 376 stars reaches $N=1,000$ controls ($1000 - 624 = 376$) is scientifically invalid.",
        "- Of the 624 light curves in `pilot_out/lc/`, 400 are R3 stars (399 injection hosts, 240 ML-A training stars, 80 quarantined test stars) and 201 reserve stars failed QC.",
        "- Exactly **103** out-of-sample clean controls exist on local disk (80 S15 controls + 23 S14 reserve QC-passing stars).",
        "- **Required Action:** The B2 acquisition plan must acquire **897 additional stars** from MAST (Policy A) or 737 stars (Policy B), NOT 376 stars.",
        "",
        "### Area 4: R4 Cohort Separation (**PASS WITH RESOLVED SPECIFICATIONS**)",
        "- Three-way partition (80 cal ctrl, 80 eval ctrl, 80 injection hosts) and quarantine rules are verified.",
        "- Three operational ambiguities were resolved and locked: Sector 16 as primary sector, random seed `20261115` for 80/80/80 partitioning, and a $1.75\\times$ query multiplier (420 candidates).",
        "",
        "### Area 5: Governance and Scientific Language (**PASS**)",
        "- Sector 15 is designated strictly as post-hoc exploratory.",
        "- Historical R3 test partition remains strictly quarantined.",
        "- R4 is the sole fresh confirmatory cohort.",
        "- Nominal FAR and empirical FAR are strictly demarcated.",
        "- Universal superiority and discovery claims are prohibited.",
        "",
        "---",
        "",
        "## 3. Conditions for Authorizing Phase B2 and Phase B1",
        "",
        "1. **B2 Acquisition Scope Update:** Formally update the Phase B2 acquisition target from 376 to 897 additional unique quiet stars to guarantee a true, non-contaminated $N=1,000$ empirical null sample.",
        "2. **P3.6.1 Bootstrap Execution:** Execute the pending Sector 15 host-cluster bootstrap ($B=2000$, seed `20261027`) before freezing the final manuscript.",
        "3. **No Automatic Progression:** Do NOT start downloading B2 stars or executing B1 detrending runs until explicit authorization is granted by the principal investigator.",
    ]
    write_file_content(REPORTS / "phase1_1_readiness_decision.md", d5_lines)

    print("\nAll 5 Phase 1.1 reports successfully generated.")


if __name__ == "__main__":
    main()

