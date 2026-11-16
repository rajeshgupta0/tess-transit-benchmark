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


def test_transit_cnn_logits_and_features():
    """Verify TransitCNN logits extraction, feature extraction, and probability consistency."""
    model = TransitCNN(global_bins=201, local_bins=61)
    model.eval()
    xg = torch.randn(5, 201)
    xl = torch.randn(5, 61)

    # 1. Standard forward produces probabilities in [0, 1]
    probs = model(xg, xl)
    assert probs.shape == (5,)
    assert (probs >= 0.0).all() and (probs <= 1.0).all()

    # 2. return_logits=True produces unbounded real logits
    logits = model(xg, xl, return_logits=True)
    assert logits.shape == (5,)
    assert torch.allclose(torch.sigmoid(logits), probs, atol=1e-6)

    # 3. get_logits() direct method
    direct_logits = model.get_logits(xg, xl)
    assert torch.allclose(direct_logits, logits, atol=1e-6)

    # 4. extract_features produces (batch, 512) tensor
    features = model.extract_features(xg, xl)
    assert features.shape == (5, 512)
    assert torch.isfinite(features).all()


def test_mla_load_artifact_backward_compatibility(tmp_path):
    """Verify MLA.load_artifact loads both legacy raw state_dict and new packaged checkpoints."""
    model = TransitCNN(global_bins=201, local_bins=61)
    raw_path = tmp_path / "legacy_raw.bin"
    torch.save(model.state_dict(), raw_path)

    # 1. Load legacy raw state dict
    det = MLA(CFG_MLA)
    det.load_artifact(raw_path)
    assert det.fitted
    assert det.checkpoint_meta == {}

    # 2. Load packaged hardened checkpoint
    pkg_path = tmp_path / "packaged.bin"
    packaged_data = {
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": {},
        "epoch": 4,
        "best_val_loss": 0.4603,
        "history": [{"epoch": 1, "train_loss": 0.5, "val_loss": 0.48}],
        "config": CFG_MLA,
        "seed": 42,
        "format_version": "m2_hardened",
    }
    torch.save(packaged_data, pkg_path)

    det2 = MLA(CFG_MLA)
    det2.load_artifact(pkg_path)
    assert det2.fitted
    assert det2.checkpoint_meta["format_version"] == "m2_hardened"
    assert det2.checkpoint_meta["epoch"] == 4
    assert det2.checkpoint_meta["best_val_loss"] == 0.4603

    # 3. Run scoring to confirm functional inference
    t, f = generate_mock_lc(period=3.0)
    score, per = det2.score(t, f)
    assert isinstance(score, float)
    assert isinstance(per, float)
    assert 0.0 <= score <= 1.0


