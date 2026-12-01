"""
EXOAI-TESS Priority P1: Historical Benchmark Statistical Reproduction
=====================================================================
Independently recomputes FAR, Clopper-Pearson CIs, recovery metrics,
McNemar tests, cluster bootstrap, and three-stage attrition from raw
historical test-set evaluation files.

Does NOT modify any historical artifact.
"""
import json
import csv
import hashlib
import ast
from pathlib import Path
from math import comb, log, factorial
from scipy import stats
import numpy as np
import pandas as pd

# ──────────────────────────────────────────────────────────────────────
# 0. File paths
# ──────────────────────────────────────────────────────────────────────
BASE = Path(".")
BASELINES_NULL = BASE / "pilot_out/R3/baselines_eval/baselines_test_null_results.csv"
BASELINES_INJ  = BASE / "pilot_out/R3/baselines_eval/baselines_test_injection_results.csv"
BASELINES_METRICS = BASE / "pilot_out/R3/baselines_eval/baselines_test_benchmark_metrics.json"
MLA_NULL       = BASE / "pilot_out/R3/ml_a_test_null_results.csv"
MLA_INJ        = BASE / "pilot_out/R3/ml_a_test_injection_results.csv"
MLA_METRICS    = BASE / "pilot_out/R3/ml_a_test_benchmark_metrics.json"
MLA_THRESHOLDS = BASE / "pilot_out/R3/ml_a_thresholds.json"
SPLIT_FILE     = BASE / "targets_r3_split.csv"

OUT_DIR = BASE / "reports"
OUT_DIR.mkdir(exist_ok=True)

# ──────────────────────────────────────────────────────────────────────
# 1. Load data
# ──────────────────────────────────────────────────────────────────────
bn = pd.read_csv(BASELINES_NULL)
bi = pd.read_csv(BASELINES_INJ)
mn = pd.read_csv(MLA_NULL)
mi = pd.read_csv(MLA_INJ)

with open(BASELINES_METRICS) as f:
    bm = json.load(f)
with open(MLA_METRICS) as f:
    mm = json.load(f)
with open(MLA_THRESHOLDS) as f:
    mt = json.load(f)

split = pd.read_csv(SPLIT_FILE)
test_tics = set(split[split["split"] == "test"]["tic_id"].astype(int))

print("=" * 70)
print("EXOAI-TESS P1: STATISTICAL REPRODUCTION AUDIT")
print("=" * 70)

# ──────────────────────────────────────────────────────────────────────
# 2. Verify data integrity
# ──────────────────────────────────────────────────────────────────────
print("\n── DATA INTEGRITY ──")
print(f"Baseline null records: {len(bn)} (unique TICs: {bn['tic'].nunique()})")
print(f"Baseline injection records: {len(bi)} (unique trials: {bi.groupby(['tic','trial_idx']).ngroups})")
print(f"ML-A null records: {len(mn)} (unique TICs: {mn['tic'].nunique()})")
print(f"ML-A injection records: {len(mi)} (unique trials: {mi.groupby(['tic','trial_idx']).ngroups})")
print(f"Split test TICs: {len(test_tics)}")

# Verify TIC coverage
assert set(bn['tic']) == set(mn['tic']), "Baseline and ML-A null TICs differ!"
assert set(bn['tic']).issubset(test_tics), "Null TICs not subset of test split!"
assert set(bi['tic']).issubset(test_tics), "Injection TICs not subset of test split!"
print("✓ All null and injection TICs belong to the frozen 80-star test partition.")

# Verify injection identity alignment
bi_keys = set(zip(bi['tic'], bi['trial_idx']))
mi_keys = set(zip(mi['tic'], mi['trial_idx']))
assert bi_keys == mi_keys, f"Injection keys differ! Baseline-only: {bi_keys - mi_keys}, ML-A-only: {mi_keys - bi_keys}"
print(f"✓ All 239 injection trials match between baseline and ML-A evaluation files.")

# Check for duplicates
assert len(bn) == bn['tic'].nunique(), "Duplicate TICs in baseline null!"
assert len(mn) == mn['tic'].nunique(), "Duplicate TICs in ML-A null!"
assert len(bi) == bi.groupby(['tic','trial_idx']).ngroups, "Duplicate trials in baseline injection!"
assert len(mi) == mi.groupby(['tic','trial_idx']).ngroups, "Duplicate trials in ML-A injection!"
print("✓ Zero duplicate records in any evaluation file.")

