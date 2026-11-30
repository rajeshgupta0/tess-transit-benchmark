"""
tests/test_ml_b_v2p.py
======================
Unit and integrity tests for exploratory ML-B ablation (Part B8):
  1. Deterministic BLS 8-feature extraction on synthetic transit light curve.
  2. Strict TRAIN-only scaler fit and zero R3-test / R4 leakage in Stage 1.
  3. Preregistration SHA-256 lock, selected ML-B1/ML-B0 artifacts, and forward pass.
  4. Frozen BLS/TLS/ML-A v2 baseline parity (173/162/44 matched-5%, 261/232/191 raw Top-1)
     and protocol_deviation_ledger_v2q.csv (DEV-25) schema checks.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.tb.detectors.ml_b import (
    FEATURE_NAMES,
    TransitCNNWithBLSFeatures,
    extract_bls_candidates_with_features,
    fit_feature_scaler,
    predict_mlb0_scores,
    transform_features,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def test_extract_bls_features_deterministic_and_finite() -> None:
    dt_day = 10.0 / (24.0 * 60.0)
    time = np.arange(0.0, 20.0, dt_day, dtype=np.float64)
    flux = np.ones_like(time, dtype=np.float64)
    period, t0, dur = 3.0, 1.5, 0.12
    phase = ((time - t0 + 0.5 * period) % period) / period - 0.5
    flux[np.abs(phase) <= (0.5 * dur / period)] -= 0.01

    c1 = extract_bls_candidates_with_features(time, flux, n_candidates=5)
    c2 = extract_bls_candidates_with_features(time, flux, n_candidates=5)

    assert len(c1) == 5
    assert c1 == c2
    assert [c["rank"] for c in c1] == [1.0, 2.0, 3.0, 4.0, 5.0]
    assert abs(c1[0]["power_ratio_top1"] - 1.0) < 1e-12
    assert c1[0]["n_transits"] >= 2.0
    for c in c1:
        for fname in FEATURE_NAMES:
            assert fname in c and math.isfinite(c[fname])


def test_scaler_and_r3_split_isolation() -> None:
    scaler_path = REPO_ROOT / "artifacts" / "ml_b" / "scaler_train_stats.json"
    stage1_path = REPO_ROOT / "artifacts" / "ml_b" / "stage1_summary_v2p.json"
    assert scaler_path.is_file() and stage1_path.is_file()

    scaler = json.loads(scaler_path.read_text(encoding="utf-8"))
    stage1 = json.loads(stage1_path.read_text(encoding="utf-8"))

    assert scaler["feature_names"] == list(FEATURE_NAMES)
    assert scaler["n_train_rows"] == 4765
    assert "R3 train split ONLY" in scaler["source"]
    assert all(math.isfinite(x) for x in scaler["mean"])
    assert all(math.isfinite(x) and x > 0.0 for x in scaler["std"])
    assert stage1["r4_touched"] is False
    assert stage1["scaler_sha256"] == _sha256(scaler_path)

    rng = np.random.default_rng(7)
    x_dummy = rng.normal(loc=5.0, scale=2.5, size=(64, len(FEATURE_NAMES))).astype(np.float32)
    sc_fit = fit_feature_scaler(x_dummy)
    z_dummy = transform_features(x_dummy, sc_fit)
    assert z_dummy.shape == (64, len(FEATURE_NAMES))
    assert np.allclose(z_dummy.mean(axis=0), 0.0, atol=1e-5)
    assert np.allclose(z_dummy.std(axis=0), 1.0, atol=1e-5)

    r3_split = pd.read_csv(REPO_ROOT / "targets_r3_split.csv")
    r4_man = pd.read_csv(REPO_ROOT / "reports" / "r4_acquisition" / "r4_target_manifest.csv")
    r3_tic_col = "tic" if "tic" in r3_split.columns else "tic_id"
    r4_tic_col = "tic_id" if "tic_id" in r4_man.columns else "tic"
    r3_tics = set(r3_split[r3_tic_col].astype(int))
    r4_tics = set(r4_man[r4_tic_col].astype(int))
    assert len(r3_tics & r4_tics) == 0

    r3_train_val = set(r3_split[r3_split["split"].isin(["train", "val"])][r3_tic_col].astype(int))
    r3_test = set(r3_split[r3_split["split"] == "test"][r3_tic_col].astype(int))
    assert len(r3_train_val & r3_test) == 0


def test_prereg_lock_selected_artifacts_and_forward() -> None:
    prereg_path = REPO_ROOT / "protocols" / "exploratory" / "ML_B_Preregistration_v2p.md"
    stage1 = json.loads((REPO_ROOT / "artifacts" / "ml_b" / "stage1_summary_v2p.json").read_text(encoding="utf-8"))
    meta_r4 = json.loads((REPO_ROOT / "artifacts" / "ml_b" / "r4_eval_run_metadata_v2p.json").read_text(encoding="utf-8"))

    prereg_sha = _sha256(prereg_path)
    assert prereg_sha == stage1["prereg_sha256"] == meta_r4["prereg_sha256"]

    mlb1_sel_meta = json.loads((REPO_ROOT / "artifacts" / "ml_b" / "ml_b1_selected" / "meta.json").read_text(encoding="utf-8"))
    mlb0_sel_meta = json.loads((REPO_ROOT / "artifacts" / "ml_b" / "ml_b0_selected" / "meta.json").read_text(encoding="utf-8"))
    assert mlb1_sel_meta["seed"] == stage1["selected_ml_b1_seed"] == 303
    assert mlb0_sel_meta["seed"] == stage1["selected_ml_b0_seed"] == 42

    assert _sha256(REPO_ROOT / "artifacts" / "ml_b" / "ml_b1_selected" / "artifact.bin") == mlb1_sel_meta["artifact_bin_sha256"]
    assert _sha256(REPO_ROOT / "artifacts" / "ml_b" / "ml_b0_selected" / "ml_b0_model.json") == mlb0_sel_meta["artifact_json_sha256"]

    model = TransitCNNWithBLSFeatures()
    ckpt = torch.load(REPO_ROOT / "artifacts" / "ml_b" / "ml_b1_selected" / "artifact.bin", map_location="cpu", weights_only=False)
    state = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
    model.load_state_dict(state)
    model.eval()

    with torch.no_grad():
        xg = torch.zeros((4, 201), dtype=torch.float32)
        xl = torch.zeros((4, 61), dtype=torch.float32)
        xf = torch.zeros((4, len(FEATURE_NAMES)), dtype=torch.float32)
        probs = model(xg, xl, xf)
        logits = model(xg, xl, xf, return_logits=True)
    assert probs.shape == (4,) and logits.shape == (4,)
    assert torch.all((probs >= 0.0) & (probs <= 1.0))

    mlb0_model = json.loads((REPO_ROOT / "artifacts" / "ml_b" / "ml_b0_selected" / "ml_b0_model.json").read_text(encoding="utf-8"))
    p0 = predict_mlb0_scores(mlb0_model, np.zeros((4, len(FEATURE_NAMES)), dtype=np.float32))
    assert p0.shape == (4,) and np.all((p0 >= 0.0) & (p0 <= 1.0))


def test_r4_ml_b_tables_parity_and_ledger_v2q() -> None:
    mf_path = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "ml_b_r4_matched_far_v2p.csv"
    df_mf = pd.read_csv(mf_path)
    raw = df_mf[df_mf["operating_point"] == "Raw Top-1"].set_index("detector")["k_hits"].to_dict()
    m5 = df_mf[df_mf["operating_point"] == "Matched 5.0% FAR"].set_index("detector")["k_hits"].to_dict()

    assert raw == {"BLS": 261, "TLS": 232, "ML-A v2": 191, "ML-B1": 248, "ML-B0": 265}
    assert m5 == {"BLS": 173, "TLS": 162, "ML-A v2": 44, "ML-B1": 163, "ML-B0": 171}

    df_ct = pd.read_csv(REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "ml_b_r4_contrasts_v2p.csv")
    assert len(df_ct) == 28
    assert df_ct["holm_p_fam28_all_fars"].notna().all()
    ct_5 = df_ct[np.isclose(df_ct["target_far"], 0.05)]
    assert len(ct_5) == 7
    assert ct_5["holm_p_fam7_at_5pct"].notna().all()

    with open(REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "protocol_deviation_ledger_v2p.csv", encoding="utf-8", newline="") as f:
        rows_v2p = list(csv.DictReader(f))
    with open(REPO_ROOT / "reports" / "paper_inputs" / "tables_v2" / "protocol_deviation_ledger_v2q.csv", encoding="utf-8", newline="") as f:
        rows_v2q = list(csv.DictReader(f))

    assert len(rows_v2q) == len(rows_v2p) + 1 == 23
    assert rows_v2q[:-1] == rows_v2p
    assert any(r["id"] == "DEV-24" and r["disclosed_in_readme"] == "Y" for r in rows_v2p)
    assert any(r["id"] == "DEV-24" and r["disclosed_in_readme"] == "Y" for r in rows_v2q)
    dev25 = rows_v2q[-1]
    assert dev25["id"] == "DEV-25"
    assert dev25["category"] == "exploratory_analysis"
    assert dev25["date_type"] == "file_mtime"
    assert dev25["disclosed_in_readme"] == "Y"
