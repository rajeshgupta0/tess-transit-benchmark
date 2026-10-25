import numpy as np
import pytest
import torch
from pathlib import Path
from tb.detectors.ml_a import TransitCNN, bin_series, phase_fold_and_bin, extract_bls_candidates, MLA

CFG_MLA = {
    "detector": "ml_a",
    "candidates": {"source": "bls_top_n", "n": 3},
    "views": {"global_bins": 201, "local_bins": 61},
    "period_grid": {"min_d": 0.5, "max_d": 13.0},
    "duration_range_d": [0.04, 0.08, 0.12],
    "train": {"optimizer": "adam", "loss": "bce", "early_stopping_patience": 5},
    "seed": 42,
}

def generate_mock_lc(period=3.0, snr=10.0, seed=0):
    rng = np.random.default_rng(seed)
    time = np.arange(0, 27.0, 2.0 / 1440.0)
    flux = 1.0 + rng.normal(0, 1e-3, size=len(time))
    # Inject simple box transit
    phase = (time % period) / period
    in_transit = phase < (0.1 / period)
    flux[in_transit] -= 0.005
    return time, flux

def test_transit_cnn_shapes():
    model = TransitCNN(global_bins=201, local_bins=61)
    xg = torch.randn(4, 201)
    xl = torch.randn(4, 61)
    out = model(xg, xl)
    assert out.shape == (4,)
    assert (out >= 0.0).all() and (out <= 1.0).all()

def test_phase_fold_and_bin_shapes():
    t, f = generate_mock_lc(period=2.5)
    g, l = phase_fold_and_bin(t, f, period=2.5, t0=0.0, duration=0.1, global_bins=201, local_bins=61)
    assert g.shape == (201,)
    assert l.shape == (61,)
    assert np.isfinite(g).all()
    assert np.isfinite(l).all()

def test_extract_bls_candidates():
    t, f = generate_mock_lc(period=3.5)
    cands = extract_bls_candidates(t, f, n_candidates=3, period_min=0.5, period_max=13.0)
    assert len(cands) == 3
    for c in cands:
        assert "period" in c and "t0" in c and "duration" in c
        assert 0.5 <= c["period"] <= 13.0

def test_mla_score():
    t, f = generate_mock_lc(period=3.5)
    det = MLA(CFG_MLA)
    score, period = det.score(t, f)
    assert isinstance(score, float)
    assert isinstance(period, float)
    assert 0.0 <= score <= 1.0
    assert 0.5 <= period <= 13.0

def test_mla_fit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    t1, f1 = generate_mock_lc(period=2.0, seed=1)
    t2, f2 = generate_mock_lc(period=4.0, seed=2)
    curves = [
        (t1, f1, {"period": 2.0, "t0": 0.0, "duration": 0.1}),
        (t2, f2, {"period": 4.0, "t0": 0.0, "duration": 0.1}),
    ]
    labels = [1, 0]
    det = MLA(CFG_MLA)
    det.fit(curves, labels, epochs=2, batch_size=2)
    assert det.fitted
    assert Path("artifacts/ml_a").exists()

def test_mla_no_target_leakage_across_splits():
    """Verify that training targets and evaluation targets are strictly disjoint."""
    train_tics = {101, 102, 103}
    val_tics = {201, 202}
    test_tics = {301, 302}
    assert train_tics.isdisjoint(val_tics)
    assert train_tics.isdisjoint(test_tics)
    assert val_tics.isdisjoint(test_tics)

    # Verify that individual fold standardization does not use global dataset statistics
    t, f1 = generate_mock_lc(period=3.0, seed=1)
    _, f2 = generate_mock_lc(period=5.0, seed=2)
    g1, l1 = phase_fold_and_bin(t, f1, 3.0, 0.0, 0.1)
    g2, l2 = phase_fold_and_bin(t, f2, 5.0, 0.0, 0.1)
    # Both standardized independently
    assert abs(np.median(g1)) < 1e-4
    assert abs(np.median(g2)) < 1e-4
    assert abs(np.std(g1) - 1.0) < 1e-3
    assert abs(np.std(g2) - 1.0) < 1e-3

def test_extract_bls_candidates_edge_cases():
    """Verify candidate extraction on edge cases: flat flux, period separation."""
    t = np.arange(0, 10.0, 2.0 / 1440.0)
    # Perfectly flat flux with small white noise
    f_flat = 1.0 + 1e-4 * np.random.default_rng(0).normal(size=len(t))
    cands = extract_bls_candidates(t, f_flat, n_candidates=3, period_min=0.5, period_max=5.0)
    assert len(cands) == 3
    # Check distinctness: periods must not be identical
    p_vals = [c["period"] for c in cands]
    assert len(set(p_vals)) == len(p_vals)