# ──────────────────────────────────────────────────────────────────────
# 3. Clopper-Pearson exact binomial CI
# ──────────────────────────────────────────────────────────────────────
def clopper_pearson(k, n, alpha=0.05):
    """Two-sided exact Clopper-Pearson confidence interval."""
    if k == 0:
        lo = 0.0
    else:
        lo = stats.beta.ppf(alpha / 2, k, n - k + 1)
    if k == n:
        hi = 1.0
    else:
        hi = stats.beta.ppf(1 - alpha / 2, k + 1, n - k)
    return float(lo), float(hi)

# ──────────────────────────────────────────────────────────────────────
# 4. RECOMPUTE EMPIRICAL FAR AND CONFIDENCE INTERVALS
# ──────────────────────────────────────────────────────────────────────
print("\n── EMPIRICAL FALSE ALARM RATES (FAR) ──")

# Extract thresholds from historical metrics
bls_thr_005 = bm["empirical_far"]["bls"]["0.05"]["threshold"]
tls_thr_005 = bm["empirical_far"]["tls"]["0.05"]["threshold"]
mla_thr_005 = mt["0.05"]["threshold"]

# Historical thresholds from the recorded metrics
thresholds = {
    "ML-A": {"threshold": mla_thr_005, "source": "ml_a_thresholds.json['0.05']"},
    "BLS":  {"threshold": bls_thr_005,  "source": "baselines_test_benchmark_metrics.json['empirical_far']['bls']['0.05']"},
    "TLS":  {"threshold": tls_thr_005,  "source": "baselines_test_benchmark_metrics.json['empirical_far']['tls']['0.05']"},
}

far_results = {}

# BLS FAR at nominal 0.05
bls_false_alarms = (bn["bls_score"] >= bls_thr_005).sum()
bls_n = len(bn)
bls_far = bls_false_alarms / bls_n
bls_ci = clopper_pearson(int(bls_false_alarms), bls_n)
far_results["BLS"] = {
    "threshold": bls_thr_005,
    "obs_k": int(bls_false_alarms),
    "n": bls_n,
    "emp_far": bls_far,
    "ci_95_lo": bls_ci[0],
    "ci_95_hi": bls_ci[1],
}

# TLS FAR at nominal 0.05
tls_false_alarms = (bn["tls_score"] >= tls_thr_005).sum()
tls_n = len(bn)
tls_far = tls_false_alarms / tls_n
tls_ci = clopper_pearson(int(tls_false_alarms), tls_n)
far_results["TLS"] = {
    "threshold": tls_thr_005,
    "obs_k": int(tls_false_alarms),
    "n": tls_n,
    "emp_far": tls_far,
    "ci_95_lo": tls_ci[0],
    "ci_95_hi": tls_ci[1],
}

# ML-A FAR at nominal 0.05
mla_false_alarms = (mn["s_star"] >= mla_thr_005).sum()
mla_n = len(mn)
mla_far = mla_false_alarms / mla_n
mla_ci = clopper_pearson(int(mla_false_alarms), mla_n)
far_results["ML-A"] = {
    "threshold": mla_thr_005,
    "obs_k": int(mla_false_alarms),
    "n": mla_n,
    "emp_far": mla_far,
    "ci_95_lo": mla_ci[0],
    "ci_95_hi": mla_ci[1],
}

for det, r in far_results.items():
    print(f"  {det}: k={r['obs_k']}/{r['n']}, FAR={r['emp_far']:.4f}, "
          f"95% CP CI=[{r['ci_95_lo']:.6f}, {r['ci_95_hi']:.6f}], "
          f"threshold={r['threshold']:.6f}")

# Verify against historical recorded values
print("\n  ── Comparison with recorded metrics ──")
hist_bls = bm["empirical_far"]["bls"]["0.05"]
hist_tls = bm["empirical_far"]["tls"]["0.05"]
hist_mla = mm["false_alarm_eval"]["0.05"]

for name, recomp, hist in [
    ("BLS", far_results["BLS"], hist_bls),
    ("TLS", far_results["TLS"], hist_tls),
    ("ML-A", far_results["ML-A"], hist_mla),
]:
    k_match = recomp["obs_k"] == hist["obs_k"]
    far_match = abs(recomp["emp_far"] - hist["emp_far"]) < 1e-10
    ci_match = (abs(recomp["ci_95_lo"] - hist["ci_95"][0]) < 1e-10 and
                abs(recomp["ci_95_hi"] - hist["ci_95"][1]) < 1e-10)
    status = "✓ MATCH" if (k_match and far_match and ci_match) else "✗ MISMATCH"
    print(f"  {name}: {status} (k: {recomp['obs_k']} vs {hist['obs_k']}, "
          f"FAR: {recomp['emp_far']:.4f} vs {hist['emp_far']:.4f})")