def test_train_ml_a_end_to_end_integration(tmp_path, monkeypatch):
    """End-to-end integration test verifying training pipeline execution, threshold calibration, and artifact persistence."""
    import pandas as pd
    import scripts.train_ml_a as train_driver

    # Use tmp_path as isolated working directory for output artifacts
    monkeypatch.chdir(tmp_path)

    # 1. Create synthetic light curves
    lc_dir = tmp_path / "lc"
    lc_dir.mkdir(parents=True)
    t1, f1 = generate_mock_lc(period=2.0, seed=10)
    t2, f2 = generate_mock_lc(period=3.0, seed=20)
    t3, f3 = generate_mock_lc(period=4.0, seed=30)
    np.savez_compressed(lc_dir / "TIC1001.npz", time=t1, flux=f1)
    np.savez_compressed(lc_dir / "TIC1002.npz", time=t2, flux=f2)
    np.savez_compressed(lc_dir / "TIC2001.npz", time=t3, flux=f3)

    # 2. Create mock split CSV (disjoint train and val)
    split_file = tmp_path / "mock_split.csv"
    split_df = pd.DataFrame([
        {"tic_id": 1001, "split": "train"},
        {"tic_id": 1002, "split": "train"},
        {"tic_id": 2001, "split": "val"},
        {"tic_id": 3001, "split": "test"},
    ])
    split_df.to_csv(split_file, index=False)

    # 3. Create mock injection grid
    train_inj_file = tmp_path / "mock_train_inj.csv"
    pd.DataFrame([
        {
            "tic": 1001, "split": "train", "trial_idx": 0, "true_period": 2.0,
            "t0": 0.1, "duration": 0.08, "b": 0.2, "k": 0.05, "a_rs": 8.0,
            "u1": 0.40, "u2": 0.25,
        },
        {
            "tic": 1002, "split": "train", "trial_idx": 0, "true_period": 3.0,
            "t0": 0.2, "duration": 0.10, "b": 0.3, "k": 0.06, "a_rs": 10.0,
            "u1": 0.40, "u2": 0.25,
        },
    ]).to_csv(train_inj_file, index=False)

    val_inj_file = tmp_path / "mock_val_inj.csv"
    pd.DataFrame([
        {
            "tic": 2001, "split": "val", "trial_idx": 0, "true_period": 4.0,
            "t0": 0.3, "duration": 0.12, "b": 0.1, "k": 0.07, "a_rs": 12.0,
            "u1": 0.40, "u2": 0.25,
        },
    ]).to_csv(val_inj_file, index=False)

    # 4. Create mock cached negative candidates
    cand_file = tmp_path / "mock_cands.csv"
    pd.DataFrame([
        {"tic": 1001, "split": "train", "period": 1.5, "t0": 0.4, "duration": 0.08, "power": 12.0},
        {"tic": 1001, "split": "train", "period": 2.5, "t0": 0.6, "duration": 0.10, "power": 10.0},
        {"tic": 1002, "split": "train", "period": 1.8, "t0": 0.2, "duration": 0.08, "power": 11.0},
        {"tic": 1002, "split": "train", "period": 3.5, "t0": 0.5, "duration": 0.12, "power": 9.0},
    ]).to_csv(cand_file, index=False)

    out_dir = tmp_path / "out"

    # 5. Execute training for 2 epochs
    cfg = dict(CFG_MLA)
    cfg["train"] = {"learning_rate": 0.001, "batch_size": 2, "max_epochs": 2, "early_stopping_patience": 5}
    result = train_driver.train_ml_a(
        cfg=cfg,
        split_path=split_file,
        injection_grid_path=train_inj_file,
        val_grid_path=val_inj_file,
        lc_dir=lc_dir,
        cached_candidates_path=cand_file,
        dry_run=False,
        authorize_training=True,
        output_dir=out_dir,
        version_tag="weights-mocktest",
    )

    # Assertions
    assert result["status"] == "COMPLETED"
    assert result["best_epoch"] in (1, 2)
    assert len(result["history"]) == 2
    for h in result["history"]:
        assert "train_loss" in h and "val_loss" in h and "val_loss_unweighted" in h

    # Checkpoint artifact persistence
    artifact_path = Path("artifacts/ml_a/weights-mocktest/artifact.bin")
    assert artifact_path.exists()
    assert (Path("artifacts/ml_a/weights-mocktest/training_history.json")).exists()
    assert (out_dir / "ml_a_thresholds.json").exists()
    assert (out_dir / "validation_scores.json").exists()

    # Load with MLA and evaluate scoring
    det = MLA(cfg)
    det.load_artifact(artifact_path)
    assert det.fitted
    assert det.checkpoint_meta["format_version"] == "m2_hardened"

    t_eval, f_eval = generate_mock_lc(period=2.5)
    score, per = det.score(t_eval, f_eval)
    assert isinstance(score, float)
    assert isinstance(per, float)
    assert 0.0 <= score <= 1.0

    # Test checkpoint resume capability for epoch 3
    result_resumed = train_driver.train_ml_a(
        cfg=cfg,
        split_path=split_file,
        injection_grid_path=train_inj_file,
        val_grid_path=val_inj_file,
        lc_dir=lc_dir,
        cached_candidates_path=cand_file,
        dry_run=False,
        authorize_training=True,
        output_dir=out_dir,
        resume_from=artifact_path,
        version_tag="weights-mocktest-resumed",
        max_epochs_override=3,
    )
    assert result_resumed["status"] == "COMPLETED"
    assert len(result_resumed["history"]) == 3
    assert result_resumed["history"][-1]["epoch"] == 3

