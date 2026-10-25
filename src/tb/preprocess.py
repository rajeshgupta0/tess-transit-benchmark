import numpy as np

def clean(time, flux, upper_clip_sigma=5.0):
    """Drop non-finite points, normalize by median, clip UPPER outliers only (keeps transit dips)."""
    t = np.asarray(time, float); f = np.asarray(flux, float)
    ok = np.isfinite(t) & np.isfinite(f); t, f = t[ok], f[ok]
    f = f / np.median(f)
    s = 1.4826 * np.median(np.abs(f - np.median(f)))
    keep = f < 1 + upper_clip_sigma * s
    return t[keep], f[keep]

def detrend(time, flux, cfg, transit_mask=None, duration_days=None):
    """Wotan detrending supporting protocol methods: biweight, median, savgol, spline, gp, none.
    transit_mask (bool, True in transit) is the ORACLE option: the trend is fit
    without those points and interpolated across them. Nulls are always detrended with transit_mask=None."""
    d = cfg.get("detrend", {})
    method = d.get("method", "biweight")

    if method == "none":
        t = np.asarray(time, float)
        f = np.asarray(flux, float)
        med = float(np.median(f)) if len(f) > 0 else 1.0
        trend = np.full_like(f, med)
        flat = f / trend
        good = np.isfinite(flat)
        return t[good], flat[good], trend[good]

    window_len = d.get("window_days")
    if window_len is None and "window_in_durations" in d and duration_days:
        window_len = float(d["window_in_durations"] * duration_days)
    if window_len is None:
        window_len = 1.0

    break_tol = d.get("break_tolerance_days", 0.5)
    edge_cutoff = d.get("edge_cutoff_days", 0.0)

    from wotan import flatten                                  # lazy import
    kw = dict(method=method, break_tolerance=break_tol,
              edge_cutoff=edge_cutoff, return_trend=True)

    # Handle method-specific Wotan parameter conventions
    if method == "savgol":
        # savgol expects window_length in integer cadences (odd number)
        dt = float(np.median(np.diff(time))) if len(time) > 1 else (2.0 / 1440.0)
        cads = int(round(window_len / dt))
        if cads % 2 == 0: cads += 1
        kw["window_length"] = max(cads, 5)
    elif method == "gp":
        kw["kernel_size"] = d.get("kernel_size", window_len)
    elif method == "spline":
        kw["method"] = d.get("spline_method", "hspline")
        kw["window_length"] = window_len
    else:
        kw["window_length"] = window_len

    if transit_mask is None:
        flat, trend = flatten(time, flux, **kw)
    else:
        m = ~np.asarray(transit_mask, bool)
        _, tr = flatten(time[m], flux[m], **kw)
        ok = np.isfinite(tr)
        trend = np.interp(time, time[m][ok], tr[ok]); flat = flux / trend
    good = np.isfinite(flat)
    return time[good], flat[good], trend[good]

