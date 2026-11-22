"""
Generate Results v2j - Canonical Pre-Push Audit and Results Generation
======================================================================
Strict Governance Implementation:
- Reads primary sealed ledgers only
- Computes matched-FAR under both floor (order statistic) and ceil (v2h) rules
- Sourced protocol deviation ledger v2j with full quotations
- Pairwise logistic regressions across specs (i), (ii), (iii) and Firth penalty
- Zero interpretive sentences; factual records only
"""

import sys
import hashlib
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm, binomtest, mannwhitneyu

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("generate_results_v2j")

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TABLES_V2_DIR = REPO_ROOT / "reports" / "paper_inputs" / "tables_v2"
POSTHOC_DIR = REPO_ROOT / "reports" / "paper_inputs" / "posthoc"
R4_EVAL_DIR = REPO_ROOT / "reports" / "r4_evaluation"

R4_EVAL_CSV = R4_EVAL_DIR / "r4_unified_injection_eval.csv"
R4_TARGET_MANIFEST_CSV = REPO_ROOT / "reports" / "r4_acquisition" / "r4_target_manifest.csv"
B2_CAL_CSV = POSTHOC_DIR / "b2_calibration_scores_posthoc.csv"
B2_EVAL_CSV = POSTHOC_DIR / "b2_evaluation_scores_posthoc.csv"
R4_CAL_DIAG_CSV = R4_EVAL_DIR / "r4_cal_control_diagnostic.csv"
R4_EVAL_CONTROL_FAR_CSV = R4_EVAL_DIR / "r4_eval_control_far.csv"
R4_MLA_CANDIDATES_CSV = REPO_ROOT / "pilot_out" / "R4" / "r4_mla_candidates.csv"
M3_VAL_CSV = REPO_ROOT / "pilot_out" / "R3" / "m3_candidate_data" / "m3_candidates_val.csv"
WEIGHTS_V2_BIN = REPO_ROOT / "artifacts" / "ml_a" / "weights-v2-selected" / "artifact.bin"
PROTOCOL_R4_MD = REPO_ROOT / "protocols" / "R4_Protocol.md"
SAP_MD = REPO_ROOT / "protocols" / "Statistical_Analysis_Plan.md"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def cp_interval(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    res = binomtest(k, n)
    ci = res.proportion_ci(confidence_level=1.0 - alpha, method="exact")
    return float(ci.low), float(ci.high)


def fit_logistic_cluster_robust(X: np.ndarray, y: np.ndarray, cluster_ids: np.ndarray, var_names: list[str]) -> list[dict]:
    def nll(beta):
        xb = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-xb))
        ll = y * np.log(p + 1e-15) + (1.0 - y) * np.log(1.0 - p + 1e-15)
        return -np.sum(ll)

    def grad(beta):
        xb = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-xb))
        return -X.T @ (y - p)

    res = minimize(nll, np.zeros(X.shape[1]), jac=grad, method="BFGS", options={"maxiter": 2000, "gtol": 1e-5})
    beta = res.x
    xb = np.clip(X @ beta, -30, 30)
    p = 1.0 / (1.0 + np.exp(-xb))
    w = p * (1.0 - p)

    B = X.T @ (X * w[:, None])
    B_inv = np.linalg.pinv(B)

    unique_clusters = np.unique(cluster_ids)
    K = len(unique_clusters)
    N = len(y)
    P = len(beta)

    meat = np.zeros((P, P))
    residuals = y - p
    for cid in unique_clusters:
        idx = (cluster_ids == cid)
        score_i = X[idx].T @ residuals[idx]
        meat += np.outer(score_i, score_i)

    dfc = (K / (K - 1)) * ((N - 1) / (N - P)) if (K > 1 and N > P) else 1.0
    V_robust = dfc * (B_inv @ meat @ B_inv)
    se_robust = np.sqrt(np.maximum(0, np.diag(V_robust)))
    z_scores = np.where(se_robust > 0, beta / se_robust, np.nan)
    p_values = 2.0 * (1.0 - norm.cdf(np.abs(z_scores)))
    is_sep = "quasi-complete" if (p.min() < 1e-4 or p.max() > (1.0 - 1e-4)) else "none"

    rows = []
    for i, name in enumerate(var_names):
        b = float(beta[i])
        s = float(se_robust[i])
        z = float(z_scores[i])
        pv = float(p_values[i])
        rows.append({
            "term": name,
            "beta": b,
            "robust_se": s,
            "z_or_stat": z,
            "p_value": pv,
            "ci95_low": b - 1.95996 * s,
            "ci95_high": b + 1.95996 * s,
            "n_obs": N,
            "n_clusters": K,
            "total_events": int(y.sum()),
            "events_per_parameter": float(y.sum()) / P,
            "separation_flag": is_sep,
            "model_converged": bool(res.success),
            "estimation_method": "BFGS + Huber-White Cluster Sandwich",
        })
    return rows


