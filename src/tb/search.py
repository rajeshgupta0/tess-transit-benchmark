import numpy as np, time as _t

def bin_lc(time, flux, minutes):
    if not minutes: return time, flux
    w = minutes / 1440.0
    idx = np.floor((time - time.min()) / w).astype(int)
    cnt = np.bincount(idx); ok = cnt > 0
    tb = np.bincount(idx, weights=time)[ok] / cnt[ok]; fb = np.bincount(idx, weights=flux)[ok] / cnt[ok]
    return tb, fb

def run_bls(time, flux, cfg):
    from astropy.timeseries import BoxLeastSquares               # lazy import
    s = cfg["search"]; durs = np.array(s["bls_durations_d"])
    bls = BoxLeastSquares(time, flux)
    periods = bls.autoperiod(durs, minimum_period=s["period_min_d"], maximum_period=s["period_max_d"], frequency_factor=1.0)
    t0 = _t.time(); r = bls.power(periods, durs, objective="snr")
    p = np.asarray(r.power); sde = float((p.max() - p.mean()) / p.std()); i = int(np.argmax(p))
    return dict(score=sde, period=float(r.period[i]), duration=float(r.duration[i]), n_periods=len(periods), runtime_s=_t.time() - t0)

def run_tls(time, flux, cfg, stellar=None):
    from transitleastsquares import transitleastsquares          # lazy import
    s = cfg["search"]; t0 = _t.time()
    r = transitleastsquares(time, flux).power(period_min=s["period_min_d"], period_max=s["period_max_d"],
                                              use_threads=s["tls_threads"], show_progress_bar=False)
    return dict(score=float(r.SDE), period=float(r.period), duration=float(r.duration), n_periods=len(r.periods), runtime_s=_t.time() - t0)