# Save FAR results
far_df = pd.DataFrame([
    {
        "detector": det,
        "nominal_far_target": 0.05,
        "threshold": r["threshold"],
        "false_positives_k": r["obs_k"],
        "n_presumed_negative_stars": r["n"],
        "empirical_far": r["emp_far"],
        "cp_ci_95_lo": r["ci_95_lo"],
        "cp_ci_95_hi": r["ci_95_hi"],
        "method": "Clopper-Pearson exact binomial",
        "source_null_file": str(MLA_NULL if det == "ML-A" else BASELINES_NULL),
        "source_score_column": "s_star" if det == "ML-A" else f"{det.lower()}_score",
    }
    for det, r in far_results.items()
])
far_df.to_csv(OUT_DIR / "ml_a_phase_p1_far_confidence_intervals.csv", index=False)
print(f"\n  Saved: reports/ml_a_phase_p1_far_confidence_intervals.csv")

# ──────────────────────────────────────────────────────────────────────
# 5. RECOMPUTE STRICT RECOVERY METRICS
# ──────────────────────────────────────────────────────────────────────
print("\n── RECOVERY METRICS AT FAR 0.05 ──")

def period_match_strict(p_cand, p_true, tol=0.01):
    """Strict period match: relative error < 1%, aliases=[1.0] only."""
    return abs(p_cand - p_true) / p_true < tol

def period_match_lenient(p_cand, p_true, tol=0.01, aliases=None):
    """Lenient period match: check all alias ratios."""
    if aliases is None:
        aliases = [1.0, 0.5, 2.0, 1/3, 3.0, 1.5, 2/3]
    for r in aliases:
        expected = r * p_true
        if abs(p_cand - expected) / expected < tol:
            return True
    return False

# BLS recovery (strict)
bi["bls_strict_match"] = bi.apply(
    lambda row: period_match_strict(row["bls_period"], row["true_period"]), axis=1
)
bi["bls_hit_strict_005"] = bi["bls_strict_match"] & (bi["bls_score"] >= bls_thr_005)
bls_strict_hits = bi["bls_hit_strict_005"].sum()

# TLS recovery (strict)
bi["tls_strict_match"] = bi.apply(
    lambda row: period_match_strict(row["tls_period"], row["true_period"]), axis=1
)
bi["tls_hit_strict_005"] = bi["tls_strict_match"] & (bi["tls_score"] >= tls_thr_005)
tls_strict_hits = bi["tls_hit_strict_005"].sum()

# ML-A recovery (strict and lenient) - from pre-recorded columns
mla_strict_hits = mi["hit_strict_05"].sum()
mla_lenient_hits = mi["hit_lenient_05"].sum()

# Also independently verify ML-A strict from raw scores and periods
mi["my_strict_match"] = mi.apply(
    lambda row: period_match_strict(row["ml_a_period"], row["true_period"]), axis=1
)
mi["my_hit_strict_05"] = mi["my_strict_match"] & (mi["ml_a_score"] >= mla_thr_005)
mla_strict_recomputed = mi["my_hit_strict_05"].sum()

# ML-A lenient independently
mi["my_lenient_match"] = mi.apply(
    lambda row: period_match_lenient(row["ml_a_period"], row["true_period"]), axis=1
)
mi["my_hit_lenient_05"] = mi["my_lenient_match"] & (mi["ml_a_score"] >= mla_thr_005)
mla_lenient_recomputed = mi["my_hit_lenient_05"].sum()

n_trials = 239

recovery_results = {
    "ML-A strict": {"hits": int(mla_strict_hits), "recomputed": int(mla_strict_recomputed)},
    "ML-A lenient": {"hits": int(mla_lenient_hits), "recomputed": int(mla_lenient_recomputed)},
    "BLS strict": {"hits": int(bls_strict_hits), "recomputed": int(bls_strict_hits)},
    "TLS strict": {"hits": int(tls_strict_hits), "recomputed": int(tls_strict_hits)},
}

