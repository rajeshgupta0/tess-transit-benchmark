"""
tests/test_detrending_sweep_v2o.py
==================================
Unit tests verifying that setting W05_unmasked in the v2o detrending sweep
cache reproduces the frozen Phase R4 counts with tolerance 0.
"""

from pathlib import Path
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
SWEEP_DIR = REPO_ROOT / "reports" / "r4_evaluation" / "exploratory_detrending"
UNIFIED_CSV = REPO_ROOT / "reports" / "r4_evaluation" / "r4_unified_injection_eval.csv"


def test_w05_unmasked_reproduces_frozen_counts():
    cache_csv = SWEEP_DIR / "v2o_cache_W05_unmasked.csv"
    assert cache_csv.is_file(), f"Missing sweep cache: {cache_csv}"

    df_c = pd.read_csv(cache_csv)
    inj = df_c[df_c["cohort"] == "R4_INJECTION"].reset_index(drop=True)
    b2c = df_c[df_c["cohort"] == "B2_CAL"].reset_index(drop=True)
    assert len(inj) == 478
    assert len(b2c) == 539

    df_u = pd.read_csv(UNIFIED_CSV)
    acc = df_u[df_u["attempt_status"] == "ACCEPTED"].reset_index(drop=True)

    # Tolerance 0 raw Top-1 reproduction
    assert int(inj["bls_strict_top1"].astype(bool).sum()) == int(acc["bls_strict_top1"].astype(bool).sum()) == 261
    assert int(inj["tls_strict_top1"].astype(bool).sum()) == int(acc["tls_strict_top1"].astype(bool).sum()) == 232
    assert int(inj["mla_strict_top1"].astype(bool).sum()) == int(acc["mla_strict_top1"].astype(bool).sum()) == 191

    # Tolerance 0 matched-5% reproduction using protocol_round (k_fa = round(539 * 0.05) = 27)
    for score_col, flag_col, expected_k in [
        ("bls_sde", "bls_strict_top1", 173),
        ("tls_sde", "tls_strict_top1", 162),
        ("mla_score", "mla_strict_top1", 44),
    ]:
        scores_cal = np.sort(b2c[score_col].to_numpy(float))
        k_fa = int(round(len(scores_cal) * 0.05))
        tau_5 = float(scores_cal[len(scores_cal) - k_fa])
        matched5 = int((inj[flag_col].astype(bool) & (inj[score_col].to_numpy(float) >= tau_5)).sum())
        assert matched5 == expected_k, f"{score_col}: {matched5} != {expected_k}"