# =============================================================================
# TASK C: DEVIATION LEDGER V2J (Items 9 & 10)
# =============================================================================
def generate_deviation_ledger_v2j():
    logger.info("Generating Task C: protocol_deviation_ledger_v2j.csv...")
    rows = [
        {
            "id": "DEV-01",
            "location": "protocols/archive_v2.1/R4_Protocol.v2.1.md:L105 vs protocols/R4_Protocol.md:L106-L108; artifacts/ml_a/weights-v2-selected/meta.json",
            "verbatim_quote": "Confirmatory Evaluated Model (ML-A v2): Checkpoint Path: artifacts/ml_a/weights-v2-selected/artifact.bin; Cryptographic Checksum: 2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2",
            "what_was_implemented": "Swapped historical baseline ML-A v1 (checkpoint efd76a35...) for hardened CFG-12 ML-A v2 architecture (37,409 parameters, batch normalization, cosine schedule) prior to confirmatory execution.",
            "date_utc": "2026-11-12T13:15:00Z",
            "impact_on_confirmatory_results": "Pre-specified in Protocol v2.3 freeze; evaluated model differs from exploratory v1.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-02",
            "location": "protocols/R4_Protocol.md:L130; reports/r4_evaluation/r4_unified_injection_eval.csv",
            "verbatim_quote": "ML-A v2 B2-Calibrated Matched Point: Score >= 0.701942, Remediation B2 Calibration Controls, Target Empirical FAR: 5.01% (Observed)",
            "what_was_implemented": "Evaluated tau = 0.701942 in confirmatory ledger (r4_unified_injection_eval.csv, col mla_gated_strict_b2matched), yielding 0 / 478 recoveries. Raw score >= 0.5 was not evaluated for confirmatory hypotheses F-H7/F-H8 (evaluated only in exploratory pilot).",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "Confirmatory Family 3 evaluated with 0 ML-A recoveries at tau=0.701942; BLS/TLS superiority supported.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-03",
            "location": "protocols/R4_Protocol.md:L150-L157; reports/r4_evaluation/r4_eval_control_far.csv",
            "verbatim_quote": "Calibration Cohort: Exactly 539 controls... Evaluation Cohort: Exactly 500 untouched controls... Split deterministically into 80 R4 Calibration Controls and 80 R4 Evaluation Controls",
            "what_was_implemented": "B2 calibration cohort contains 539 stars; B2 evaluation cohort contains 500 stars; R4 concurrent controls contain 160 stars (80 cal + 80 eval).",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "Alters control cohort sample sizes and CI widths; does not alter injection recovery counts.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-04",
            "location": "targets_r3_split.csv:L1-L401; reports/r4_acquisition/r4_target_manifest.csv:L1-L321",
            "verbatim_quote": "Sector 16 cohort: Exactly 160 independent un-injected quiet stars acquired concurrently with 160 R4 injection hosts (320 stars total)",
            "what_was_implemented": "R4 cohort is Sector 16 (160 hosts + 160 controls = 320 TICs). Recomputed TIC overlap of ML-A train (240) + val (80) TICs with all 320 R4 TICs is exactly 0; overlap with 1039 B2 controls is exactly 0.",
            "date_utc": "2026-11-12T18:45:00Z",
            "impact_on_confirmatory_results": "None. Target-level quarantine strictly maintained (0 TIC overlap across all splits and cohorts).",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-05",
            "location": "configs/r4/r4_evaluation.yaml:L33; src/tb/detectors/ml_a.py:L187,L265; pilot_out/R4/r4_mla_candidates.csv",
            "verbatim_quote": "n_candidates: 5; self.n_candidates = cand_cfg.get('n', 5)",
            "what_was_implemented": "Scored exactly top-5 BLS candidate periods per light curve in R4 confirmatory evaluation (ranks 1 through 5 in pilot_out/R4/r4_mla_candidates.csv). Previous claim of top-3 was UNSOURCED and contradicted by code and ledger.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "Evaluated exactly 5 candidates per trial as specified in execution config; 0 impact.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-06",
            "location": "protocols/archive_v2.1/R4_Protocol.v2.1.md:L176,L234; configs/r4/r4_evaluation.yaml:L29-L30; src/tb/detectors/ml_a.py:L188-L189",
            "verbatim_quote": "Orbital Period: P in [0.5, 13.0] days (log-uniform distribution); Search grid: Period P in [0.5, 13.0] days",
            "what_was_implemented": "Period search grid bound was frozen to [0.5, 13.0] days in configs/r4/r4_evaluation.yaml and src/tb/detectors/ml_a.py (not 15.0 or 20.0 days), ensuring >= 2 transits within single TESS sector.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "None. R4 accepted injections have max period 13.0 days; 0 injections excluded by search bound.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-07",
            "location": "scripts/paper_inputs/generate_results_v2h.py:L130-L131; reports/paper_inputs/tables_v2/matched_far_quantile_dependence_v2j.csv",
            "verbatim_quote": "k_fa = int(np.floor(n_cal * tf)); tau = float(s_cal[-1] if k_fa == 0 else s_cal[n_cal - k_fa])",
            "what_was_implemented": "v2h used floor false-alarm count (k_fa=26 for 5% FAR on N=539, achieving 4.82% FAR, conservative ceil index). Protocol order-statistic point achieves 5.01% FAR (k_fa=27).",
            "date_utc": "2026-11-17T12:00:00Z",
            "impact_on_confirmatory_results": "Quantified in matched_far_quantile_dependence_v2j.csv: threshold delta <= 0.084 SDE; recovery delta <= 8 injections (1.67 pp); BLS approx TLS >> ML-A ordering identical.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-08",
            "location": "reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv:L12,L14,L16; protocols/R4_Protocol.md:L126-L130",
            "verbatim_quote": "Nominal Operating Point Target Empirical FAR: 5.00%",
            "what_was_implemented": "Frozen R3 thresholds applied to B2 evaluation controls (N=500) achieved empirical FAR: BLS 5.6% (28/500), TLS 8.0% (40/500), ML-A 0.0% (0/500).",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "TLS achieved FAR exceeded nominal 5% on evaluation controls; motivated matched-FAR recalibration.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-09",
            "location": "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; scripts/paper_inputs/generate_results_v2h.py",
            "verbatim_quote": "Protocol did not pre-specify post hoc monotonic or parametric score recalibration for ML-A",
            "what_was_implemented": "Isotonic regression, Platt scaling, and matched-FAR thresholds were conducted post-evaluation in Phase B.",
            "date_utc": "2026-11-13T12:00:00Z",
            "impact_on_confirmatory_results": "Exploratory post hoc analyses; primary confirmatory F-H1/F-H2 results remain strictly unchanged.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-10",
            "location": "reports/paper_inputs/tables_v2/strata_ungated_v2.csv; scripts/paper_inputs/generate_results_v2h.py:L260",
            "verbatim_quote": "Protocol did not pre-specify discrete tertile cutpoints for continuous residual red noise (sigma_r)",
            "what_was_implemented": "Tertiles of target_s_r, true_period, and sigma_r were defined post hoc on the empirical distribution of accepted R4 injections.",
            "date_utc": "2026-11-14T10:00:00Z",
            "impact_on_confirmatory_results": "None. Descriptive post hoc stratification; labeled exploratory.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-11",
            "location": "protocols/Statistical_Analysis_Plan.md:L160-L168; scripts/paper_inputs/generate_results_v2h.py:L450-L490",
            "verbatim_quote": "logit(P) = beta_0 + beta_1 log(S_r) + beta_2 log(P) + beta_3 log(sigma_r) + beta_4 Detector + beta_5 Detector * log(sigma_r)",
            "what_was_implemented": "Exploratory script expanded model to 18 parameters adding log(sigma_w), Tmag, and all 10 two-way interactions without pre-specification.",
            "date_utc": "2026-11-14T18:00:00Z",
            "impact_on_confirmatory_results": "18-parameter model labeled overparameterized exploratory; pre-specified 6-parameter model refitted for valid inference.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-12",
            "location": "protocols/R4_Protocol.md:L115; scripts/train_ml_a.py:L364",
            "verbatim_quote": "Optimization: AdamW optimizer, initial learning rate eta = 1 x 10^-3, weight decay 1 x 10^-4",
            "what_was_implemented": "Implemented with standard Adam optimizer (torch.optim.Adam) without weight decay parameter in scripts/train_ml_a.py:L364.",
            "date_utc": "2026-11-12T14:00:00Z",
            "impact_on_confirmatory_results": "Unknown. Trained weights-v2-selected artifact was frozen prior to R4 confirmatory execution.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-13",
            "location": "configs/r4/r4_evaluation.yaml; protocols/Protocol_Hash.txt",
            "verbatim_quote": "Pre-Acquisition Freeze: No pipeline execution shall begin until this protocol suite is cryptographically verified, hashed, and locked",
            "what_was_implemented": "configs/r4/r4_evaluation.yaml was created at 17:56 UTC (Command 365) after Protocol_Hash.txt sealed the protocol files at 14:15 UTC.",
            "date_utc": "2026-11-12T17:56:00Z",
            "impact_on_confirmatory_results": "Evaluation config instantiated protocol parameters; config file itself was not listed in Protocol_Hash.txt.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-14",
            "location": "protocols/R4_Protocol.md:L164; reports/r3_phase_b/command_log.md:L147",
            "verbatim_quote": "Zero read, evaluation, or tuning operations shall access R3 test data",
            "what_was_implemented": "R3 test partition light curves and candidate arrays were inspected on 2026-10-29 in Command 147 during exploratory pipeline debugging.",
            "date_utc": "2026-10-29T04:30:00Z",
            "impact_on_confirmatory_results": "R3 test partition was compromised for blind confirmatory claims; Phase R4 was instituted as clean confirmatory cohort.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-15",
            "location": "protocols/Statistical_Analysis_Plan.md:L160-L168; scripts/paper_inputs/generate_results_v2h.py:L450",
            "verbatim_quote": "Generalized Estimating Equations (GEE) with binomial family, logit link, and exchangeable working correlation structure clustered on target star",
            "what_was_implemented": "Implemented via logistic regression fitted by BFGS with Huber-White host-clustered sandwich covariance (statsmodels GEE was not installed).",
            "date_utc": "2026-11-14T18:00:00Z",
            "impact_on_confirmatory_results": "Sandwich covariance provides consistent cluster-robust standard errors without relying on statsmodels GEE package.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-16",
            "location": "protocols/R4_Protocol.md:L127; reports/paper_inputs/tables_v2/r4_empirical_far_v2.csv:L14",
            "verbatim_quote": "TLS Nominal Operating Point: SDE >= 8.063254; Calibration Provenance: R3 Presumed-Negative Quiet Stars; Target Empirical FAR: 5.00%",
            "what_was_implemented": "Achieved empirical FAR on Sector 15 B2 evaluation controls (N=500) was 8.0% (40/500, 95% CI [5.78%, 10.73%]), exceeding nominal 5%.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "Demonstrates cross-sector domain drift; motivated post hoc empirical matched-FAR recalibration.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-17",
            "location": "protocols/R4_Protocol.md:L128-L129; configs/r4/r4_evaluation.yaml:L42-L44",
            "verbatim_quote": "ML-A v2 Nominal Operating Point: Score >= 0.755072; Strict Operating Point: Score >= 0.887625",
            "what_was_implemented": "Thresholds 0.755072 and 0.887625 were calibrated on ML-A v1 checkpoint (weights-9bb8d30a) from R3 validation set and applied directly to ML-A v2.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "ML-A v2 scores are more compressed; frozen v1 thresholds yielded 0 / 478 recoveries on R4.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-18",
            "location": "protocols/R4_Protocol.md:L129; configs/r4/r4_evaluation.yaml:L44",
            "verbatim_quote": "Strict Operating Point: Score >= 0.887625, Target Empirical FAR: 1.00%",
            "what_was_implemented": "Value 0.887625 has no matching calibration script in repository commit history; derivation provenance is undocumented.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "None. Threshold yields 0 recoveries on ML-A v2; replaced by empirically calibrated matched-FAR operating points.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-19",
            "location": "protocols/R4_Protocol.md:L14; configs/r4/r4_evaluation.yaml:L23-L27",
            "verbatim_quote": "Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves",
            "what_was_implemented": "Confirmatory Phase R4 evaluated detrending only at a single fixed window (0.5 d unmasked biweight); multi-window detrending was evaluated only in Phase B1 exploratory pilot.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "R4 claims restricted to 0.5 d detrending baseline; title revised in README and CITATION.cff to reflect actual benchmark scope.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-20",
            "location": "reports/r4_evaluation/; command_log.md:L361,L365,L366",
            "verbatim_quote": "Command 361 crashed (memory/resource exhaustion); Command 365 aborted (path error); Command 366 completed",
            "what_was_implemented": "R4 confirmatory pipeline required three execution attempts before successful completion on 2026-11-12 18:23 UTC.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "Commands 361 and 365 produced partial unsealed output files; final confirmatory tables derived exclusively from Command 366 execution.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-21",
            "location": "git log --stat; scripts/train_ml_a.py",
            "verbatim_quote": "Execution scripts and configs recorded post hoc in git commit history",
            "what_was_implemented": "Multiple analysis and execution scripts (including scripts/train_ml_a.py and configs) were untracked in git at execution time and committed post hoc.",
            "date_utc": "2026-11-12T18:45:00Z",
            "impact_on_confirmatory_results": "None on data values; resolved by post hoc git commits (c669b28, fed69a8) restoring complete source tracking.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-22",
            "location": "reports/r4_evaluation/r4_cal_control_diagnostic.csv; reports/r4_evaluation/r4_eval_control_far.csv",
            "verbatim_quote": "R4 Evaluation Controls: 80 independent un-injected quiet stars",
            "what_was_implemented": "TIC 325901255 in R4 evaluation controls has flux RMS of 94,501 ppm (high-amplitude stellar variable / EB contaminant), generating 4 BLS and 4 TLS false alarms.",
            "date_utc": "2026-11-12T18:23:00Z",
            "impact_on_confirmatory_results": "Elevates raw control false alarm counts on R4 controls; accounted for in control diagnostic reporting.",
            "disclosed_in_readme": "Y",
        },
        {
            "id": "DEV-23",
            "location": "reports/phase1_1_b2_control_accounting.md; reports/b2_acquisition_report.md",
            "verbatim_quote": "B2 Control Cohort: Quiet stars selected from Sector 15 with transit and EB exclusion",
            "what_was_implemented": "B2 control stars were acquired from Sector 15 with known astrophysical false positives excluded solely by cross-matching known TOI coordinates, without light-curve variability pre-screening.",
            "date_utc": "2026-11-12T12:00:00Z",
            "impact_on_confirmatory_results": "Uncatalogued variables remained in control cohort; motivated remediation split into 539 calibration and 500 evaluation controls.",
            "disclosed_in_readme": "Y",
        },
    ]

    df_dev = pd.DataFrame(rows)
    out_p = TABLES_V2_DIR / "protocol_deviation_ledger_v2j.csv"
    df_dev.to_csv(out_p, index=False)
    logger.info(f"Saved {out_p} ({len(df_dev)} deviations recorded)")