for name, r in recovery_results.items():
    ci = clopper_pearson(r["hits"], n_trials)
    r["ci_lo"] = ci[0]
    r["ci_hi"] = ci[1]
    r["recall"] = r["hits"] / n_trials
    match_str = f" (recomputed: {r['recomputed']})" if r["hits"] != r["recomputed"] else ""
    print(f"  {name}: {r['hits']}/{n_trials} = {r['recall']*100:.2f}% "
          f"[{ci[0]*100:.2f}%, {ci[1]*100:.2f}%]{match_str}")

# Verify against historical
hist_bls_005 = bm["recovery"]["bls"]["0.05"]["strict"]["hits"]
hist_tls_005 = bm["recovery"]["tls"]["0.05"]["strict"]["hits"]
hist_mla_005_s = mm["recall_eval"]["0.05"]["strict"]["hits"]
hist_mla_005_l = mm["recall_eval"]["0.05"]["lenient"]["hits"]

print(f"\n  ── Comparison with recorded metrics ──")
print(f"  ML-A strict: recomputed={mla_strict_recomputed}, recorded={hist_mla_005_s} → {'✓ MATCH' if mla_strict_recomputed == hist_mla_005_s else '✗ MISMATCH'}")
print(f"  ML-A lenient: recomputed={mla_lenient_recomputed}, recorded={hist_mla_005_l} → {'✓ MATCH' if mla_lenient_recomputed == hist_mla_005_l else '✗ MISMATCH'}")
print(f"  BLS strict: recomputed={bls_strict_hits}, recorded={hist_bls_005} → {'✓ MATCH' if bls_strict_hits == hist_bls_005 else '✗ MISMATCH'}")
print(f"  TLS strict: recomputed={tls_strict_hits}, recorded={hist_tls_005} → {'✓ MATCH' if tls_strict_hits == hist_tls_005 else '✗ MISMATCH'}")

# ──────────────────────────────────────────────────────────────────────
# 6. BLS LENIENT RECOVERY
# ──────────────────────────────────────────────────────────────────────
bi["bls_lenient_match"] = bi.apply(
    lambda row: period_match_lenient(row["bls_period"], row["true_period"]), axis=1
)
bi["bls_hit_lenient_005"] = bi["bls_lenient_match"] & (bi["bls_score"] >= bls_thr_005)
bls_lenient_hits = int(bi["bls_hit_lenient_005"].sum())

bi["tls_lenient_match"] = bi.apply(
    lambda row: period_match_lenient(row["tls_period"], row["true_period"]), axis=1
)
bi["tls_hit_lenient_005"] = bi["tls_lenient_match"] & (bi["tls_score"] >= tls_thr_005)
tls_lenient_hits = int(bi["tls_hit_lenient_005"].sum())

hist_bls_len_005 = bm["recovery"]["bls"]["0.05"]["lenient_phase_b"]["hits"]
hist_tls_len_005 = bm["recovery"]["tls"]["0.05"]["lenient_phase_b"]["hits"]
print(f"\n  BLS lenient: recomputed={bls_lenient_hits}, recorded={hist_bls_len_005} → {'✓ MATCH' if bls_lenient_hits == hist_bls_len_005 else '✗ MISMATCH'}")
print(f"  TLS lenient: recomputed={tls_lenient_hits}, recorded={hist_tls_len_005} → {'✓ MATCH' if tls_lenient_hits == hist_tls_len_005 else '✗ MISMATCH'}")

# ──────────────────────────────────────────────────────────────────────
# 7. EXACT MCNEMAR TESTS (FAR 0.05)
# ──────────────────────────────────────────────────────────────────────
print("\n── EXACT MCNEMAR TESTS (FAR 0.05, Strict Matching) ──")

# Merge outcomes per trial
merged = bi[["tic", "trial_idx", "bls_hit_strict_005", "tls_hit_strict_005"]].merge(
    mi[["tic", "trial_idx", "my_hit_strict_05"]],
    on=["tic", "trial_idx"], how="inner"
)
merged.rename(columns={"my_hit_strict_05": "mla_hit_strict_005"}, inplace=True)
assert len(merged) == 239, f"Merged length {len(merged)} != 239"

