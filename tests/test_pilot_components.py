import numpy as np, pandas as pd
from tb import rednoise, qc, preprocess, injection, pilot_report

CFG = {"qc": {"min_valid_fraction": .8, "max_gap_days": 6, "min_points": 10000, "require_not_in_toi": True},
       "selection": {"tmag_min": 8, "tmag_max": 13},
       "injection": {"period_range_d": [0.5, 13], "snr_range": [3, 20], "impact_max": .8, "max_k": .3},
       "recovery": {"strict_tol": .01, "aliases": [.5, 2, 1/3, 3, 1.5, 2/3]}, "far_targets": [.05, .1], "nominal_sde": [7.0]}

def red_plus_white(n, sw, sr, tau_cad, seed):
    rng = np.random.default_rng(seed); phi = np.exp(-1 / tau_cad); r = np.zeros(n); e = rng.normal(size=n)
    for i in range(1, n): r[i] = phi * r[i-1] + np.sqrt(1 - phi**2) * e[i]
    return sw * rng.normal(size=n) + sr * r

def test_sigma_r_near_zero_for_white_noise():
    est = rednoise.estimate_sigma_r(red_plus_white(19000, 1e-3, 0, 10, 0), 2.0)
    assert abs(est["sigma_w"] - 1e-3) < 5e-5 and est["sigma_r"] < 2e-4

def test_sigma_r_recovers_slow_red_noise():
    est = rednoise.estimate_sigma_r(red_plus_white(19000, 1e-3, 5e-4, 720, 1), 2.0)
    assert 0.6 * 5e-4 < est["sigma_r"] < 1.4 * 5e-4

def test_s_r_roundtrip():
    d = rednoise.depth_for_s_r(8.0, 90, 4, 1e-3, 3e-4)
    assert abs(rednoise.s_r(d, 90, 4, 1e-3, 3e-4) - 8.0) < 1e-9

def test_t14_known_case():
    assert abs(injection.t14_days(3.5, 8.8, 0.1, 0.0) - 0.1396) < 5e-4

def test_draw_params_consistent():
    rng = np.random.default_rng(3); t = np.arange(0, 27, 2 / 1440)
    nz = dict(sigma_w=1e-3, sigma_r=3e-4, cadence_d=2 / 1440); got = 0
    for _ in range(50):
        p = injection.draw_params(rng, nz, t, CFG, dict(radius=1.0, logg=4.44))
        if p is None: continue
        got += 1
        assert 0.5 <= p["P"] <= 13 and 3 <= p["target_s_r"] <= 20 and p["k"] <= .3
        assert abs(rednoise.s_r(p["target_depth"], p["n_in"], p["n_transits"], 1e-3, 3e-4) - p["target_s_r"]) < 1e-6
    assert got > 20

def test_qc_rules():
    t = np.arange(0, 27, 2 / 1440); f = np.ones_like(t)
    ok, m, why = qc.qc_star(t, f, 10.0, CFG); assert ok, why
    assert abs(m["valid_fraction"] - 1.0) < 1e-6, f"Expected 1.0, got {m['valid_fraction']}"
    ok, _, why = qc.qc_star(t, f, 10.0, CFG, in_toi=True); assert not ok and "known_toi" in why
    ok, _, why = qc.qc_star(t, f, 15.0, CFG); assert "tmag_out_of_range" in why
    g = f.copy(); g[: len(g) // 2] = np.nan; ok, _, why = qc.qc_star(t, g, 10.0, CFG); assert "low_valid_fraction" in why

def test_valid_fraction_regression():
    # Regression: ensure valid_fraction cannot exceed 1.0 and fencepost is exact
    t = np.array([0.0, 2.0 / 1440, 4.0 / 1440])
    f = np.array([1.0, 1.0, 1.0])
    _, m, _ = qc.qc_star(t, f, 10.0, CFG, cadence_d=2.0 / 1440)
    assert m["valid_fraction"] == 1.0

def test_qc_flux_err_validation():
    t = np.arange(0, 27, 2 / 1440); f = np.ones_like(t)
    err = np.ones_like(t) * 1e-3
    err[10:20] = np.nan
    err[25] = -0.5
    ok, m, why = qc.qc_star(t, f, 10.0, CFG, flux_err=err)
    assert m["n_valid"] == len(t) - 11

def test_clean_keeps_dips_and_clips_spikes():
    t = np.arange(1000.0); f = 1 + 1e-3 * np.random.default_rng(0).normal(size=1000)
    f[100] = 0.9; f[200] = 1.5
    tc, fc = preprocess.clean(t, f, 5.0)
    assert 100 in tc and 200 not in tc

def test_report_tables_run_on_fake_frames():          # tests the code path only; numbers are meaningless
    rng = np.random.default_rng(0); tics = list(range(1, 61))
    nul = pd.DataFrame(dict(tic=tics, sigma_r=rng.uniform(1e-4, 8e-4, 60), bls_score=rng.normal(5, 1, 60), bls_runtime=1.0))
    inj = pd.DataFrame(dict(tic=tics, true_period=rng.uniform(1, 10, 60), target_s_r=rng.uniform(3, 20, 60), bls_runtime=1.0))
    inj["bls_score"] = rng.normal(9, 2, 60); inj["bls_period"] = inj.true_period
    sp = pilot_report.split_stars(tics, 1); t = pilot_report.detector_tables(nul, inj, sp, "bls", CFG)
    assert len(t["far"]) == 2 and all(r["n"] > 0 for r in t["far"]); assert t["recall"][0]["recall"] > 0.5
    rows = pilot_report.far_by_sigma_r(nul, "bls", [7.0]); assert {r["sigma_r_tertile"] for r in rows} == {"all", "low", "mid", "high"}
