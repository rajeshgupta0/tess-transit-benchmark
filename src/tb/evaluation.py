import numpy as np
from scipy.stats import beta, t as student_t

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


def calibrate_star_thresholds(star_null_scores, far_targets=(0.001, 0.01, 0.05)):
    """Calibrate deterministic operational detection thresholds from validation star null scores.

    The operational score for a target star is S_star = max(candidate_scores_for_that_star).
    Detection is defined by the strict comparator: Score > threshold.

    Parameters
    ----------
    star_null_scores : array-like
        Array of maximum candidate scores for each un-injected validation star (N=80).
        Must be derived exclusively from the validation split. Zero test data permitted.
    far_targets : tuple of float
        Target false alarm rates, e.g. (0.001, 0.01, 0.05).

    Returns
    -------
    dict
        Dictionary mapping string target FAR to a dict with:
        - 'threshold': float, deterministic threshold tau
        - 'obs_k': int, number of scores strictly exceeding tau
        - 'n': int, number of validation null stars
        - 'emp_far': float, observed sample false alarm rate obs_k / n
        - 'ci_95': list of float [lo, hi], Clopper-Pearson 95% confidence interval
        - 'statistically_resolved': bool, False if sample size n is too small to observe >= 1 event at target FAR

    Notes
    -----
    For target FAR alpha, allowable false alarm count is k_max = int(np.floor(n * alpha)).
    Threshold is tau = S_sorted[n - k_max].
    If k_max == 0 (e.g. alpha=0.001 on n=80, where 80 * 0.001 = 0.08 < 1), tau is set to max(S),
    ensuring obs_k = 0 (sample emp_far = 0.0).
    Observing zero false alarms on n=80 stars does NOT statistically establish a true 0.1% population FAR;
    its 95% Clopper-Pearson upper confidence bound is ~3.68%.
    Ties are conservative because any tied score equals tau, so strictly score > tau excludes ties.
    """
    s = np.sort(np.asarray(star_null_scores, dtype=float))
    n = len(s)
    if n == 0:
        raise ValueError("star_null_scores cannot be empty")

    thresholds = {}
    for far_target in far_targets:
        far_val = float(far_target)
        k_max = int(np.floor(n * far_val))
        if k_max == 0:
            thr = float(s[-1])
        else:
            thr = float(s[n - k_max])

        obs_k = int((s > thr).sum())
        emp_far = obs_k / n
        ci_lo, ci_hi = clopper_pearson(obs_k, n)

        thresholds[str(far_target)] = {
            "threshold": thr,
            "obs_k": obs_k,
            "n": n,
            "emp_far": float(emp_far),
            "ci_95": [float(ci_lo), float(ci_hi)],
            "statistically_resolved": bool(k_max > 0),
        }
    return thresholds