def exact_mcnemar(a_hits, b_hits, labels):
    """
    Exact McNemar test (two-sided).
    a_hits: boolean array of detector A hits
    b_hits: boolean array of detector B hits
    Returns: (b_only, c_only, exact_p_value)
    where b = A_hit & ~B_hit (discordant: A detected, B missed)
          c = ~A_hit & B_hit (discordant: B detected, A missed)
    """
    b = int(((a_hits) & (~b_hits)).sum())  # A detected, B didn't
    c = int(((~a_hits) & (b_hits)).sum())  # B detected, A didn't
    # Two-sided exact binomial test
    n_disc = b + c
    if n_disc == 0:
        return b, c, 1.0
    # p-value = 2 * min(P(X <= min(b,c)), P(X >= max(b,c))) capped at 1.0
    # Using scipy's exact binomial test
    result = stats.binomtest(min(b, c), n_disc, 0.5, alternative='two-sided')
    return b, c, float(result.pvalue)

mcnemar_results = []

# ML-A vs BLS
b_mla_bls, c_mla_bls, p_mla_bls = exact_mcnemar(
    merged["mla_hit_strict_005"].values,
    merged["bls_hit_strict_005"].values,
    "ML-A vs BLS"
)
mcnemar_results.append({
    "comparison": "ML-A vs BLS",
    "detector_A": "ML-A", "detector_B": "BLS",
    "A_only (b)": b_mla_bls, "B_only (c)": c_mla_bls,
    "n_discordant": b_mla_bls + c_mla_bls,
    "exact_p_value": p_mla_bls,
    "direction": "BLS > ML-A" if c_mla_bls > b_mla_bls else "ML-A > BLS",
})
print(f"  ML-A vs BLS: b(ML-A only)={b_mla_bls}, c(BLS only)={c_mla_bls}, "
      f"p={p_mla_bls:.2e}")

# ML-A vs TLS
b_mla_tls, c_mla_tls, p_mla_tls = exact_mcnemar(
    merged["mla_hit_strict_005"].values,
    merged["tls_hit_strict_005"].values,
    "ML-A vs TLS"
)
mcnemar_results.append({
    "comparison": "ML-A vs TLS",
    "detector_A": "ML-A", "detector_B": "TLS",
    "A_only (b)": b_mla_tls, "B_only (c)": c_mla_tls,
    "n_discordant": b_mla_tls + c_mla_tls,
    "exact_p_value": p_mla_tls,
    "direction": "TLS > ML-A" if c_mla_tls > b_mla_tls else "ML-A > TLS",
})
print(f"  ML-A vs TLS: b(ML-A only)={b_mla_tls}, c(TLS only)={c_mla_tls}, "
      f"p={p_mla_tls:.2e}")

# BLS vs TLS
b_bls_tls, c_bls_tls, p_bls_tls = exact_mcnemar(
    merged["bls_hit_strict_005"].values,
    merged["tls_hit_strict_005"].values,
    "BLS vs TLS"
)
mcnemar_results.append({
    "comparison": "BLS vs TLS",
    "detector_A": "BLS", "detector_B": "TLS",
    "A_only (b)": b_bls_tls, "B_only (c)": c_bls_tls,
    "n_discordant": b_bls_tls + c_bls_tls,
    "exact_p_value": p_bls_tls,
    "direction": "TLS > BLS" if c_bls_tls > b_bls_tls else "BLS > TLS",
})
print(f"  BLS vs TLS: b(BLS only)={b_bls_tls}, c(TLS only)={c_bls_tls}, "
      f"p={p_bls_tls:.2e}")

# Verify against expected discordant counts
print(f"\n  ── Discordant count verification ──")
print(f"  ML-A vs BLS: expected b=9, c=63 → actual b={b_mla_bls}, c={c_mla_bls} → {'✓ MATCH' if b_mla_bls==9 and c_mla_bls==63 else '✗ MISMATCH'}")
print(f"  ML-A vs TLS: expected b=4, c=74 → actual b={b_mla_tls}, c={c_mla_tls} → {'✓ MATCH' if b_mla_tls==4 and c_mla_tls==74 else '✗ MISMATCH'}")
print(f"  BLS vs TLS: expected b=5, c=21 → actual b={b_bls_tls}, c={c_bls_tls} → {'✓ MATCH' if b_bls_tls==5 and c_bls_tls==21 else '✗ MISMATCH'}")

# Save McNemar results
pd.DataFrame(mcnemar_results).to_csv(OUT_DIR / "ml_a_phase_p1_mcnemar_results.csv", index=False)
print(f"\n  Saved: reports/ml_a_phase_p1_mcnemar_results.csv")

# ──────────────────────────────────────────────────────────────────────
# 8. CLUSTER BOOTSTRAP
# ──────────────────────────────────────────────────────────────────────
print("\n── CLUSTER BOOTSTRAP (B=2000, seed=20261027) ──")

