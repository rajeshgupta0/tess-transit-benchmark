import numpy as np

def qc_star(time, flux, tmag, cfg, in_toi=False, cadence_d=2.0 / 1440):
    """Returns (passed, metrics, reasons). Inclusion rules from the data-audit plan."""
    t = np.asarray(time, float); f = np.asarray(flux, float)
    ok = np.isfinite(t) & np.isfinite(f)
    reasons = []
    n = int(ok.sum())
    tf = t[np.isfinite(t)]                                      # span from ALL finite timestamps, so NaN flux counts as missing
    span = float(tf.max() - tf.min()) if len(tf) > 1 else 0.0
    expected = span / cadence_d if span > 0 else 0.0
    vf = n / expected if expected > 0 else 0.0
    tt = t[ok]
    max_gap = float(np.max(np.diff(tt))) if n > 1 else np.inf
    med = float(np.median(f[ok])) if n else np.nan
    mono = bool(np.all(np.diff(tt) > 0)) if n > 1 else False
    q = cfg["qc"]; s = cfg["selection"]
    if n < q["min_points"]: reasons.append("too_few_points")
    if vf < q["min_valid_fraction"]: reasons.append("low_valid_fraction")
    if max_gap > q["max_gap_days"]: reasons.append("large_gap")
    if not (np.isfinite(med) and med > 0): reasons.append("nonpositive_flux")
    if not mono: reasons.append("time_not_monotonic")
    if not (tmag is not None and np.isfinite(tmag) and s["tmag_min"] <= tmag <= s["tmag_max"]): reasons.append("tmag_out_of_range")
    if q["require_not_in_toi"] and in_toi: reasons.append("known_toi")
    return (not reasons), dict(n_valid=n, span_d=span, valid_fraction=vf, max_gap_d=max_gap, median_flux=med, tmag=tmag), reasons