def cluster_paired_permutation_test(cluster_ids, hits_a, hits_b, n_perm=10000, seed=20261108):
    """Host-clustered paired permutation / randomization test for detector superiority.

    Tests the one-sided superiority hypothesis:
        H0: Delta <= 0  vs.  H1: Delta > 0
    where Delta = Recall(Detector A) - Recall(Detector B).

    Under the sharp null hypothesis of detector equivalence, the joint outcomes of
    Detector A and Detector B across all injection trials within any host star cluster
    are exchangeable. That is, for cluster i with difference D_i = k_{i,A} - k_{i,B},
    swapping detector labels yields -D_i. Under H0, the sign S_i in {-1, +1} is an
    independent Rademacher random variable with P(S_i = +1) = 0.5.

    Parameters
    ----------
    cluster_ids : array-like of shape (N,)
        Host star identifiers (e.g. TIC IDs) for each injection trial.
    hits_a : array-like of shape (N,)
        Binary indicators (0 or 1) indicating recovery by Detector A.
    hits_b : array-like of shape (N,)
        Binary indicators (0 or 1) indicating recovery by Detector B.
    n_perm : int, default 10000
        Number of Monte Carlo sign-flip permutations.
    seed : int, default 20261108
        Random seed for np.random.default_rng (PCG64).

    Returns
    -------
    dict
        - 'obs_delta': float, observed sample difference in recall (Delta_hat)
        - 'obs_diff_k': int, observed total net recovery difference (sum D_i)
        - 'n_trials': int, total number of injection trials N
        - 'm_clusters': int, number of unique host star clusters M
        - 'p_perm_sup': float, one-sided superiority p-value for H0: Delta <= 0 vs H1: Delta > 0
        - 'p_perm_def': float, one-sided deficit p-value for H0: Delta >= 0 vs H1: Delta < 0
        - 'p_perm_two_sided': float, two-sided p-value min(1.0, 2 * min(p_sup, p_def))
        - 'n_perm': int, number of permutations evaluated
        - 'perm_deltas': np.ndarray, array of permuted differences of length n_perm
    """
    cluster_ids = np.asarray(cluster_ids)
    hits_a = np.asarray(hits_a, dtype=int)
    hits_b = np.asarray(hits_b, dtype=int)

    if len(cluster_ids) != len(hits_a) or len(hits_a) != len(hits_b):
        raise ValueError("Lengths of cluster_ids, hits_a, and hits_b must match.")

    n_trials = len(cluster_ids)
    if n_trials == 0:
        raise ValueError("Input arrays cannot be empty.")

    unique_clusters = np.unique(cluster_ids)
    m_clusters = len(unique_clusters)

    # Compute cluster-level differences D_i = k_{i,A} - k_{i,B}
    d_i = np.empty(m_clusters, dtype=int)
    for idx, c in enumerate(unique_clusters):
        mask = (cluster_ids == c)
        k_ia = int(np.sum(hits_a[mask]))
        k_ib = int(np.sum(hits_b[mask]))
        d_i[idx] = k_ia - k_ib

    obs_diff_k = int(np.sum(d_i))
    obs_delta = float(obs_diff_k / n_trials)

    rng = np.random.default_rng(seed)
    # Signs in {-1, +1}
    signs = rng.choice(np.array([-1, 1], dtype=np.int8), size=(n_perm, m_clusters))
    perm_diff_k = signs @ d_i  # shape (n_perm,)
    perm_deltas = perm_diff_k / n_trials

    # Superiority p-value: proportion of null permutations with perm_delta >= obs_delta
    # with finite-sample continuity correction (Lehmann & Romano / Davison & Hinkley)
    n_ge = int(np.sum(perm_deltas >= obs_delta))
    p_perm_sup = float((n_ge + 1) / (n_perm + 1))

    # Deficit p-value: proportion with perm_delta <= obs_delta
    n_le = int(np.sum(perm_deltas <= obs_delta))
    p_perm_def = float((n_le + 1) / (n_perm + 1))

    p_perm_two_sided = float(min(1.0, 2.0 * min(p_perm_sup, p_perm_def)))

    return {
        "obs_delta": obs_delta,
        "obs_diff_k": obs_diff_k,
        "n_trials": n_trials,
        "m_clusters": m_clusters,
        "p_perm_sup": p_perm_sup,
        "p_perm_def": p_perm_def,
        "p_perm_two_sided": p_perm_two_sided,
        "n_perm": n_perm,
        "perm_deltas": perm_deltas,
    }