SEED = 20261027
N_BOOT = 2000

# Cluster by TIC (star-level bootstrap)
# Each star has multiple injection trials
merged_for_boot = merged.copy()
unique_tics = sorted(merged_for_boot["tic"].unique())
n_clusters = len(unique_tics)
print(f"  Clusters (unique TICs): {n_clusters}")

rng = np.random.RandomState(SEED)

def cluster_bootstrap_diff(df, hit_col_a, hit_col_b, rng, n_boot=2000):
    """
    Cluster (star-level) bootstrap for recall difference (A - B).
    Returns: point_diff, se, ci_lo, ci_hi, n_exceedances, boot_diffs
    """
    tic_groups = df.groupby("tic")
    tic_list = sorted(tic_groups.groups.keys())
    n_tics = len(tic_list)

    # Point estimate
    point_a = df[hit_col_a].mean()
    point_b = df[hit_col_b].mean()
    point_diff = point_a - point_b

    boot_diffs = np.empty(n_boot)
    for i in range(n_boot):
        sampled_tics = rng.choice(tic_list, size=n_tics, replace=True)
        boot_rows = pd.concat([tic_groups.get_group(t) for t in sampled_tics], ignore_index=True)
        boot_a = boot_rows[hit_col_a].mean()
        boot_b = boot_rows[hit_col_b].mean()
        boot_diffs[i] = boot_a - boot_b

    se = float(np.std(boot_diffs, ddof=1))
    ci_lo = float(np.percentile(boot_diffs, 2.5))
    ci_hi = float(np.percentile(boot_diffs, 97.5))

    # Count exceedances (how many bootstrap samples show diff >= 0)
    n_exceed = int(np.sum(boot_diffs >= 0))

    return point_diff, se, ci_lo, ci_hi, n_exceed, boot_diffs

bootstrap_results = {}

# ML-A vs BLS
diff_mla_bls, se_mla_bls, ci_lo_mla_bls, ci_hi_mla_bls, exc_mla_bls, _ = \
    cluster_bootstrap_diff(merged_for_boot, "mla_hit_strict_005", "bls_hit_strict_005", rng, N_BOOT)
bootstrap_results["ML-A vs BLS"] = {
    "point_diff_pp": diff_mla_bls * 100,
    "se_pp": se_mla_bls * 100,
    "ci_95_lo_pp": ci_lo_mla_bls * 100,
    "ci_95_hi_pp": ci_hi_mla_bls * 100,
    "n_exceedances_ge_0": exc_mla_bls,
    "n_boot": N_BOOT,
    "finite_sample_p": (exc_mla_bls + 1) / (N_BOOT + 1),
}

# ML-A vs TLS
rng2 = np.random.RandomState(SEED)
diff_mla_tls, se_mla_tls, ci_lo_mla_tls, ci_hi_mla_tls, exc_mla_tls, _ = \
    cluster_bootstrap_diff(merged_for_boot, "mla_hit_strict_005", "tls_hit_strict_005", rng2, N_BOOT)
bootstrap_results["ML-A vs TLS"] = {
    "point_diff_pp": diff_mla_tls * 100,
    "se_pp": se_mla_tls * 100,
    "ci_95_lo_pp": ci_lo_mla_tls * 100,
    "ci_95_hi_pp": ci_hi_mla_tls * 100,
    "n_exceedances_ge_0": exc_mla_tls,
    "n_boot": N_BOOT,
    "finite_sample_p": (exc_mla_tls + 1) / (N_BOOT + 1),
}

# BLS vs TLS
rng3 = np.random.RandomState(SEED)
diff_bls_tls, se_bls_tls, ci_lo_bls_tls, ci_hi_bls_tls, exc_bls_tls, _ = \
    cluster_bootstrap_diff(merged_for_boot, "bls_hit_strict_005", "tls_hit_strict_005", rng3, N_BOOT)
bootstrap_results["BLS vs TLS"] = {
    "point_diff_pp": diff_bls_tls * 100,
    "se_pp": se_bls_tls * 100,
    "ci_95_lo_pp": ci_lo_bls_tls * 100,
    "ci_95_hi_pp": ci_hi_bls_tls * 100,
    "n_exceedances_ge_0": exc_bls_tls,
    "n_boot": N_BOOT,
    "finite_sample_p": (exc_bls_tls + 1) / (N_BOOT + 1),
}

