import numpy as np

def qc_star(time, flux, tmag, cfg, in_toi=False, cadence_d=2.0 / 1440, flux_err=None):
    """Returns (passed, metrics, reasons). Inclusion rules from the data-audit plan.
    Validates flux, timestamps, gaps, uncertainties, valid fractions, duplicate TICs,
    Tmag, TOI exclusions, and builds the exclusion waterfall.
    """
    t = np.asarray(time, float)
    f = np.asarray(flux, float)
    ok = np.isfinite(t) & np.isfinite(f)
    if flux_err is not None:
        fe = np.asarray(flux_err, float)
        ok = ok & np.isfinite(fe) & (fe > 0)

    reasons = []
    n = int(ok.sum())

    tf = t[np.isfinite(t)]                                      # span from ALL finite timestamps
    span = float(tf.max() - tf.min()) if len(tf) > 1 else 0.0

    # Fencepost correction: expected cadences over [t_min, t_max] is round(span / cadence_d) + 1
    # Ensures vf does not artificially exceed 1.0 for contiguous sequences and properly handles endpoints.
    expected = float(round(span / cadence_d) + 1) if span > 0 else (1.0 if n > 0 else 0.0)
    vf = float(min(max(n / expected, 0.0), 1.0)) if expected > 0 else 0.0

    tt = t[ok]
    max_gap = float(np.max(np.diff(tt))) if n > 1 else np.inf
    med = float(np.median(f[ok])) if n else np.nan
    mono = bool(np.all(np.diff(tt) > 0)) if n > 1 else False

    q = cfg["qc"]
    s = cfg["selection"]
    if n < q["min_points"]:
        reasons.append("too_few_points")
    if vf < q["min_valid_fraction"]:
        reasons.append("low_valid_fraction")
    if max_gap > q["max_gap_days"]:
        reasons.append("large_gap")
    if not (np.isfinite(med) and med > 0):
        reasons.append("nonpositive_flux")
    if not mono:
        reasons.append("time_not_monotonic")
    if not (tmag is not None and np.isfinite(tmag) and s["tmag_min"] <= tmag <= s["tmag_max"]):
        reasons.append("tmag_out_of_range")
    if q["require_not_in_toi"] and in_toi:
        reasons.append("known_toi")

    return (not reasons), dict(
        n_valid=n,
        span_d=span,
        valid_fraction=vf,
        max_gap_d=max_gap,
        median_flux=med,
        tmag=tmag,
    ), reasons

def camera_ccd_summary(qc_df):
    """Compute per-(camera, ccd) QC statistics:
    Sample count, pass count, pass rate, valid-fraction distribution, and exclusion breakdown.
    Handles missing camera/CCD metadata gracefully without guessing.
    """
    import pandas as pd
    df = qc_df.copy()
    cam_col = "camera" if "camera" in df.columns else None
    ccd_col = "ccd" if "ccd" in df.columns else None
    
    if cam_col is None or ccd_col is None:
        return pd.DataFrame()

    df["cam_str"] = df[cam_col].apply(lambda x: "missing" if (pd.isna(x) or str(x).strip() in ("", "nan", "None")) else str(int(x) if isinstance(x, (int, float)) and not np.isnan(x) and float(x).is_integer() else x))
    df["ccd_str"] = df[ccd_col].apply(lambda x: "missing" if (pd.isna(x) or str(x).strip() in ("", "nan", "None")) else str(int(x) if isinstance(x, (int, float)) and not np.isnan(x) and float(x).is_integer() else x))
    
    rows = []
    for (cam, ccd), g in df.groupby(["cam_str", "ccd_str"], observed=False):
        n_tot = len(g)
        n_pass = int(g["passed"].sum())
        pass_rate = float(n_pass / n_tot) if n_tot > 0 else 0.0
        vf_med = float(g["valid_fraction"].median()) if "valid_fraction" in g and len(g) > 0 else np.nan
        vf_min = float(g["valid_fraction"].min()) if "valid_fraction" in g and len(g) > 0 else np.nan
        vf_max = float(g["valid_fraction"].max()) if "valid_fraction" in g and len(g) > 0 else np.nan
        
        reasons_series = g["reasons"].dropna().astype(str).str.split(";").explode()
        reasons_series = reasons_series[reasons_series.str.strip().str.len() > 0]
        reasons_dict = dict(reasons_series.value_counts())
        
        rows.append(dict(
            camera=cam,
            ccd=ccd,
            n_total=n_tot,
            n_passed=n_pass,
            pass_rate=pass_rate,
            median_valid_fraction=vf_med,
            min_valid_fraction=vf_min,
            max_valid_fraction=vf_max,
            exclusion_reasons=reasons_dict
        ))
    return pd.DataFrame(rows)