def cluster_paired_bootstrap_ci(cluster_ids, hits_a, hits_b, n_boot=2000, seed=20261108, ci_level=0.95):
    """Host-clustered ratio-of-sums paired bootstrap confidence interval for Delta Recall.

    Resamples M host star clusters with replacement, preserving intra-cluster trial structure.
    Computes ratio-of-sums Delta = (sum k_ia / sum n_i) - (sum k_ib / sum n_i) for each replicate.

    Parameters
    ----------
    cluster_ids : array-like of shape (N,)
        Host star identifiers for each injection trial.
    hits_a : array-like of shape (N,)
        Binary indicators indicating recovery by Detector A.
    hits_b : array-like of shape (N,)
        Binary indicators indicating recovery by Detector B.
    n_boot : int, default 2000
        Number of bootstrap replicates.
    seed : int, default 20261108
        Random seed for PRNG.
    ci_level : float, default 0.95
        Nominal confidence level.

    Returns
    -------
    dict
        - 'obs_delta': float, unbootstrapped point difference in recall
        - 'ci_lo': float, lower percentile confidence bound
        - 'ci_hi': float, upper percentile confidence bound
        - 'se_cluster': float, cluster-robust standard error of Delta
        - 'boot_deltas': np.ndarray, array of length n_boot
    """
    cluster_ids = np.asarray(cluster_ids)
    hits_a = np.asarray(hits_a, dtype=int)
    hits_b = np.asarray(hits_b, dtype=int)

    if len(cluster_ids) != len(hits_a) or len(hits_a) != len(hits_b):
        raise ValueError("Lengths of cluster_ids, hits_a, and hits_b must match.")

    unique_clusters = np.unique(cluster_ids)
    m_clusters = len(unique_clusters)

    k_a_list = np.empty(m_clusters, dtype=int)
    k_b_list = np.empty(m_clusters, dtype=int)
    n_list = np.empty(m_clusters, dtype=int)

    for idx, c in enumerate(unique_clusters):
        mask = (cluster_ids == c)
        k_a_list[idx] = int(np.sum(hits_a[mask]))
        k_b_list[idx] = int(np.sum(hits_b[mask]))
        n_list[idx] = int(np.sum(mask))

    total_n = int(np.sum(n_list))
    obs_delta = float((np.sum(k_a_list) - np.sum(k_b_list)) / total_n)

    rng = np.random.default_rng(seed)
    boot_indices = rng.integers(0, m_clusters, size=(n_boot, m_clusters))

    boot_k_a = np.sum(k_a_list[boot_indices], axis=1)
    boot_k_b = np.sum(k_b_list[boot_indices], axis=1)
    boot_n = np.sum(n_list[boot_indices], axis=1)

    boot_deltas = (boot_k_a - boot_k_b) / boot_n

    alpha = 1.0 - ci_level
    ci_lo = float(np.percentile(boot_deltas, 100.0 * (alpha / 2.0)))
    ci_hi = float(np.percentile(boot_deltas, 100.0 * (1.0 - alpha / 2.0)))
    se_cluster = float(np.std(boot_deltas, ddof=1))

    return {
        "obs_delta": obs_delta,
        "ci_lo": ci_lo,
        "ci_hi": ci_hi,
        "se_cluster": se_cluster,
        "boot_deltas": boot_deltas,
    }


def holm_step_down(p_values, alpha=0.05):
    """Holm-Bonferroni step-down multiplicity correction across hypothesis families.

    Parameters
    ----------
    p_values : dict of {str: float} or list of float
        Mapping of hypothesis identifiers to p-values or list of p-values.
    alpha : float, default 0.05
        Family-wise error rate (FWER).

    Returns
    -------
    dict
        Mapping of hypothesis identifiers to dict with:
        - 'p_value': float, raw p-value
        - 'rank': int, 1-based rank in ascending order of p-value
        - 'adjusted_threshold': float, alpha / (m - rank + 1)
        - 'rejected': bool, True if hypothesis is rejected under step-down rule
    """
    if isinstance(p_values, dict):
        keys = list(p_values.keys())
        raw_p = [float(p_values[k]) for k in keys]
    else:
        keys = [f"H_{i+1}" for i in range(len(p_values))]
        raw_p = [float(p) for p in p_values]

    m = len(raw_p)
    order = np.argsort(raw_p)

    results = {}
    stopped = False
    for rank_idx, orig_idx in enumerate(order):
        rank = rank_idx + 1
        p_val = raw_p[orig_idx]
        adj_alpha = alpha / (m - rank + 1)

        if not stopped and p_val <= adj_alpha:
            rejected = True
        else:
            rejected = False
            stopped = True

        results[keys[orig_idx]] = {
            "p_value": p_val,
            "rank": rank,
            "adjusted_threshold": adj_alpha,
            "rejected": rejected,
        }
    return results


