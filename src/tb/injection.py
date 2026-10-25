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

def limb_dark_intensity_factor(b, limb_dark):
    """Quadratic limb-darkening intensity factor I(mu)/I_mean at impact parameter b."""
    u1, u2 = float(limb_dark[0]), float(limb_dark[1])
    mu = float(np.sqrt(max(1.0 - b ** 2, 0.0)))
    i_mu = 1.0 - u1 * (1.0 - mu) - u2 * ((1.0 - mu) ** 2)
    i_mean = 1.0 - u1 / 3.0 - u2 / 6.0
    return float(max(i_mu / i_mean, 1e-4)) if i_mean > 0 else 1.0

def k_from_depth(target_depth, b, limb_dark, a_rs=None):
    """Convert requested central transit depth to radius ratio k = Rp/R* under quadratic limb darkening."""
    c = limb_dark_intensity_factor(b, limb_dark)
    k0 = float(np.sqrt(max(target_depth / c, 0.0)))
    if a_rs is None or a_rs <= 1.0 or k0 <= 0.0:
        return k0
    # 1-step numerical refinement using BATMAN at mid-transit
    try:
        import batman
        pm = batman.TransitParams()
        pm.t0, pm.per, pm.rp, pm.a = 0.0, 3.0, k0, float(a_rs)
        pm.inc = float(np.degrees(np.arccos(min(b / a_rs, 1.0))))
        pm.ecc, pm.w = 0.0, 90.0
        pm.u, pm.limb_dark = list(limb_dark), "quadratic"
        t0_arr = np.array([0.0])
        m0 = batman.TransitModel(pm, t0_arr).light_curve(pm)[0]
        d0 = float(1.0 - m0)
        if d0 > 0:
            return float(k0 * np.sqrt(target_depth / d0))
    except Exception:
        pass
    return k0

def draw_params(rng, noise, time, cfg, stellar):
    """noise = dict(sigma_w, sigma_r, cadence_d). Returns params dict or None if unphysical."""
    c = cfg["injection"]
    ld = c.get("limb_dark", [0.4, 0.25])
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
        k = k_from_depth(depth, b, ld, a)
    if not np.isfinite(k) or k > c["max_k"] or k <= 0 or a <= 1 + k:
        return None
    return dict(P=P, t0=t0, b=b, k=k, a_rs=a, dur=t14_days(P, a, k, b), target_s_r=snr, target_depth=depth,
                n_transits=n_tr, n_in=n_in, rho_solar=rho, u1=float(ld[0]), u2=float(ld[1]),
                ld_factor=limb_dark_intensity_factor(b, ld))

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
    """Gate: model's maximum depth vs requested depth (accounting for limb darkening)."""
    d = float(1.0 - np.min(model))
    ratio = float(d / target_depth) if target_depth > 0 else 0.0
    return abs(ratio - 1.0) <= tol, d

