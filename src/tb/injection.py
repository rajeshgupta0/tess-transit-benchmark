"""SYNTHETIC transit injection into REAL light curves (batman). Always labelled synthetic in outputs."""
import numpy as np
from .rednoise import depth_for_s_r

G = 6.674e-11; RSUN = 6.957e8; MSUN = 1.989e30

def stellar_density_solar(radius_rsun, logg):
    """rho/rho_sun from TIC radius and logg; falls back to 1.0."""
    try:
        if not (np.isfinite(radius_rsun) and np.isfinite(logg) and radius_rsun > 0): return 1.0
        g = 10 ** logg / 100.0                                  # m/s^2
        m = g * (radius_rsun * RSUN) ** 2 / G / MSUN
        return float(m / radius_rsun ** 3)
    except Exception:
        return 1.0

def a_over_rs(period_d, rho_solar):
    rho = rho_solar * 1410.0                                    # kg/m^3
    return float((G * rho * (period_d * 86400) ** 2 / (3 * np.pi)) ** (1 / 3))

def t14_days(period_d, a_rs, k, b):
    arg = np.sqrt(max((1 + k) ** 2 - b ** 2, 0.0)) / np.sqrt(a_rs ** 2 - b ** 2)
    return float(period_d / np.pi * np.arcsin(min(arg, 1.0)))

def draw_params(rng, noise, time, cfg, stellar):
    """noise = dict(sigma_w, sigma_r, cadence_d). Returns params dict or None if unphysical."""
    c = cfg["injection"]
    lo, hi = np.log(c["period_range_d"][0]), np.log(c["period_range_d"][1])
    P = float(np.exp(rng.uniform(lo, hi)))
    snr = float(np.exp(rng.uniform(np.log(c["snr_range"][0]), np.log(c["snr_range"][1]))))
    b = float(rng.uniform(0, c["impact_max"]))
    rho = stellar_density_solar(stellar.get("radius"), stellar.get("logg"))
    a = a_over_rs(P, rho)
    span = float(time.max() - time.min())
    t0 = float(time.min() + rng.uniform(0, P))
    n_tr = max(int(np.floor(span / P)), 1)
    k = 0.05
    for _ in range(5):                                          # iterate: duration depends on k, depth on duration
        dur = t14_days(P, a, k, b)
        n_in = max(dur / noise["cadence_d"], 1.0)
        depth = depth_for_s_r(snr, n_in, n_tr, noise["sigma_w"], noise["sigma_r"])
        k = float(np.sqrt(depth))
    if not np.isfinite(k) or k > c["max_k"] or k <= 0 or a <= 1 + k:
        return None
    return dict(P=P, t0=t0, b=b, k=k, a_rs=a, dur=t14_days(P, a, k, b), target_s_r=snr, target_depth=depth,
                n_transits=n_tr, n_in=n_in, rho_solar=rho)

def transit_model(time, p, limb_dark):
    import batman                                               # lazy import
    pm = batman.TransitParams()
    pm.t0, pm.per, pm.rp, pm.a = p["t0"], p["P"], p["k"], p["a_rs"]
    pm.inc = float(np.degrees(np.arccos(p["b"] / p["a_rs"]))); pm.ecc, pm.w = 0.0, 90.0
    pm.u, pm.limb_dark = list(limb_dark), "quadratic"
    return batman.TransitModel(pm, time, supersample_factor=3, exp_time=120 / 86400).light_curve(pm)

def inject(time, flux, p, limb_dark):
    m = transit_model(time, p, limb_dark)
    return flux * m, m

def verify_depth(model, target_depth, tol):
    """Gate: model's maximum depth vs requested depth (limb darkening makes the centre deeper)."""
    d = float(1 - model.min())
    return abs(d / target_depth - 1) <= tol, d