def cluster_paired_t_test(cluster_ids, hits_a, hits_b):
    """Host-clustered studentized ratio-of-sums t-test for the scientific weak null.

    Tests the scientific weak-null hypothesis of non-superiority:
        H0_weak: Delta <= 0  vs.  H1_weak: Delta > 0
    where Delta = R_A - R_B is the pooled population injection-level difference in recovery rate:
        Delta = E[sum k_iA] / E[sum n_i] - E[sum k_iB] / E[sum n_i].

    Sample Estimator:
        Delta_hat = (sum_{i=1}^M D_i) / (sum_{i=1}^M n_i) = (sum D_i) / N
    where D_i = k_iA - k_iB is the cluster-level difference in recoveries for host star i,
    n_i is the number of injection trials on host star i, and N = sum n_i.

    Cluster-Robust Variance (Delta method for ratio estimator with small-sample M/(M-1) correction):
        u_i = D_i - Delta_hat * n_i
        Var_hat(Delta_hat) = [M / (M - 1)] * sum_{i=1}^M (u_i)^2 / N^2
        SE_cluster(Delta_hat) = sqrt(Var_hat(Delta_hat))

    Studentized Test Statistic:
        t_stat = Delta_hat / SE_cluster(Delta_hat)

    Degrees of Freedom:
        df = M - 1  (where M >= 160 unique host stars)

    One-Sided Superiority p-value:
        p_t_sup = 1 - F_{t_{M-1}}(t_stat)

    Parameters
    ----------
    cluster_ids : array-like of shape (N,)
        Host star identifiers (e.g. TIC IDs) for each injection trial.
    hits_a : array-like of shape (N,)
        Binary indicators (0 or 1) indicating recovery by Detector A.
    hits_b : array-like of shape (N,)
        Binary indicators (0 or 1) indicating recovery by Detector B.

    Returns
    -------
    dict
        - 'obs_delta': float, unstandardized difference in recall (Delta_hat)
        - 'obs_diff_k': int, total net difference in recoveries (sum D_i)
        - 'n_trials': int, total injection trials N
        - 'm_clusters': int, unique host star clusters M
        - 'se_cluster': float, cluster-robust standard error SE_cluster(Delta_hat)
        - 't_stat': float, studentized cluster t-statistic
        - 'df': int, degrees of freedom M - 1
        - 'p_t_sup': float, one-sided superiority p-value for H0: Delta <= 0 vs H1: Delta > 0
        - 'p_t_def': float, one-sided deficit p-value for H0: Delta >= 0 vs H1: Delta < 0
        - 'p_t_two_sided': float, two-sided p-value 2 * min(p_t_sup, p_t_def)
        - 'ci_95_t': list of float [lo, hi], analytical cluster t-distribution 95% CI
    """
    cluster_ids = np.asarray(cluster_ids)
    hits_a = np.asarray(hits_a, dtype=int)
    hits_b = np.asarray(hits_b, dtype=int)

    if len(cluster_ids) != len(hits_a) or len(hits_a) != len(hits_b):
        raise ValueError("Lengths of cluster_ids, hits_a, and hits_b must match.")

    n_trials = len(cluster_ids)
    if n_trials == 0:
        raise ValueError("Input arrays cannot be empty.")

    unique_clusters = np.unique(cluster_ids)
    m = len(unique_clusters)
    if m < 2:
        raise ValueError("At least 2 clusters are required for clustered t-test.")

    d_i = np.empty(m, dtype=int)
    n_i = np.empty(m, dtype=int)
    for idx, c in enumerate(unique_clusters):
        mask = (cluster_ids == c)
        d_i[idx] = int(np.sum(hits_a[mask]) - np.sum(hits_b[mask]))
        n_i[idx] = int(np.sum(mask))

    obs_diff_k = int(np.sum(d_i))
    obs_delta = float(obs_diff_k / n_trials)

    # Linearized ratio residuals: u_i = D_i - Delta_hat * n_i
    u_i = d_i - obs_delta * n_i
    var_delta = (m / (m - 1)) * np.sum(u_i**2) / (n_trials**2)
    se_cluster = float(np.sqrt(max(1e-12, var_delta)))

    t_stat = float(obs_delta / se_cluster)
    df = m - 1

    p_t_sup = float(1.0 - student_t.cdf(t_stat, df=df))
    p_t_def = float(student_t.cdf(t_stat, df=df))
    p_t_two_sided = float(min(1.0, 2.0 * min(p_t_sup, p_t_def)))

    t_crit = float(student_t.ppf(0.975, df=df))
    ci_95_t = [float(obs_delta - t_crit * se_cluster), float(obs_delta + t_crit * se_cluster)]

    return {
        "obs_delta": obs_delta,
        "obs_diff_k": obs_diff_k,
        "n_trials": n_trials,
        "m_clusters": m,
        "se_cluster": se_cluster,
        "t_stat": t_stat,
        "df": df,
        "p_t_sup": p_t_sup,
        "p_t_def": p_t_def,
        "p_t_two_sided": p_t_two_sided,
        "ci_95_t": ci_95_t,
    }
