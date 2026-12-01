# scripts/update_cmd361_log.py
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / 'reports/r3_phase_b/command_log.md'

text = LOG_PATH.read_text(encoding='utf-8')

cmd361_done = """---

### Command 361
- **Exact Command:** `python scripts/correct_and_reseal_r4_protocol.py`
- **Working Directory:** `<WORKDIR>`
- **Purpose:** R4 Protocol Consistency Correction & Re-Sealing — Archive original v1 protocol files into `protocols/archive_v1/`, apply verified corrections to CFG-12 configuration (Focal loss gamma=2.0, alpha=0.25, ranking weight 0.5, margin 1.0, lr 1e-3, dropout 0.20), clarify R4 control roles (prohibit in-domain threshold tuning for confirmatory evaluation, preserve frozen B2 threshold, designate 80 R4 calibration controls for exploratory domain drift metric F-D1), verify statistical consistency for one-sided superiority bootstrap (F-H1, F-H2), sanitize math string escapes, recompute SHA-256 hashes, re-seal `protocols/Protocol_Hash.txt`, and audit Git staging area.
- **Exit Code:** PASS (Exit code 0)
- **Findings:**
  - Preserved original v1 protocol suite in `protocols/archive_v1/`:
    - `R4_Protocol.v1.md`: `f94e1c36ccfe2d5e48b33c25b3e81554a67347a3bd8b401d5b9bfa2093b6b13f`
    - `Metrics_Definitions.v1.md`: `7262c684a0b8dc846dcad4f381ce4a6c4eedc61eac12c65f1e2e2005f8720b75`
    - `Statistical_Analysis_Plan.v1.md`: `b55cc6b7b628ee876771c7f2bf97ba16e6e1558607bb938b421fb4620153e1b7`
    - `Protocol_Hash.v1.txt`: `80fed70dfbcca83e11edfdb74f9de0878696421fc86a0770489d302c75f2d0c0`
  - Corrected ML-A v2 CFG-12 configuration in `protocols/R4_Protocol.md` to match authoritative training metadata from `configs/ml_a_v2/cfg_12.json`: Focal loss (gamma=2.0, alpha=0.25), ranking weight 0.5, margin 1.0, lr 1e-3, dropout 0.20.
  - Clarified R4 control roles: Explicitly confirmed no R4 controls are used to tune thresholds for confirmatory recovery; B2 calibration threshold (0.701942) remains frozen; 80 R4 calibration controls designated for exploratory domain-drift diagnostic metric (F-D1).
  - Verified statistical protocol consistency: Defined one-sided empirical superiority bootstrap p-value ($p_{\\text{boot, sup}}$), 95% two-sided percentile CI ($[\\Delta_{(50)}, \\Delta_{(1950)}]$), Holm-Bonferroni step-down on Family 1 ($m=2$), secondary exact McNemar test, and zero injection-level independence assumption for primary inference.
  - Sanitized all LaTeX math escapes across all protocol documents.
  - Re-sealed `protocols/Protocol_Hash.txt` (Version 2.1.0) with verified active checksums:
    - `protocols/R4_Protocol.md`: `08d52e75d6845bb1fcbe535ed02050f8c216e0fc67a51756abdf715f8a15be9f`
    - `protocols/Metrics_Definitions.md`: `1434727fd71e3102cea075ba8f9620be7b9514455cc3f05c4358a936cf51fb5f`
    - `protocols/Statistical_Analysis_Plan.md`: `4e76fbc4603d522f513a3b8373a8bce9535db207862b1259e1a1a8029a381850`
  - Checkpoint integrity re-verified: ML-A v2 (`2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2`) and historical ML-A v1 (`efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c`) remain pristine.
  - Git staging area audit: `git diff --cached` verified strictly 0 bytes.
- **Files Modified/Created:** `scripts/correct_and_reseal_r4_protocol.py`, `protocols/archive_v1/*`, `protocols/R4_Protocol.md`, `protocols/Metrics_Definitions.md`, `protocols/Statistical_Analysis_Plan.md`, `protocols/Protocol_Hash.txt`, `reports/r3_phase_b/command_log.md`.
- **Establishment:** Phase R4 Confirmatory Protocol consistency corrections completed, cryptographically verified, and re-sealed.
- **Remaining Uncertainty:** None. Protocol freeze complete. Awaiting user authorization prior to R4 data acquisition.
- **Next Planned Command:** Phase R4 target acquisition and pre-flight QC (pending explicit user directive).
"""

if '### Command 361' in text:
    parts = text.split('### Command 361')
    new_text = parts[0] + cmd361_done.lstrip()
    LOG_PATH.write_text(new_text, encoding='utf-8')
    print('Command log updated successfully with Command 361 PASS.')
else:
    print('Command 361 not found in command log.')