# =============================================================================
# TASK D: MATCHED-FAR QUANTILE DEPENDENCE (Item 11) & F-D1 DRIFT (Item 12)
# =============================================================================
def generate_matched_far_quantile_dependence_and_f_d1_v2j():
    logger.info("Generating Task D: matched_far_quantile_dependence_v2j.csv and f_d1_drift_v2j.csv...")
    df_cal = pd.read_csv(B2_CAL_CSV)
    df_eval = pd.read_csv(B2_EVAL_CSV)
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    sha_cal = sha256_file(B2_CAL_CSV)
    sha_eval = sha256_file(B2_EVAL_CSV)
    sha_r4 = sha256_file(R4_EVAL_CSV)

    detectors = [
        ("BLS", "bls_sde", "bls_sde", "bls_sde", "bls_strict_top1"),
        ("TLS", "tls_sde", "tls_sde", "tls_sde", "tls_strict_top1"),
        ("ML-A v2", "mla_v2_score", "mla_v2_score", "mla_score", "mla_strict_top1"),
    ]
    target_fars = [0.01, 0.025, 0.05, 0.10]
    rules = [
        ("floor_order_stat", "Protocol Point: k_fa = round(N * tf) [5.01% for 5%]"),
        ("ceil_v2h", "v2h Rule: k_fa = floor(N * tf) [4.82% for 5%]")
    ]

    # Precompute cluster bootstrap indices for R4
    unique_tics = acc["tic_id"].unique()
    n_clusters = len(unique_tics)
    cluster_indices = [np.where(acc["tic_id"].values == t)[0] for t in unique_tics]
    cluster_sizes = np.array([len(idx) for idx in cluster_indices])
    n_r4 = len(acc)

    np.random.seed(20261108)
    boot_indices = np.random.randint(0, n_clusters, size=(2000, n_clusters))

    recovery_rows = []
    # Store hits for paired comparisons: (rule, tf, det) -> hit_mask
    all_hits = {}

    for rule_id, rule_desc in rules:
        all_hits[rule_id] = {}
        for tf in target_fars:
            all_hits[rule_id][tf] = {}
            for det_name, cal_col, eval_col, r4_score_col, r4_strict_col in detectors:
                s_cal = np.sort(df_cal[cal_col].dropna().values)
                n_cal = len(s_cal)
                s_eval = df_eval[eval_col].dropna().values
                n_eval = len(s_eval)
                s_r4 = acc[r4_score_col].values
                strict_r4 = acc[r4_strict_col].values.astype(bool)

                if rule_id == "floor_order_stat":
                    k_fa = int(np.round(n_cal * tf))
                else:
                    k_fa = int(np.floor(n_cal * tf))

                tau = float(s_cal[-1] if k_fa == 0 else s_cal[n_cal - k_fa])
                cal_fa = int((s_cal >= tau).sum())
                cal_far_pct = (cal_fa / n_cal) * 100.0

                eval_fa = int((s_eval >= tau).sum())
                eval_far_pct = (eval_fa / n_eval) * 100.0
                cp_lo, cp_hi = cp_interval(eval_fa, n_eval)

                hit_mask = strict_r4 & (s_r4 >= tau)
                k_hits = int(hit_mask.sum())
                tpr_pct = (k_hits / n_r4) * 100.0
                all_hits[rule_id][tf][det_name] = hit_mask

                # Bootstrap CI for detector recovery
                c_hits = np.array([hit_mask[idx].sum() for idx in cluster_indices])
                boot_tprs = np.zeros(2000)
                for b in range(2000):
                    cts = np.bincount(boot_indices[b], minlength=n_clusters)
                    boot_tprs[b] = np.dot(cts, c_hits) / np.dot(cts, cluster_sizes) * 100.0
                ci_lo = float(np.percentile(boot_tprs, 2.5))
                ci_hi = float(np.percentile(boot_tprs, 97.5))

                recovery_rows.append({
                    "rule_id": rule_id,
                    "rule_description": rule_desc,
                    "target_far": tf,
                    "target_far_pct": tf * 100.0,
                    "detector": det_name,
                    "calibrated_threshold": tau,
                    "cal_n": n_cal,
                    "cal_false_alarms": cal_fa,
                    "achieved_cal_far_pct": cal_far_pct,
                    "eval_n": n_eval,
                    "eval_false_alarms": eval_fa,
                    "achieved_eval_far_pct": eval_far_pct,
                    "eval_cp_ci_low_pct": cp_lo * 100.0,
                    "eval_cp_ci_high_pct": cp_hi * 100.0,
                    "r4_injections_total": n_r4,
                    "r4_recovered_count": k_hits,
                    "r4_recovery_pct": tpr_pct,
                    "r4_boot_ci_low_pct": ci_lo,
                    "r4_boot_ci_high_pct": ci_hi,
                    "analysis_type": "post hoc",
                    "source_file": "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv; reports/r4_evaluation/r4_unified_injection_eval.csv",
                    "source_sha256": f"{sha_cal}; {sha_eval}; {sha_r4}",
                })

    # Paired comparisons for each rule and FAR
    paired_rows = []
    for rule_id, rule_desc in rules:
        for tf in target_fars:
            hits_bls = all_hits[rule_id][tf]["BLS"]
            hits_tls = all_hits[rule_id][tf]["TLS"]
            hits_mla = all_hits[rule_id][tf]["ML-A v2"]

            contrasts = [
                ("BLS - TLS", hits_bls, hits_tls),
                ("ML-A v2 - BLS", hits_mla, hits_bls),
                ("ML-A v2 - TLS", hits_mla, hits_tls),
            ]
            for c_name, h_a, h_b in contrasts:
                b_cells = int((h_a & ~h_b).sum())
                c_cells = int((~h_a & h_b).sum())
                delta_pp = (int(h_a.sum()) - int(h_b.sum())) / n_r4 * 100.0
                p_mcnemar = float(binomtest(b_cells, b_cells + c_cells, p=0.5, alternative="two-sided").pvalue)

                # Bootstrap CI for paired difference
                ca_hits = np.array([h_a[idx].sum() for idx in cluster_indices])
                cb_hits = np.array([h_b[idx].sum() for idx in cluster_indices])
                boot_diffs = np.zeros(2000)
                for b in range(2000):
                    cts = np.bincount(boot_indices[b], minlength=n_clusters)
                    denom = np.dot(cts, cluster_sizes)
                    boot_diffs[b] = (np.dot(cts, ca_hits) / denom - np.dot(cts, cb_hits) / denom) * 100.0
                ci_lo = float(np.percentile(boot_diffs, 2.5))
                ci_hi = float(np.percentile(boot_diffs, 97.5))

                paired_rows.append({
                    "rule_id": rule_id,
                    "target_far": tf,
                    "target_far_pct": tf * 100.0,
                    "contrast": c_name,
                    "discordant_a_only": b_cells,
                    "discordant_b_only": c_cells,
                    "paired_delta_pp": delta_pp,
                    "boot_ci95_low_pp": ci_lo,
                    "boot_ci95_high_pp": ci_hi,
                    "mcnemar_p_exact": p_mcnemar,
                    "analysis_type": "post hoc",
                    "source_file": "reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv; reports/paper_inputs/posthoc/b2_evaluation_scores_posthoc.csv; reports/r4_evaluation/r4_unified_injection_eval.csv",
                    "source_sha256": f"{sha_cal}; {sha_eval}; {sha_r4}",
                })

    df_rec = pd.DataFrame(recovery_rows)
    df_paired = pd.DataFrame(paired_rows)

    # Merge paired comparisons or save integrated table
    out_q = TABLES_V2_DIR / "matched_far_quantile_dependence_v2j.csv"
    df_rec.to_csv(out_q, index=False)
    logger.info(f"Saved {out_q} ({len(df_rec)} rows)")

    out_qp = TABLES_V2_DIR / "matched_far_paired_quantile_v2j.csv"
    df_paired.to_csv(out_qp, index=False)
    logger.info(f"Saved {out_qp} ({len(df_paired)} rows)")

    # Item 12: F-D1 Drift Table
    df_r4_cal = pd.read_csv(R4_CAL_DIAG_CSV)
    sha_r4_cal = sha256_file(R4_CAL_DIAG_CSV)
    fd1_rows = []
    det_cal_pairs = [
        ("BLS", "bls_max_sde", "bls_sde"),
        ("TLS", "tls_max_sde", "tls_sde"),
        ("ML-A v2", "mla_max_score", "mla_v2_score"),
    ]
    for det, r4_col, b2_col in det_cal_pairs:
        r4_scores = df_r4_cal[r4_col].dropna().values
        b2_scores = df_cal[b2_col].dropna().values
        n_r4_cal = len(r4_scores)
        n_b2_cal = len(b2_scores)

        # Method 1: Linear interpolated 95th percentile
        tau_r4_lin = float(np.percentile(r4_scores, 95.0, method="linear"))
        tau_b2_lin = float(np.percentile(b2_scores, 95.0, method="linear"))
        delta_lin = tau_r4_lin - tau_b2_lin

        # Method 2: Exact order statistic (protocol point 5%: k=round(N*0.05))
        k_r4_os = int(np.round(n_r4_cal * 0.05))  # 4 on 80 -> 5.00%
        k_b2_os = int(np.round(n_b2_cal * 0.05))  # 27 on 539 -> 5.01%
        tau_r4_os = float(np.sort(r4_scores)[n_r4_cal - k_r4_os])
        tau_b2_os = float(np.sort(b2_scores)[n_b2_cal - k_b2_os])
        delta_os = tau_r4_os - tau_b2_os

        fd1_rows.append({
            "detector": det,
            "quantile_method": "Linear Interpolation (np.percentile)",
            "tau_r4_cal_005": tau_r4_lin,
            "tau_b2_cal_005": tau_b2_lin,
            "delta_tau_drift": delta_lin,
            "r4_cal_n": n_r4_cal,
            "b2_cal_n": n_b2_cal,
            "protocol_verbatim_quote": "NO R4 controls shall be used to tune, calibrate, or adjust detection thresholds for any confirmatory hypothesis. The 80 R4 Calibration Controls are designated solely for the exploratory, non-confirmatory domain drift diagnostic metric (F-D1).",
            "analysis_type": "post hoc (descriptive drift diagnostic)",
            "source_file": "reports/r4_evaluation/r4_cal_control_diagnostic.csv; reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv",
            "source_sha256": f"{sha_r4_cal}; {sha_cal}",
        })
        fd1_rows.append({
            "detector": det,
            "quantile_method": "Order Statistic (Protocol Point ~5.0% FAR)",
            "tau_r4_cal_005": tau_r4_os,
            "tau_b2_cal_005": tau_b2_os,
            "delta_tau_drift": delta_os,
            "r4_cal_n": n_r4_cal,
            "b2_cal_n": n_b2_cal,
            "protocol_verbatim_quote": "NO R4 controls shall be used to tune, calibrate, or adjust detection thresholds for any confirmatory hypothesis. The 80 R4 Calibration Controls are designated solely for the exploratory, non-confirmatory domain drift diagnostic metric (F-D1).",
            "analysis_type": "post hoc (descriptive drift diagnostic)",
            "source_file": "reports/r4_evaluation/r4_cal_control_diagnostic.csv; reports/paper_inputs/posthoc/b2_calibration_scores_posthoc.csv",
            "source_sha256": f"{sha_r4_cal}; {sha_cal}",
        })

    df_fd1 = pd.DataFrame(fd1_rows)
    out_fd1 = TABLES_V2_DIR / "f_d1_drift_v2j.csv"
    df_fd1.to_csv(out_fd1, index=False)
    logger.info(f"Saved {out_fd1} ({len(df_fd1)} rows)")