for comp, r in bootstrap_results.items():
    print(f"  {comp}: diff={r['point_diff_pp']:.2f} pp, "
          f"95% CI=[{r['ci_95_lo_pp']:.2f}, {r['ci_95_hi_pp']:.2f}] pp, "
          f"exceedances≥0: {r['n_exceedances_ge_0']}/{N_BOOT}")

# Compare with expected historical
print(f"\n  ── Comparison with expected historical bootstrap ──")
exp = {
    "ML-A vs BLS": (-22.59, -29.17, -16.46),
    "ML-A vs TLS": (-29.29, -35.29, -23.53),
    "BLS vs TLS": (-6.69, -10.50, -2.92),
}
for comp, (e_diff, e_lo, e_hi) in exp.items():
    r = bootstrap_results[comp]
    diff_close = abs(r["point_diff_pp"] - e_diff) < 0.05
    ci_lo_close = abs(r["ci_95_lo_pp"] - e_lo) < 2.0  # Bootstrap CIs have sampling variance
    ci_hi_close = abs(r["ci_95_hi_pp"] - e_hi) < 2.0
    status = "✓ CONSISTENT" if diff_close else "⚠ DIFF MISMATCH"
    print(f"  {comp}: point diff {r['point_diff_pp']:.2f} vs expected {e_diff} → {status}")
    print(f"    CI: [{r['ci_95_lo_pp']:.2f}, {r['ci_95_hi_pp']:.2f}] vs expected [{e_lo}, {e_hi}]")

# Save bootstrap results
with open(OUT_DIR / "ml_a_phase_p1_bootstrap_reproduction.json", "w") as f:
    json.dump({
        "seed": SEED,
        "n_boot": N_BOOT,
        "n_clusters": n_clusters,
        "cluster_unit": "TIC (star)",
        "convention": "percentile CI (2.5th, 97.5th); finite-sample p = (exceedances+1)/(B+1)",
        "comparisons": bootstrap_results,
    }, f, indent=2)
print(f"\n  Saved: reports/ml_a_phase_p1_bootstrap_reproduction.json")

# ──────────────────────────────────────────────────────────────────────
# 9. THREE-STAGE ATTRITION ANALYSIS
# ──────────────────────────────────────────────────────────────────────
print("\n── THREE-STAGE CANDIDATE ATTRITION ──")

# Stage 1: BLS Top-5 candidate pool sensitivity
# Parse bls_candidates JSON column to check if any of top-5 candidates
# match the true period within 1%
bi["bls_candidates_parsed"] = bi["bls_candidates"].apply(ast.literal_eval)

def check_top5_strict(candidates, true_period, tol=0.01):
    """Check if any of the top-5 BLS candidates match true period strictly."""
    for cand in candidates[:5]:
        if abs(cand["period"] - true_period) / true_period < tol:
            return True
    return False

def get_best_strict_rank(candidates, true_period, tol=0.01):
    """Get rank of best strictly matching candidate (1-indexed), or None."""
    for cand in candidates[:5]:
        if abs(cand["period"] - true_period) / true_period < tol:
            return cand["rank"]
    return None

bi["pool_hit"] = bi.apply(
    lambda row: check_top5_strict(row["bls_candidates_parsed"], row["true_period"]),
    axis=1
)
bi["best_strict_rank"] = bi.apply(
    lambda row: get_best_strict_rank(row["bls_candidates_parsed"], row["true_period"]),
    axis=1
)

pool_hits = int(bi["pool_hit"].sum())
print(f"  Stage 1 — BLS Top-5 Candidate Pool: {pool_hits}/239 strict matches in top-5")

# Verify against recorded candidate_pool_sensitivity
hist_pool = bm["candidate_pool_sensitivity"]["hits"]
print(f"    Recorded: {hist_pool} → {'✓ MATCH' if pool_hits == hist_pool else '✗ MISMATCH'}")

# BLS Top-1 strict: how many have the correct period as rank 1
bi["top1_strict"] = bi.apply(
    lambda row: period_match_strict(row["bls_candidates_parsed"][0]["period"], row["true_period"])
    if len(row["bls_candidates_parsed"]) > 0 else False,
    axis=1
)
top1_strict = int(bi["top1_strict"].sum())
print(f"  BLS Top-1 ungated strict: {top1_strict}/239")

