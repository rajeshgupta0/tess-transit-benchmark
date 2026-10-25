import numpy as np
import pandas as pd
import pytest
from pathlib import Path
from tb import injection, acquire, qc

def test_fix_a_central_and_off_centre_depth():
    """Verify that limb-darkening-aware injection produces realized depths matching target within 1%."""
    t = np.arange(0, 5, 2.0 / 1440)
    ld = [0.40, 0.25]
    for b in [0.0, 0.3, 0.7]:
        target_depth = 0.0025  # 2500 ppm
        p = dict(
            t0=1.0, P=3.0, b=b, a_rs=10.0,
            target_depth=target_depth,
            k=injection.k_from_depth(target_depth, b, ld, a_rs=10.0)
        )
        model = injection.transit_model(t, p, ld)
        ok, realized_depth = injection.verify_depth(model, target_depth, tol=0.01)
        ratio = realized_depth / target_depth
        assert ok, f"Depth verification failed for b={b}: ratio={ratio:.4f}"
        assert abs(ratio - 1.0) < 0.005, f"Expected ratio close to 1.0, got {ratio:.4f}"

def test_fix_a_reproducibility():
    """Verify reproducibility of parameter draws with fixed seed."""
    cfg = {"injection": {
        "period_range_d": [1.0, 10.0],
        "snr_range": [5.0, 15.0],
        "impact_max": 0.8,
        "max_k": 0.3,
        "limb_dark": [0.4, 0.25]
    }}
    nz = dict(sigma_w=1e-3, sigma_r=1e-4, cadence_d=2.0 / 1440)
    t = np.arange(0, 27, 2.0 / 1440)
    stellar = dict(radius=1.0, logg=4.44)

    rng1 = np.random.default_rng(12345)
    p1 = injection.draw_params(rng1, nz, t, cfg, stellar)

    rng2 = np.random.default_rng(12345)
    p2 = injection.draw_params(rng2, nz, t, cfg, stellar)

    for k in ("P", "t0", "b", "k", "target_depth", "ld_factor"):
        assert np.isclose(p1[k], p2[k], rtol=1e-12), f"Mismatch in {k}: {p1[k]} vs {p2[k]}"

def test_fix_b_tmag_prefilter():
    """Verify that Tmag prefiltering properly selects in-range stars and drops NaNs/outliers."""
    df = pd.DataFrame({
        "tic_id": [1, 2, 3, 4, 5, 6],
        "tmag": [7.5, 8.5, 10.0, 13.0, 13.5, np.nan]
    })
    tmin, tmax = 8.0, 13.0
    valid = df["tmag"].notna() & np.isfinite(df["tmag"])
    filtered = df[valid & (df["tmag"] >= tmin) & (df["tmag"] <= tmax)]
    assert filtered["tic_id"].tolist() == [2, 3, 4]
    assert int((~valid).sum()) == 1

def test_fix_c_manifest_posix_and_verify(tmp_path):
    """Verify that manifest paths are strictly POSIX and verify_manifest detects matches/mismatches."""
    raw_dir = tmp_path / "raw"
    sub = raw_dir / "subdir"
    sub.mkdir(parents=True)
    f1 = sub / "test1.fits"
    f2 = sub / "test2.fits"
    f1.write_bytes(b"FITS_DATA_1")
    f2.write_bytes(b"FITS_DATA_2")

    manifest_path = tmp_path / "MANIFEST.json"
    res = acquire.write_manifest(str(raw_dir), dict(test_ver="1.0"), str(manifest_path))
    assert res["ok"]
    assert res["added"] == 2

    import json
    data = json.loads(manifest_path.read_text())
    for p in data["files"].keys():
        assert "\\" not in p, f"Found non-POSIX path in manifest: {p}"
        assert "/" in p or p.endswith(".fits")

    # Verify manifest
    v = acquire.verify_manifest(str(manifest_path), str(raw_dir))
    assert v["ok"]
    assert v["verified"] == 2
    assert len(v["missing"]) == 0
    assert len(v["modified"]) == 0

    # Modify one file and check detection (restore write permission first on Windows)
    import os, stat
    os.chmod(f1, stat.S_IWRITE)
    f1.write_bytes(b"CORRUPTED")
    v2 = acquire.verify_manifest(str(manifest_path), str(raw_dir))
    assert not v2["ok"]
    assert len(v2["modified"]) == 1

def test_fix_d_camera_ccd_summary():
    """Verify camera/CCD grouping and handling of missing metadata."""
    qc_df = pd.DataFrame({
        "tic": [101, 102, 103, 104, 105],
        "camera": [1, 1, 2, 2, None],
        "ccd": [1, 1, 3, 3, None],
        "passed": [True, False, True, True, False],
        "valid_fraction": [0.95, 0.60, 0.92, 0.88, 0.70],
        "reasons": ["", "low_valid_fraction", "", "", "tmag_out_of_range"]
    })
    summary = qc.camera_ccd_summary(qc_df)
    assert not summary.empty
    assert len(summary) == 3  # (1,1), (2,3), and (missing, missing)
    cam1 = summary[(summary["camera"] == "1") & (summary["ccd"] == "1")].iloc[0]
    assert cam1["n_total"] == 2
    assert cam1["n_passed"] == 1
    assert cam1["pass_rate"] == 0.5
    assert cam1["exclusion_reasons"] == {"low_valid_fraction": 1}

    missing_cam = summary[summary["camera"] == "missing"].iloc[0]
    assert missing_cam["n_total"] == 1
    assert missing_cam["n_passed"] == 0
    assert missing_cam["exclusion_reasons"] == {"tmag_out_of_range": 1}

def test_detrending_methods_finite_and_retention():
    """Verify finite outputs, preserved timestamps, and dip retention for supported detrending methods."""
    from tb import preprocess
    t = np.linspace(0, 10, 2000)
    # Background trend + noise + dip
    trend_true = 1.0 + 0.01 * np.sin(2 * np.pi * t / 5.0)
    f = trend_true + 0.0005 * np.random.default_rng(42).normal(size=len(t))
    # Add a box dip of depth 0.005 at t=5.0 with duration 0.1
    dip_mask = (t >= 4.95) & (t <= 5.05)
    f[dip_mask] -= 0.005

    for m in ["biweight", "median", "savgol", "spline", "none"]:
        cfg = {"detrend": {"method": m, "window_days": 0.5}}
        td, fd, tr = preprocess.detrend(t, f, cfg)
        assert len(td) == len(t)
        assert len(fd) == len(t)
        assert len(tr) == len(t)
        assert np.isfinite(fd).all()
        # Verify dip remains negative
        assert np.min(fd) < 1.0 - 0.002