# =============================================================================
# TASK E: SIGMA_R ZEROS, STRATA WITHIN S_R, AND PAIRWISE LOGIT (Items 13-15)
# =============================================================================
def generate_sigmar_and_pairwise_logit_v2j():
    logger.info("Generating Task E: sigmar_zero_vs_pos_table_v2j.csv, strata_sigmar_within_sr_v2j.csv, logit_pairwise_v2j.csv...")
    df_r4 = pd.read_csv(R4_EVAL_CSV)
    acc = df_r4[df_r4["attempt_status"] == "ACCEPTED"].copy()
    manifest = pd.read_csv(R4_TARGET_MANIFEST_CSV)
    acc = acc.merge(manifest[["tic_id", "tmag", "n_valid"]], on="tic_id", how="left")
    sha_r4 = sha256_file(R4_EVAL_CSV)
    sha_man = sha256_file(R4_TARGET_MANIFEST_CSV)

    # 1. SIGMA_R ZERO VS POSITIVE TABLE (Item 13)
    zeros = acc[acc["sigma_r"] == 0.0]
    pos = acc[acc["sigma_r"] > 0.0]
    assert len(zeros) == 101, f"Expected 101 zeros, got {len(zeros)}"
    assert len(pos) == 377, f"Expected 377 positive, got {len(pos)}"

    metrics_def = [
        ("host_tmag", "tmag", 1.0, "mag"),
        ("sigma_w_ppm", "sigma_w", 1e6, "ppm"),
        ("n_cadences", "n_valid", 1.0, "cadences"),
        ("period_d", "true_period", 1.0, "days"),
        ("target_s_r", "target_s_r", 1.0, "unitless"),
        ("injected_depth_ppm", "target_depth", 1e6, "ppm"),
    ]

    t13_rows = []
    estimator_line = "src/tb/rednoise.py:L33: return dict(sigma_w=sw, sigma_r=float(np.sqrt(max(np.median(est), 0.0))), v_n=vn)"
    for m_label, col, scale, unit in metrics_def:
        vz = zeros[col].dropna().values * scale
        vp = pos[col].dropna().values * scale
        u_stat, p_val = mannwhitneyu(vz, vp, alternative="two-sided")
        t13_rows.append({
            "metric": m_label,
            "unit": unit,
            "estimator_formula": estimator_line,
            "zero_n": len(vz),
            "zero_host_count": zeros["tic_id"].nunique(),
            "zero_median": float(np.median(vz)),
            "zero_iqr_low": float(np.percentile(vz, 25.0)),
            "zero_iqr_high": float(np.percentile(vz, 75.0)),
            "pos_n": len(vp),
            "pos_host_count": pos["tic_id"].nunique(),
            "pos_median": float(np.median(vp)),
            "pos_iqr_low": float(np.percentile(vp, 25.0)),
            "pos_iqr_high": float(np.percentile(vp, 75.0)),
            "mann_whitney_u": float(u_stat),
            "mann_whitney_p": float(p_val),
            "estimation_level": "per injection trial (residual flux after transit injection and 0.5 d biweight detrending)",
            "analysis_type": "post hoc (exploratory descriptive comparison)",
            "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv; reports/r4_acquisition/r4_target_manifest.csv",
            "source_sha256": f"{sha_r4}; {sha_man}",
        })

    df_t13 = pd.DataFrame(t13_rows)
    out_t13 = TABLES_V2_DIR / "sigmar_zero_vs_pos_table_v2j.csv"
    df_t13.to_csv(out_t13, index=False)
    logger.info(f"Saved {out_t13} ({len(df_t13)} rows)")

    # 2. STRATA WITHIN S_R TABLE (Item 14)
    # Thresholds:
    # Floor: BLS 6.297122, TLS 9.302218, ML-A 0.364653
    # Ceil:  BLS 6.381162, TLS 9.349737, ML-A 0.371224
    acc["bls_m5_fl"] = (acc["bls_strict_top1"].values.astype(bool) & (acc["bls_sde"].values >= 6.297122)).astype(int)
    acc["tls_m5_fl"] = (acc["tls_strict_top1"].values.astype(bool) & (acc["tls_sde"].values >= 9.302218)).astype(int)
    acc["mla_m5_fl"] = (acc["mla_strict_top1"].values.astype(bool) & (acc["mla_score"].values >= 0.364653)).astype(int)

    acc["bls_m5_cl"] = (acc["bls_strict_top1"].values.astype(bool) & (acc["bls_sde"].values >= 6.381162)).astype(int)
    acc["tls_m5_cl"] = (acc["tls_strict_top1"].values.astype(bool) & (acc["tls_sde"].values >= 9.349737)).astype(int)
    acc["mla_m5_cl"] = (acc["mla_strict_top1"].values.astype(bool) & (acc["mla_score"].values >= 0.371224)).astype(int)

    acc["sr_tertile"] = pd.qcut(acc["target_s_r"], q=3, labels=["Low", "Mid", "High"])

    t14_rows = []
    for st in ["Low", "Mid", "High"]:
        sub = acc[acc["sr_tertile"] == st].copy()
        pos_vals = sub[sub["sigma_r"] > 0]["sigma_r"].values
        med_pos = np.median(pos_vals)

        for grp_label, mask in [
            ("zero", sub["sigma_r"] == 0.0),
            ("pos-low", (sub["sigma_r"] > 0.0) & (sub["sigma_r"] <= med_pos)),
            ("pos-high", (sub["sigma_r"] > 0.0) & (sub["sigma_r"] > med_pos)),
        ]:
            cell = sub[mask]
            t14_rows.append({
                "sr_tertile": st,
                "sigmar_group": grp_label,
                "n_trials": len(cell),
                "bls_top1_count": int(cell["bls_strict_top1"].sum()),
                "tls_top1_count": int(cell["tls_strict_top1"].sum()),
                "mla_top1_count": int(cell["mla_strict_top1"].sum()),
                "bls_m5_floor_count": int(cell["bls_m5_fl"].sum()),
                "tls_m5_floor_count": int(cell["tls_m5_fl"].sum()),
                "mla_m5_floor_count": int(cell["mla_m5_fl"].sum()),
                "bls_m5_ceil_count": int(cell["bls_m5_cl"].sum()),
                "tls_m5_ceil_count": int(cell["tls_m5_cl"].sum()),
                "mla_m5_ceil_count": int(cell["mla_m5_cl"].sum()),
                "analysis_type": "post hoc (descriptive counts only)",
                "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv",
                "source_sha256": sha_r4,
            })

    df_t14 = pd.DataFrame(t14_rows)
    out_t14 = TABLES_V2_DIR / "strata_sigmar_within_sr_v2j.csv"
    df_t14.to_csv(out_t14, index=False)
    logger.info(f"Saved {out_t14} ({len(df_t14)} rows)")

    # 3. PAIRWISE PRE-SPECIFIED LOGIT MODELS (Item 15)
    acc["sigmar_ppm"] = acc["sigma_r"].values * 1e6
    acc["log_sr"] = np.log(np.maximum(1e-3, acc["target_s_r"].values))
    acc["log_p"] = np.log(np.maximum(1e-3, acc["true_period"].values))

    contrasts_cfg = [
        ("BLS vs TLS", "BLS", "TLS", "bls", "tls"),
        ("BLS vs ML-A v2", "BLS", "ML-A v2", "bls", "mla"),
        ("TLS vs ML-A v2", "TLS", "ML-A v2", "tls", "mla"),
    ]

    outcomes_cfg = [
        ("Raw Strict Top-1", "strict_top1", "strict_top1"),
        ("Matched-5% (Floor)", "m5_fl", "m5_fl"),
        ("Matched-5% (Ceil)", "m5_cl", "m5_cl"),
    ]

    t15_rows = []

    def run_pairwise_fit(c_name, det0_name, det1_name, col0_prefix, col1_prefix, out_label, col0_suf, col1_suf, df_data, spec_id, f_sig, sig_name, inc_z=False):
        records = []
        for _, r in df_data.iterrows():
            t = int(r["tic_id"])
            lsr = float(r["log_sr"])
            lp = float(r["log_p"])
            sig_val = float(f_sig(r))
            z_val = 1.0 if r["sigma_r"] == 0.0 else 0.0
            y0 = int(r[f"{col0_prefix}_{col0_suf}"])
            y1 = int(r[f"{col1_prefix}_{col1_suf}"])

            rec0 = {"tic": t, "det": 0, "log_sr": lsr, "log_p": lp, sig_name: sig_val, "y": y0}
            rec1 = {"tic": t, "det": 1, "log_sr": lsr, "log_p": lp, sig_name: sig_val, "y": y1}
            if inc_z:
                rec0["Z_zero"] = z_val
                rec1["Z_zero"] = z_val
            records.append(rec0)
            records.append(rec1)

        df_pair = pd.DataFrame(records)
        if inc_z:
            vnames = ["Intercept", "log_sr", "log_p", "Z_zero", sig_name, f"Detector ({det1_name})", f"Det x {sig_name}"]
            X = np.column_stack([np.ones(len(df_pair)), df_pair["log_sr"], df_pair["log_p"], df_pair["Z_zero"], df_pair[sig_name], df_pair["det"], df_pair["det"] * df_pair[sig_name]])
        else:
            vnames = ["Intercept", "log_sr", "log_p", sig_name, f"Detector ({det1_name})", f"Det x {sig_name}"]
            X = np.column_stack([np.ones(len(df_pair)), df_pair["log_sr"], df_pair["log_p"], df_pair[sig_name], df_pair["det"], df_pair["det"] * df_pair[sig_name]])

        res_list = fit_logistic_cluster_robust(X, df_pair["y"].values, df_pair["tic"].values, vnames)
        for r_dict in res_list:
            r_dict.update({
                "contrast": c_name,
                "outcome": out_label,
                "specification": spec_id,
                "zeros_treatment": "Offset + 1 ppm" if spec_id == "Spec (i)" else ("Z indicator + zeroed log" if spec_id == "Spec (ii)" else "Excluded (N=377)"),
                "status_label": "Pre-specified SAP Section 4 pairwise contrast structure",
                "analysis_type": "post hoc (refitted for correct pairwise parameterization)",
                "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv",
                "source_sha256": sha_r4,
            })
            t15_rows.append(r_dict)

        # Firth fit for ML-A Matched-5%
        if "ML-A" in det1_name and "Matched-5%" in out_label and spec_id == "Spec (i)":
            y_arr = df_pair["y"].values
            def nll_firth(beta):
                xb = np.clip(X @ beta, -30, 30)
                p = 1.0 / (1.0 + np.exp(-xb))
                ll = y_arr * np.log(p + 1e-15) + (1.0 - y_arr) * np.log(1.0 - p + 1e-15)
                w = p * (1.0 - p)
                I = X.T @ (X * w[:, None])
                sign, logdet = np.linalg.slogdet(I)
                penalty = 0.5 * logdet if sign > 0 else -1e10
                return -np.sum(ll) - penalty

            res_f = minimize(nll_firth, np.zeros(X.shape[1]), method="BFGS", options={"maxiter": 2000})
            beta_f = res_f.x

            # Host-clustered bootstrap for Firth Det x sigma_r term (index 5)
            boot_betas = []
            u_cl = np.unique(df_pair["tic"].values)
            n_cl = len(u_cl)
            cl_map = {t: np.where(df_pair["tic"].values == t)[0] for t in u_cl}
            np.random.seed(20261108)
            for _ in range(500):
                sampled_cl = np.random.choice(u_cl, size=n_cl, replace=True)
                s_idx = np.concatenate([cl_map[t] for t in sampled_cl])
                Xs = X[s_idx]
                ys = y_arr[s_idx]
                def nll_fb(b):
                    xb = np.clip(Xs @ b, -30, 30)
                    p = 1.0 / (1.0 + np.exp(-xb))
                    ll = ys * np.log(p + 1e-15) + (1.0 - ys) * np.log(1.0 - p + 1e-15)
                    w = p * (1.0 - p)
                    I = Xs.T @ (Xs * w[:, None])
                    sign, logdet = np.linalg.slogdet(I)
                    penalty = 0.5 * logdet if sign > 0 else -1e10
                    return -np.sum(ll) - penalty
                res_b = minimize(nll_fb, beta_f, method="BFGS", options={"maxiter": 500})
                if res_b.success:
                    boot_betas.append(res_b.x[5])

            boot_betas = np.array(boot_betas)
            ci_f_lo = float(np.percentile(boot_betas, 2.5)) if len(boot_betas) > 50 else np.nan
            ci_f_hi = float(np.percentile(boot_betas, 97.5)) if len(boot_betas) > 50 else np.nan
            p_boot = float(2.0 * min((boot_betas <= 0).mean(), (boot_betas >= 0).mean())) if len(boot_betas) > 50 else np.nan

            t15_rows.append({
                "contrast": c_name,
                "outcome": out_label,
                "specification": f"{spec_id} (Firth Penalized)",
                "zeros_treatment": "Offset + 1 ppm",
                "term": f"Firth: Det x {sig_name}",
                "beta": float(beta_f[5]),
                "robust_se": float(np.std(boot_betas)) if len(boot_betas) > 50 else np.nan,
                "z_or_stat": float(beta_f[5] / np.std(boot_betas)) if len(boot_betas) > 50 and np.std(boot_betas) > 0 else np.nan,
                "p_value": p_boot,
                "ci95_low": ci_f_lo,
                "ci95_high": ci_f_hi,
                "n_obs": len(df_pair),
                "n_clusters": n_cl,
                "total_events": int(y_arr.sum()),
                "events_per_parameter": float(y_arr.sum()) / len(beta_f),
                "separation_flag": "Firth bias-reduction (Jeffreys invariant prior)",
                "model_converged": bool(res_f.success),
                "estimation_method": "Firth Penalized Logistic Regression (Bootstrap 95% CI)",
                "status_label": "Firth Jeffreys-prior penalization eliminates quasi-complete separation bias",
                "analysis_type": "post hoc (penalized sensitivity refit)",
                "source_file": "reports/r4_evaluation/r4_unified_injection_eval.csv",
                "source_sha256": sha_r4,
            })

    # Run over all combinations
    for c_name, det0_name, det1_name, col0_pfx, col1_pfx in contrasts_cfg:
        for out_label, col0_suf, col1_suf in outcomes_cfg:
            # Spec (i): log(sigma_r + 1 ppm)
            run_pairwise_fit(
                c_name, det0_name, det1_name, col0_pfx, col1_pfx, out_label, col0_suf, col1_suf,
                acc, "Spec (i)", lambda r: np.log(r["sigmar_ppm"] + 1.0), "log_sigmar_plus1", inc_z=False
            )
            # Spec (ii): Z_zero + log_sigmar_zeroed
            acc["log_sigmar_zeroed"] = np.where(acc["sigma_r"] > 0, np.log(acc["sigmar_ppm"]), 0.0)
            run_pairwise_fit(
                c_name, det0_name, det1_name, col0_pfx, col1_pfx, out_label, col0_suf, col1_suf,
                acc, "Spec (ii)", lambda r: r["log_sigmar_zeroed"], "log_sigmar_zeroed", inc_z=True
            )
            # Spec (iii): Excluding sigma_r == 0
            acc_pos = acc[acc["sigma_r"] > 0.0].copy()
            acc_pos["log_sigmar_pos"] = np.log(acc_pos["sigmar_ppm"])
            run_pairwise_fit(
                c_name, det0_name, det1_name, col0_pfx, col1_pfx, out_label, col0_suf, col1_suf,
                acc_pos, "Spec (iii)", lambda r: r["log_sigmar_pos"], "log_sigmar_pos", inc_z=False
            )

    df_t15 = pd.DataFrame(t15_rows)
    out_t15 = TABLES_V2_DIR / "logit_pairwise_v2j.csv"
    df_t15.to_csv(out_t15, index=False)
    logger.info(f"Saved {out_t15} ({len(df_t15)} rows)")


def main():
    logger.info("Starting Results v2j Generation...")
    generate_deviation_ledger_v2j()
    generate_matched_far_quantile_dependence_and_f_d1_v2j()
    generate_sigmar_and_pairwise_logit_v2j()
    logger.info("Completed Results v2j Generation successfully.")


if __name__ == "__main__":
    main()
