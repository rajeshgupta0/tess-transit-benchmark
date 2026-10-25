import numpy as np

def clean(time, flux, upper_clip_sigma=5.0):
    """Drop non-finite points, normalize by median, clip UPPER outliers only (keeps transit dips)."""
    t = np.asarray(time, float); f = np.asarray(flux, float)
    ok = np.isfinite(t) & np.isfinite(f); t, f = t[ok], f[ok]
    f = f / np.median(f)
    s = 1.4826 * np.median(np.abs(f - np.median(f)))
    keep = f < 1 + upper_clip_sigma * s
    return t[keep], f[keep]

def detrend(time, flux, cfg, transit_mask=None):
    """Wotan detrending. transit_mask (bool, True in transit) is the ORACLE option: the trend is fit
    without those points and interpolated across them. Nulls are always detrended with transit_mask=None."""
    from wotan import flatten                                  # lazy import
    d = cfg["detrend"]
    kw = dict(method=d["method"], window_length=d["window_days"], break_tolerance=d["break_tolerance_days"],
              edge_cutoff=d["edge_cutoff_days"], return_trend=True)
    if transit_mask is None:
        flat, trend = flatten(time, flux, **kw)
    else:
        m = ~np.asarray(transit_mask, bool)
        _, tr = flatten(time[m], flux[m], **kw)
        ok = np.isfinite(tr)
        trend = np.interp(time, time[m][ok], tr[ok]); flat = flux / trend
    good = np.isfinite(flat)
    return time[good], flat[good], trend[good]
