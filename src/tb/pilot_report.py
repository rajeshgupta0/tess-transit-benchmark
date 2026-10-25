"""Pilot analysis from the two result tables. Real-null tables and synthetic-injection tables stay separate."""
import numpy as np, pandas as pd
from .evaluation import clopper_pearson, threshold_at_far, period_match
from .splits import make_split

def split_stars(tics, seed, frac=(0.6, 0.2, 0.2)):
    n = len(tics); a, b = int(frac[0] * n), int(frac[1] * n)
    return make_split(tics, {"train": a, "val": b, "test": n - a - b}, seed)

def detector_tables(null_df, inj_df, split_df, det, cfg):
    sp = dict(zip(split_df.tic_id, split_df.split)); out = {"far": [], "recall": [], "snr_bins": []}
    nul = null_df.assign(split=null_df.tic.map(sp)); inj = inj_df.assign(split=inj_df.tic.map(sp))
    sc, pc = f"{det}_score", f"{det}_period"
    val_null = nul[nul.split == "val"][sc].dropna()
    rc = cfg["recovery"]; strict = (1.0,); lenient = tuple([1.0] + list(rc["aliases"]))
    for far in cfg["far_targets"]:
        if len(val_null) < 10:
            continue
        thr = threshold_at_far(val_null, far)
        tn = nul[nul.split == "test"][sc].dropna(); k = int((tn > thr).sum())
        out["far"].append(dict(detector=det, target_far=far, threshold=thr, obs_k=k, n=len(tn), obs_far=k / max(len(tn), 1),
                               ci=clopper_pearson(k, len(tn)) if len(tn) else (np.nan, np.nan)))
        ti = inj[inj.split == "test"].dropna(subset=[sc, pc])
        for name, al in (("strict", strict), ("lenient", lenient)):
            hit = [(s > thr) and period_match(p, pt, rc["strict_tol"], al) for s, p, pt in zip(ti[sc], ti[pc], ti.true_period)]
            k2 = int(sum(hit)); out["recall"].append(dict(detector=det, target_far=far, mode=name, k=k2, n=len(ti),
                                                          recall=k2 / max(len(ti), 1), ci=clopper_pearson(k2, len(ti)) if len(ti) else (np.nan, np.nan)))
            if name == "strict":
                for lo, hi in ((3, 6), (6, 10), (10, 20.01)):
                    m = (ti.target_s_r >= lo) & (ti.target_s_r < hi); h = np.array(hit)[m.values]
                    out["snr_bins"].append(dict(detector=det, target_far=far, s_r_bin=f"{lo}-{hi}", k=int(h.sum()), n=int(m.sum())))
    return out

def far_by_sigma_r(null_df, det, nominal):
    d = null_df.dropna(subset=["sigma_r", f"{det}_score"]).copy()
    if len(d) < 6: return []
    d["tert"] = pd.qcut(d.sigma_r, 3, labels=["low", "mid", "high"]); rows = []
    for thr in nominal:
        for tname, g in [("all", d)] + [(t, x) for t, x in d.groupby("tert", observed=True)]:
            k = int((g[f"{det}_score"] > thr).sum()); n = len(g)
            rows.append(dict(detector=det, nominal_sde=thr, sigma_r_tertile=tname, k=k, n=n, far=k / n, ci=clopper_pearson(k, n)))
    return rows