# Stage 2: ML-A ranks the correct candidate first (before thresholding)
# ML-A score reflects the best candidate's score. We need to check
# which injection trials have the ML-A top-scored candidate match the true period.
# From ml_a_test_injection_results.csv:
# ml_a_period = best candidate's period, ml_a_score = best candidate's score
# period_match_strict = whether ml_a_period matches true_period within 1%
mla_correct_ranked_first = int(mi["period_match_strict"].sum())
print(f"  Stage 2 — ML-A ranks correct candidate first: {mla_correct_ranked_first}/239")

# Stage 3: After threshold
mla_after_threshold = int(mla_strict_recomputed)
print(f"  Stage 3 — After ML-A FAR 0.05 threshold: {mla_after_threshold}/239")

# Attrition calculation
stage1_to_2 = pool_hits - mla_correct_ranked_first
stage2_to_3 = mla_correct_ranked_first - mla_after_threshold
total_loss = pool_hits - mla_after_threshold
print(f"\n  Stage 1→2 loss (misranking): {stage1_to_2}")
print(f"  Stage 2→3 loss (thresholding): {stage2_to_3}")
print(f"  Total loss: {total_loss}")

# Save attrition analysis
attrition_data = {
    "stage": ["Stage 1: BLS Top-5 pool", "Stage 2: ML-A correct rank 1", "Stage 3: After threshold"],
    "count": [pool_hits, mla_correct_ranked_first, mla_after_threshold],
    "denominator": [239, 239, 239],
    "loss_from_previous": [None, stage1_to_2, stage2_to_3],
    "description": [
        "Injections with true period in BLS top-5 candidates (strict <1%)",
        "Injections where ML-A top-scored candidate matches true period (strict <1%)",
        "Stage 2 retained after ML-A score >= 0.755 (FAR 0.05 threshold)"
    ]
}
attrition_df = pd.DataFrame(attrition_data)
attrition_df.to_csv(OUT_DIR / "ml_a_phase_p1_attrition_analysis.csv", index=False)
print(f"\n  Saved: reports/ml_a_phase_p1_attrition_analysis.csv")

# Expected figures comparison
print(f"\n  ── Comparison with expected attrition figures ──")
print(f"  Pool: recomputed={pool_hits}, expected=162 → {'✓ MATCH' if pool_hits==162 else '✗ MISMATCH'}")
print(f"  ML-A rank 1: recomputed={mla_correct_ranked_first}, expected=80 → {'✓ MATCH' if mla_correct_ranked_first==80 else '✗ MISMATCH'}")
print(f"  After threshold: recomputed={mla_after_threshold}, expected=45 → {'✓ MATCH' if mla_after_threshold==45 else '✗ MISMATCH'}")

# ──────────────────────────────────────────────────────────────────────
# 10. CONSISTENCY SUMMARY
# ──────────────────────────────────────────────────────────────────────
print("\n══════════════════════════════════════════════════════════════════════")
print("REPRODUCTION SUMMARY")
print("══════════════════════════════════════════════════════════════════════")
print(f"  FAR — BLS: {far_results['BLS']['obs_k']}/80 = {far_results['BLS']['emp_far']:.4f}")
print(f"  FAR — TLS: {far_results['TLS']['obs_k']}/80 = {far_results['TLS']['emp_far']:.4f}")
print(f"  FAR — ML-A: {far_results['ML-A']['obs_k']}/80 = {far_results['ML-A']['emp_far']:.4f}")
print(f"  Recovery (strict, FAR 0.05) — ML-A: {mla_strict_recomputed}/239 = {mla_strict_recomputed/239*100:.2f}%")
print(f"  Recovery (lenient, FAR 0.05) — ML-A: {mla_lenient_recomputed}/239 = {mla_lenient_recomputed/239*100:.2f}%")
print(f"  Recovery (strict, FAR 0.05) — BLS: {bls_strict_hits}/239 = {bls_strict_hits/239*100:.2f}%")
print(f"  Recovery (strict, FAR 0.05) — TLS: {tls_strict_hits}/239 = {tls_strict_hits/239*100:.2f}%")
print(f"  McNemar ML-A vs BLS: b={b_mla_bls}, c={c_mla_bls}, p={p_mla_bls:.2e}")
print(f"  McNemar ML-A vs TLS: b={b_mla_tls}, c={c_mla_tls}, p={p_mla_tls:.2e}")
print(f"  McNemar BLS vs TLS: b={b_bls_tls}, c={c_bls_tls}, p={p_bls_tls:.2e}")
print(f"  Attrition: {pool_hits} → {mla_correct_ranked_first} → {mla_after_threshold}")
print("══════════════════════════════════════════════════════════════════════")

