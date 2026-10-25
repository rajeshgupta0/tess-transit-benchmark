import numpy as np
from scipy.stats import beta

def clopper_pearson(k, n, alpha=0.05):
    lo = 0.0 if k == 0 else beta.ppf(alpha / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(1 - alpha / 2, k + 1, n - k)
    return float(lo), float(hi)

def period_match(p_det, p_true, tol=0.01, aliases=(1.0,)):
    return any(abs(p_det - p_true * a) / (p_true * a) < tol for a in aliases)

def threshold_at_far(null_scores, far):
    """Threshold from VALIDATION nulls only; a score > threshold is a detection."""
    return float(np.quantile(np.asarray(null_scores), 1 - far))

def far(null_scores, thr):
    s = np.asarray(null_scores); k = int((s > thr).sum()); n = len(s)
    return k, n, clopper_pearson(k, n)

def recall(scores, p_det, p_true, thr, tol=0.01, aliases=(1.0,)):
    k = sum(s > thr and period_match(pd_, pt, tol, aliases) for s, pd_, pt in zip(scores, p_det, p_true))
    n = len(scores)
    return k, n, clopper_pearson(k, n)

def star_bootstrap_recall(star_ids, hits, n_boot=2000, seed=0):
    """Bootstrap over stars (a star's injections are one unit)."""
    rng = np.random.default_rng(seed)
    star_ids = np.asarray(star_ids); hits = np.asarray(hits, float)
    uniq = np.unique(star_ids)
    per = {s: hits[star_ids == s] for s in uniq}
    vals = []
    for _ in range(n_boot):
        pick = rng.choice(uniq, len(uniq), replace=True)
        h = np.concatenate([per[s] for s in pick])
        vals.append(h.mean())
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))
