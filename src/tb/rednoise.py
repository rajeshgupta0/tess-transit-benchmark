"""Red-noise metrics after Pont, Zucker & Queloz (2006): V(n) = sigma_w^2 / n + sigma_r^2.
sigma_r is the red-noise amplitude (not 'beta'). S_r below is MY reading of the Pont et al.
signal-to-red-noise statistic; check it against the paper's equations before citing it."""
import numpy as np

def white_sigma(flux):
    """Robust point-to-point white-noise sigma (MAD of first differences / sqrt 2)."""
    f = np.asarray(flux, float); f = f[np.isfinite(f)]
    d = np.diff(f)
    return float(1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2))

def binned_sigma(flux, n):
    """Std of means over non-overlapping bins of n consecutive points."""
    f = np.asarray(flux, float); f = f[np.isfinite(f)]
    m = len(f) // n
    if m < 10:
        return np.nan
    return float(np.std(f[: m * n].reshape(m, n).mean(axis=1), ddof=1))

def estimate_sigma_r(flux, cadence_min, timescales_hours=(0.5, 1.0, 2.0)):
    """Return dict(sigma_w, sigma_r, v_n) from V(n) = sigma_w^2/n + sigma_r^2.
    sigma_r^2 is the median over timescales of (sigma_n^2 - sigma_w^2/n), floored at 0."""
    sw = white_sigma(flux)
    est, vn = [], {}
    for h in timescales_hours:
        n = max(int(round(h * 60.0 / cadence_min)), 2)
        sn = binned_sigma(flux, n)
        if np.isfinite(sn):
            vn[n] = sn ** 2
            est.append(sn ** 2 - sw ** 2 / n)
    if not est:
        return dict(sigma_w=sw, sigma_r=np.nan, v_n=vn)
    return dict(sigma_w=sw, sigma_r=float(np.sqrt(max(np.median(est), 0.0))), v_n=vn)

def s_r(depth, n_in, n_transits, sigma_w, sigma_r):
    """Signal to red noise: depth / sqrt((sigma_w^2/n_in + sigma_r^2) / n_transits)."""
    return float(depth * np.sqrt(n_transits) / np.sqrt(sigma_w ** 2 / n_in + sigma_r ** 2))

def depth_for_s_r(target, n_in, n_transits, sigma_w, sigma_r):
    return float(target * np.sqrt((sigma_w ** 2 / n_in + sigma_r ** 2) / n_transits))
