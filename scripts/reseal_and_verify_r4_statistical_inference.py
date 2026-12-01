# scripts/reseal_and_verify_r4_statistical_inference.py
"""
Script: scripts/reseal_and_verify_r4_statistical_inference.py
Purpose: Execute Phase R4 Confirmatory Protocol Upgrade to Version 2.2.0:
         1. Verify v1 archival files in protocols/archive_v1/
         2. Verify v2.1 archival files in protocols/archive_v2.1/
         3. Update protocols/Statistical_Analysis_Plan.md to Version 2.2.0:
            - Formulate Host-Clustered Paired Permutation Test as primary inferential test
            - Define exact one-sided superiority permutation p-value (p_perm,sup)
            - Preserve Host-Clustered Ratio-of-Sums Bootstrap 95% CI for effect size estimation
            - Clarify methodological distinction & replacement of uncentered bootstrap tail formula
         4. Update protocols/R4_Protocol.md to Version 2.2.0:
            - Update F-H1 and F-H2 test definitions to Host-Clustered Paired Permutation Test
            - Maintain Holm step-down across Family 1 (m=2)
         5. Update protocols/Metrics_Definitions.md to Version 2.2.0
         6. Compute authoritative SHA-256 hashes of all Version 2.2.0 documents
         7. Author protocols/Protocol_Hash.txt (Version 2.2.0)
         8. Verify all disk hashes against memory
         9. Confirm frozen model checkpoints bit-for-bit
         10. Audit git staging area (must be strictly 0 bytes)
"""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTOCOLS = ROOT / "protocols"
ARCHIVE_V1 = PROTOCOLS / "archive_v1"
ARCHIVE_V21 = PROTOCOLS / "archive_v2.1"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def main():
    print("=" * 80)
    print("Phase R4 Confirmatory Protocol Version 2.2.0 Upgrade & Sealing")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # 1. Verify v1 Archival Integrity
    # -------------------------------------------------------------------------
    print("\n[1/7] Verifying v1 Archival Integrity...")
    v1_hashes = {
        "R4_Protocol.v1.md": "f94e1c36ccfe2d5e48b33c25b3e81554a67347a3bd8b401d5b9bfa2093b6b13f",
        "Metrics_Definitions.v1.md": "7262c684a0b8dc846dcad4f381ce4a6c4eedc61eac12c65f1e2e2005f8720b75",
        "Statistical_Analysis_Plan.v1.md": "b55cc6b7b628ee876771c7f2bf97ba16e6e1558607bb938b421fb4620153e1b7",
    }
    for fn, expected_h in v1_hashes.items():
        p = ARCHIVE_V1 / fn
        assert p.exists(), f"Missing v1 archive file: {p}"
        actual_h = compute_sha256(p)
        assert actual_h == expected_h, f"v1 hash mismatch for {fn}: expected {expected_h}, got {actual_h}"
        print(f"  [OK] v1 {fn}: {actual_h}")

    # -------------------------------------------------------------------------
    # 2. Verify v2.1 Archival Integrity
    # -------------------------------------------------------------------------
    print("\n[2/7] Verifying v2.1 Archival Integrity...")
    v21_hashes = {
        "R4_Protocol.v2.1.md": "08d52e75d6845bb1fcbe535ed02050f8c216e0fc67a51756abdf715f8a15be9f",
        "Metrics_Definitions.v2.1.md": "1434727fd71e3102cea075ba8f9620be7b9514455cc3f05c4358a936cf51fb5f",
        "Statistical_Analysis_Plan.v2.1.md": "4e76fbc4603d522f513a3b8373a8bce9535db207862b1259e1a1a8029a381850",
        "Protocol_Hash.v2.1.txt": "f656487dcfe3dfb2dc6c6913e30cd1fafad022c2b19301ebc4a0868e5ff8afab",
    }
    for fn, expected_h in v21_hashes.items():
        p = ARCHIVE_V21 / fn
        assert p.exists(), f"Missing v2.1 archive file: {p}"
        actual_h = compute_sha256(p)
        assert actual_h == expected_h, f"v2.1 hash mismatch for {fn}: expected {expected_h}, got {actual_h}"
        print(f"  [OK] v2.1 {fn}: {actual_h}")

    # -------------------------------------------------------------------------
    # 3. Generate Version 2.2.0 Protocol Documents
    # -------------------------------------------------------------------------
    print("\n[3/7] Generating Version 2.2.0 Protocol Documents...")

    # A. Statistical Analysis Plan (SAP) v2.2.0
    sap_v22_content = r"""# EXOAI-TESS — Phase R4 Confirmatory Statistical Analysis Plan (SAP)

**Document Title:** Phase R4 Confirmatory Statistical Analysis Plan  
**Document Target:** Canonical Statistical Methodology and Inference Procedures for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.2.0 (Statistical Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.1.0: `protocols/archive_v2.1/Statistical_Analysis_Plan.v2.1.md`  
- Version 2.0.0: `protocols/archive_v1/Statistical_Analysis_Plan.v1.md`  

---

## 1. Primary Inference: Host-Clustered Hypothesis Testing & Estimation

### 1.1 Justification of the Cluster Unit
In synthetic injection-recovery benchmarks on real astronomical photometry, multiple synthetic planetary transits are injected into the light curve of each host star (typically 1 to 3 trials per star). Because trials within the same host star share identical:
- High-frequency Gaussian noise amplitude ($\sigma_w$),
- Stellar rotation, spot modulation, and correlated red noise amplitude ($\sigma_r$),
- SPOC momentum dumps, Earth/Moon stray light, and observational data gaps,
they violate the independent and identically distributed (i.i.d.) assumption of standard trial-level tests.

Therefore, the **Host Star TIC ID (`tic`)** is mandated as the sole unit of clustering for all primary statistical inference.

### 1.2 Effect Size & Uncertainty Estimation: Host-Clustered Bootstrap CI
Let the confirmatory cohort contain $M$ unique host stars $\mathcal{U} = \{s_1, s_2, \dots, s_M\}$ with $M \ge 160$.
For host star $s \in \mathcal{U}$:
- $n_s \ge 1$ is the number of accepted injection trials on star $s$.
- $k_{s, D} \in \{0, \dots, n_s\}$ is the number of trials where detector $D$ successfully recovered the transit under strict Top-1 criteria.

Total injection trials: $N = \sum_{s \in \mathcal{U}} n_s$.  
Total recoveries: $K_D = \sum_{s \in \mathcal{U}} k_{s, D}$.  
Unbootstrapped point recall:
$$\hat{R}_D = \frac{\sum_{s \in \mathcal{U}} k_{s, D}}{\sum_{s \in \mathcal{U}} n_s}$$

#### Ratio-of-Sums Cluster Bootstrap Resampling
1. Fix pseudorandom number generator: NumPy `PCG64` via `np.random.default_rng(20261108)`.
2. Fix replicate count: $B = 2,000$.
3. For replicate $b = 1, \dots, B$:
   - Draw $M$ host stars uniformly with replacement from $\mathcal{U}$:
     $$\mathcal{S}^{(b)} = (s_{(1)}^{(b)}, \dots, s_{(M)}^{(b)})$$
   - Aggregate total detections and total trials across all resampled clusters:
     $$K_D^{(b)} = \sum_{j=1}^M k_{s_{(j)}^{(b)}, D}, \quad N^{(b)} = \sum_{j=1}^M n_{s_{(j)}^{(b)}}$$
   - Compute replicate-level recall via the ratio-of-sums:
     $$\hat{R}_D^{(b)} = \frac{K_D^{(b)}}{N^{(b)}}$$
   - Compute paired difference:
     $$\Delta \text{Recall}^{(b)}(A - B) = \hat{R}_A^{(b)} - \hat{R}_B^{(b)}$$

#### Two-Sided 95% Percentile Bootstrap Confidence Interval
Sort the $B = 2,000$ resampled paired differences in ascending order: $\Delta_{(1)} \le \Delta_{(2)} \le \dots \le \Delta_{(B)}$.
$$\text{CI}_{95} = \left[ \Delta_{(\lfloor B \cdot 0.025 \rfloor)}, \; \Delta_{(\lceil B \cdot 0.975 \rceil)} \right] = [\Delta_{(50)}, \; \Delta_{(1950)}]$$
Cluster-robust standard error:
$$\text{SE}_{\text{cluster}}(\Delta) = \sqrt{\frac{1}{B - 1} \sum_{b=1}^B \left( \Delta^{(b)} - \bar{\Delta}^* \right)^2}$$

---

### 1.3 Primary Inferential Hypothesis Test: Host-Clustered Paired Permutation Test

For formal null-hypothesis testing of the primary confirmatory superiority claims (F-H1: ML-A v2 vs. BLS; F-H2: ML-A v2 vs. TLS), the primary test is the **Host-Clustered Paired Permutation Test (Sign-Flip Randomization Test)**.

#### Formal Hypotheses
$$\mathcal{H}_0: \Delta \le 0 \quad \text{vs.} \quad \mathcal{H}_1: \Delta > 0$$
where $\Delta = R_{\text{ML-A v2}} - R_{\text{Baseline}}$.

#### Sharp Null Hypothesis of Detector Exchangeability
Under the sharp null hypothesis of detector equivalence on host star $i$:
$$\mathcal{H}_{0, \text{sharp}}: \quad (Y_{i1}^{(\text{ML-A})}, \dots, Y_{in_i}^{(\text{ML-A})}) \stackrel{d}{=} (Y_{i1}^{(\text{Base})}, \dots, Y_{in_i}^{(\text{Base})}) \quad \forall i \in \{1, \dots, M\}$$
Because detector evaluations are paired on the identical synthetic injections within each host star, under $\mathcal{H}_{0, \text{sharp}}$ the detector labels are exchangeable across all trials within that star.

#### Test Statistic
The test statistic is the observed difference in cohort recall:
$$T_{\text{obs}} = \hat{\Delta}_{\text{obs}} = \frac{1}{N} \sum_{i=1}^M D_i$$
where $D_i = k_{i, \text{ML-A}} - k_{i, \text{Base}} = \sum_{j=1}^{n_i} (Y_{ij}^{(\text{ML-A})} - Y_{ij}^{(\text{Base})})$ is the cluster-level net difference in recoveries for host star $i$.

#### Cluster Randomization Distribution
Swapping detector labels for host star $i$ negates the cluster difference: $D_i \mapsto -D_i$.
Under $\mathcal{H}_0$, the cluster signs $S_i \in \{-1, +1\}$ are independent Rademacher random variables with:
$$\mathbb{P}(S_i = +1) = \mathbb{P}(S_i = -1) = \frac{1}{2}$$
For permutation $p = 1, \dots, P_{\text{perm}}$ (with $P_{\text{perm}} = 10,000$, PRNG seed `20261108` via NumPy `PCG64`):
1. Sample independent sign vector $\mathbf{S}^{(p)} = (S_1^{(p)}, \dots, S_M^{(p)})$.
2. Compute permuted test statistic:
   $$T^{(p)} = \frac{1}{N} \sum_{i=1}^M S_i^{(p)} D_i$$

#### One-Sided Permutation $p$-Value for Superiority
Under $\mathcal{H}_1: \Delta > 0$, evidence against $\mathcal{H}_0$ corresponds to large positive values of $T_{\text{obs}}$.
The exact finite-sample Monte Carlo one-sided $p$-value for superiority is:
$$p_{\text{perm, sup}} = \frac{1 + \sum_{p=1}^{P_{\text{perm}}} \mathbb{I}\left( T^{(p)} \ge T_{\text{obs}} \right)}{P_{\text{perm}} + 1}$$
where the $+1$ in numerator and denominator incorporates the observed sample into the permutation distribution (Lehmann & Romano 2005; Davison & Hinkley 1997), guaranteeing strict finite-sample validity:
$$\mathbb{P}_{\mathcal{H}_0}(p_{\text{perm, sup}} \le \alpha) \le \alpha \quad \forall \alpha \in [0, 1]$$

#### Complementary Deficit & Two-Sided $p$-Values
For symmetry and descriptive completeness:
$$p_{\text{perm, def}} = \frac{1 + \sum_{p=1}^{P_{\text{perm}}} \mathbb{I}\left( T^{(p)} \le T_{\text{obs}} \right)}{P_{\text{perm}} + 1}$$
$$p_{\text{perm, 2-sided}} = \min\left(1.0, \; 2 \min(p_{\text{perm, sup}}, p_{\text{perm, def}})\right)$$

---

### 1.4 Methodological Distinction & Replacement of Flawed Bootstrap Tail Formula

In Version 2.1.0 and exploratory Sector 15 reporting, an empirical tail counter was utilized:
$$p_{\text{boot, sup}} = \frac{1 + \sum_{b=1}^B \mathbb{I}(\Delta^{*(b)} \le 0)}{B + 1} \quad \text{[SUPERSEDED & REPLACED]}$$

This formula has been formally audited and found to be **methodologically invalid as a primary null-hypothesis $p$-value** for the following rigorous scientific reasons:
1. **Violation of Null Resampling Principle (Hall & Wilson 1991, Guideline 1):** Hypothesis test resampling must generate data under a distribution obeying $\mathcal{H}_0$. The empirical bootstrap distribution of $\Delta^{*(b)}$ is centered at the sample estimate $\hat{\Delta}_{\text{obs}}$, not at the null boundary $\Delta = 0$.
2. **Confidence Interval Inversion vs. Null Hypothesis Test:** The quantity $\frac{1}{B} \sum \mathbb{I}(\Delta^* \le 0)$ represents the confidence level at which an uncentered percentile bootstrap confidence interval touches zero. While confidence intervals and hypothesis tests are related, the uncentered percentile bootstrap interval has first-order coverage error ($O(n^{-1/2})$) and distorts test size when cluster distributions are skewed or discrete.
3. **Exactness of Permutation Testing:** For paired clustered data where detectors are evaluated on identical injection trials, the host-clustered sign-flip test is an **exact finite-sample test** that conditions on the observed clusters, guarantees exact Type I error control, resamples strictly under $\mathcal{H}_0$, and requires zero parametric or asymptotic normality assumptions.

Accordingly, Version 2.2.0 establishes a strict methodological separation:
- **Primary Hypothesis Testing:** Governed exclusively by the Host-Clustered Paired Permutation Test ($p_{\text{perm, sup}}$).
- **Effect Size & Uncertainty Estimation:** Governed by the Host-Clustered Ratio-of-Sums Bootstrap 95% Confidence Interval ($[\Delta_{(50)}, \Delta_{(1950)}]$).

---

### 1.5 Confirmatory Superiority Decision Rule

Formal confirmatory superiority is declared for hypothesis F-H1 or F-H2 if and only if **BOTH** of the following pre-specified criteria are satisfied:
1. **Inferential Gate:** The one-sided permutation $p$-value satisfies $p_{\text{perm, sup}} \le \alpha_{\text{Holm}}$ under Family 1 multiplicity control.
2. **Estimation Gate:** The lower bound of the two-sided 95% host-clustered bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).

If $p_{\text{perm, sup}} > \alpha_{\text{Holm}}$ or if the 95% bootstrap CI spans zero ($\Delta_{(50)} \le 0 \le \Delta_{(1950)}$), the result is officially classified as **statistically inconclusive** and must NEVER be described as equivalence or non-inferiority.

---

## 2. Hypothesis Testing & Family-Wise Error Rate Control

### 2.1 Pre-Specified Hypothesis Families
To prevent alpha inflation across multiple comparisons, all statistical tests are partitioned into mutually exclusive families with Holm-Bonferroni step-down correction applied strictly within each family:

```
========================================================================================================
Table: Pre-Specified Hypothesis Families and Testing Specifications
========================================================================================================
Family    Hypothesis ID    Comparison            Endpoint         Operating Point    Correction
--------------------------------------------------------------------------------------------------------
Family 1  F-H1 (Primary)   ML-A v2 vs. BLS       Strict Top-1     Nominal FAR 0.05   Holm (m = 2)
          F-H2 (Primary)   ML-A v2 vs. TLS       Strict Top-1     Nominal FAR 0.05   Holm (m = 2)
--------------------------------------------------------------------------------------------------------
Family 2  F-H3 (Secondary) ML-A v2 vs. BLS       Lenient Top-1    Nominal FAR 0.05   Holm (m = 4)
          F-H4 (Secondary) ML-A v2 vs. TLS       Lenient Top-1    Nominal FAR 0.05   Holm (m = 4)
          F-H5 (Secondary) ML-A v2 vs. BLS       Strict Top-1     Nominal FAR 0.01   Holm (m = 4)
          F-H6 (Secondary) ML-A v2 vs. TLS       Strict Top-1     Nominal FAR 0.01   Holm (m = 4)
--------------------------------------------------------------------------------------------------------
Family 3  F-H7 (Matched)   ML-A v2 vs. BLS       Strict Top-1     B2-Matched FAR     Holm (m = 2)
          F-H8 (Matched)   ML-A v2 vs. TLS       Strict Top-1     B2-Matched FAR     Holm (m = 2)
========================================================================================================
```

### 2.2 Holm-Bonferroni Step-Down Procedure
For any family with $m$ hypothesis tests and ordered permutation $p$-values $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$:
1. Index $k = 1$.
2. Compare $p_{(k)}$ against adjusted alpha threshold $\alpha_k = \frac{\alpha}{m - k + 1}$.
3. If $p_{(k)} \le \alpha_k$, reject $\mathcal{H}_{0,(k)}$ and proceed to $k \leftarrow k + 1$.
4. If $p_{(k)} > \alpha_k$, stop testing; do NOT reject $\mathcal{H}_{0,(j)}$ for any $j \ge k$.

For Family 1 ($m = 2, \alpha = 0.05$):
- Rank 1 threshold: $\alpha_1 = 0.05 / 2 = 0.025$.
- Rank 2 threshold: $\alpha_2 = 0.05 / 1 = 0.050$.

---

## 3. Secondary Paired Analysis: Exact McNemar Test

As a complementary non-parametric test of marginal homogeneity on paired injection trials, exact two-sided McNemar tests are reported:
- Discordant pair counts: $b = N(A^+ B^-)$ and $c = N(A^- B^+)$.
- Test statistic: Under the null hypothesis of marginal homogeneity $H_0: p(A^+ B^-) = p(A^- B^+)$, $b \sim \text{Binomial}(b + c, 0.5)$.
- Exact two-sided $p$-value:
  $$p_{\text{McNemar}} = 2 \sum_{i=0}^{\min(b, c)} \binom{b+c}{i} 0.5^{b+c}$$
  (or $p = 1.0$ if $b = c$).

> [!WARNING]
> **Secondary Reporting Directive:** The McNemar test treats each injection trial as conditionally independent. Because trials nested within the same host star share noise backgrounds, the McNemar test is designated strictly as a secondary descriptive test. Primary scientific decisions are governed exclusively by the host-clustered permutation test and cluster bootstrap CI.

---

## 4. Correlated Noise & Detrending Modeling: Logistic GEE

To assess detector sensitivity as a continuous function of stellar and correlated red noise (C4 contribution), a Generalized Estimating Equations (GEE) population-averaged logistic model is fitted:
$$\text{logit}\left(\mathbb{P}(Y_{ij} = 1)\right) = \beta_0 + \beta_1 \log(S_{r, ij}) + \beta_2 \log(P_{ij}) + \beta_3 \log(\sigma_{r, i}) + \beta_4 \text{Detector}_{ij} + \beta_5 \left( \text{Detector}_{ij} \times \log(\sigma_{r, i}) \right)$$
- Clustering variable: Host star TIC ID (`tic`).
- Working correlation structure: Exchangeable.
- Robust variance estimator: Huber-White sandwich estimator.
- Hypotheses tested: Interaction coefficient $\beta_5$ assesses whether the sensitivity gap between ML-A and classical matched filters widens significantly in high red-noise environments.

---

## 5. Strict Scientific Interpretation Rules

1. **Non-Equivalence Mandate:** A failure to reject the null hypothesis ($p > \alpha$) must NEVER be interpreted or reported as proof of equivalence, non-inferiority, or model parity.
2. **Absence of Significance $\ne$ Absence of Overfitting:** A non-significant performance gap between training/validation and confirmatory cohorts cannot be cited as proof of zero overfitting.
3. **Strict Adherence to Denominators:** Denominators for all recovery rates are fixed to the total number of accepted physical injections. Unphysical parameter draws rejected during generation are excluded from the denominator but fully reported in the rejection ledger.
4. **Missing Data & Light Curve Dropouts:** Light curves that fail download or corrupt data transfers must be recorded in the acquisition audit manifest and replaced by pre-specified reserve candidates drawn from the same sector pool prior to injection generation.
"""

    sap_file = PROTOCOLS / "Statistical_Analysis_Plan.md"
    with open(sap_file, "w", encoding="utf-8") as f:
        f.write(sap_v22_content)
    print("  [CREATED] Statistical_Analysis_Plan.md (Version 2.2.0)")

    # B. R4 Protocol v2.2.0
    r4_v22_content = r"""# EXOAI-TESS — Phase R4 Confirmatory Experimental Protocol

**Document Title:** Phase R4 Confirmatory Experimental Protocol  
**Document Target:** Authoritative Confirmatory Benchmark Specification for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Protocol Version:** 2.2.0 (Statistical Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.1.0: `protocols/archive_v2.1/R4_Protocol.v2.1.md`  
- Version 2.0.0: `protocols/archive_v1/R4_Protocol.v1.md`  

---

## 1. Locked Research Identity & Foundational Architecture

### 1.1 Frozen Research Title
*Noise- and Detrending-Dependent Sensitivity of AI Transit Detectors: A Controlled Injection-Recovery Comparison with TLS and BLS on TESS Light Curves.*

### 1.2 Research Question
> *Does a deep convolutional neural network (ML-A), operating downstream of a classical candidate-generation frontend, improve strict transit recovery over classical matched-filtering baselines (BLS, TLS) when evaluated on an identical, quarantined test cohort at pre-calibrated, matched false-alarm rates?*

### 1.3 Core Research Gap (Gap v2.1)
> *A blind-search comparison of classical matched filters (BLS and TLS) and deep learning transit detectors using shared real-noise presumed-negative controls and controlled detrending, evaluated rigorously as a function of stellar and instrumental noise, remains insufficiently characterized in the astronomical literature.*

### 1.4 Five Foundational Scientific Contributions (C1–C5)
1. **C1 — Blind-Search Recovery Comparison:** An apples-to-apples sensitivity evaluation where AI and classical detectors operate as blind periodic transit finders across identical detrended light curves, rather than classifying idealized ground-truth phase folds.
2. **C2 — Controlled Detrending Analysis:** Systematic quantification of transit depth attenuation and recovery sensitivity under oracle-masked versus unmasked moving biweight filters and duration-adaptive filtering.
3. **C3 — Shared Real-Noise Presumed-Negative Null:** Rigorous calibration of decision thresholds and empirical false-alarm rates using identical un-injected quiet stars, preventing optimistic or mismatched false-positive baselines.
4. **C4 — Noise-Conditional Sensitivity:** Empirical mapping of recovery completeness across white-noise ($\sigma_w$), red-noise ($\sigma_r$), and signal-to-noise ($S_r$) regimes using the Pont, Zucker, & Queloz (2006) formulation and star-clustered logistic regression.
5. **C5 — Practical Detector-Selection Guidance:** An evidence-backed operational matrix defining specific observational regimes where deep learning candidate ranking outperforms, complements, or is superseded by classical matched filtering.

> [!IMPORTANT]
> **Scientific Protocol Standard:** This document constitutes a **pre-specified, hashed protocol**. In accordance with scientific research governance, exploratory benchmark results (Sector 14 exploratory, Sector 15 exploratory, and Phase B1 detrending) cannot support confirmatory claims. Phase R4 is the sole confirmatory cohort for this investigation.

---

## 2. Hypothesis Architecture & Formal Confirmatory Definitions

### 2.1 Formal Confirmatory Hypothesis 1 (F-H1): ML-A v2 vs. BLS
- **Substantive Claim:** The deep learning classifier (ML-A v2), operating downstream of a BLS candidate proposal engine, achieves superior strict transit recovery relative to the classical Box Least Squares (BLS) Top-1 baseline on the independent R4 confirmatory cohort at the pre-calibrated nominal False Alarm Rate of 0.05.
- **Statistical Formulations:**
  $$\mathcal{H}_{0,1}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{BLS}) \le 0$$
  $$\mathcal{H}_{1,1}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{BLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{BLS}}$ (percentage points).
- **Primary Hypothesis Test:** Host-Clustered Paired Permutation Test ($P_{\text{perm}} = 10,000$ sign-flip permutations, PRNG seed `20261108`, clustering unit `tic`).
- **Superiority $p$-Value:** Exact finite-sample one-sided permutation $p$-value:
  $$p_{\text{perm, sup}} = \frac{1 + \sum_{p=1}^{P_{\text{perm}}} \mathbb{I}\left( T^{(p)} \ge T_{\text{obs}} \right)}{P_{\text{perm}} + 1}$$
- **Effect Size & Uncertainty Estimation:** 2,000-replicate host-clustered ratio-of-sums bootstrap 95% confidence interval ($B = 2,000$, seed `20261108`, unit `tic`): $\text{CI}_{95} = [\Delta_{(50)}, \Delta_{(1950)}]$.
- **Confirmatory Superiority Criterion:** $\mathcal{H}_{0,1}$ is rejected in favor of $\mathcal{H}_{1,1}$ if and only if $p_{\text{perm, sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Test:** Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.2 Formal Confirmatory Hypothesis 2 (F-H2): ML-A v2 vs. TLS
- **Substantive Claim:** The deep learning classifier (ML-A v2), operating downstream of a BLS candidate proposal engine, achieves superior strict transit recovery relative to the Transit Least Squares (TLS) Top-1 baseline on the independent R4 confirmatory cohort at the pre-calibrated nominal False Alarm Rate of 0.05.
- **Statistical Formulations:**
  $$\mathcal{H}_{0,2}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) \le 0$$
  $$\mathcal{H}_{1,2}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{TLS}}$ (percentage points).
- **Primary Hypothesis Test:** Host-Clustered Paired Permutation Test ($P_{\text{perm}} = 10,000$ sign-flip permutations, PRNG seed `20261108`, clustering unit `tic`).
- **Superiority $p$-Value:** Exact finite-sample one-sided permutation $p$-value:
  $$p_{\text{perm, sup}} = \frac{1 + \sum_{p=1}^{P_{\text{perm}}} \mathbb{I}\left( T^{(p)} \ge T_{\text{obs}} \right)}{P_{\text{perm}} + 1}$$
- **Effect Size & Uncertainty Estimation:** 2,000-replicate host-clustered ratio-of-sums bootstrap 95% confidence interval ($B = 2,000$, seed `20261108`, unit `tic`): $\text{CI}_{95} = [\Delta_{(50)}, \Delta_{(1950)}]$.
- **Confirmatory Superiority Criterion:** $\mathcal{H}_{0,2}$ is rejected in favor of $\mathcal{H}_{1,2}$ if and only if $p_{\text{perm, sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Test:** Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.3 Hypothesis Families & Multiplicity Control
Multiplicity is controlled separately within each pre-specified hypothesis family using the Holm-Bonferroni step-down procedure:

1. **Family 1 (Primary Confirmatory Family — FWER $\alpha = 0.05$):**
   - Members: **F-H1** (ML-A v2 vs. BLS Top-1 @ FAR 0.05) and **F-H2** (ML-A v2 vs. TLS Top-1 @ FAR 0.05).
   - Multiplicity Adjustment: Ordered permutation $p$-values $p_{(1)} \le p_{(2)}$.
     - If $p_{(1)} \le 0.025$ ($\alpha / 2$), reject $\mathcal{H}_{0,(1)}$.
     - If $\mathcal{H}_{0,(1)}$ is rejected, test $p_{(2)} \le 0.05$ ($\alpha / 1$).
     - If $p_{(1)} > 0.025$, neither null hypothesis is rejected.

2. **Family 2 (Secondary / Robustness Family — FWER $\alpha = 0.05$):**
   - Members:
     - **F-H3:** ML-A v2 vs. BLS under Lenient Top-1 period recovery (harmonics $0.5\times, 1.0\times, 2.0\times$) @ nominal FAR 0.05.
     - **F-H4:** ML-A v2 vs. TLS under Lenient Top-1 period recovery (harmonics $0.5\times, 1.0\times, 2.0\times$) @ nominal FAR 0.05.
     - **F-H5:** ML-A v2 vs. BLS under Strict Top-1 period recovery @ nominal FAR 0.01.
     - **F-H6:** ML-A v2 vs. TLS under Strict Top-1 period recovery @ nominal FAR 0.01.
   - Multiplicity Adjustment: 4-step Holm-Bonferroni adjustment with thresholds $\alpha/4 = 0.0125, \alpha/3 = 0.0167, \alpha/2 = 0.025, \alpha = 0.05$.

3. **Family 3 (Empirically FAR-Matched Family — FWER $\alpha = 0.05$):**
   - Members:
     - **F-H7:** ML-A v2 vs. BLS under Strict Top-1 recovery at B2-calibrated FAR-matched threshold (5.01% empirical FAR).
     - **F-H8:** ML-A v2 vs. TLS under Strict Top-1 recovery at B2-calibrated FAR-matched threshold (5.01% empirical FAR).
   - Multiplicity Adjustment: 2-step Holm-Bonferroni adjustment ($\alpha/2 = 0.025, \alpha = 0.05$).

### 2.4 Provenance Audit of Symbolic Labels
The substantive hypotheses, mathematical endpoints, paired permutation tests, and Holm correction logic were originally specified in `reports/phase1_experimental_design.md` (Section 5.1), `protocols/sector15_r4_experimental_protocol.md` (Section 4), and `reports/r3_phase_b/manuscript.md` (Section 1). The literal alphanumeric identifiers **F-H1** and **F-H2** designate Formal Confirmatory Hypothesis 1 and Formal Confirmatory Hypothesis 2 respectively. Their definitions, endpoints, test statistics, and family memberships are 100% recovered from authoritative project records without assumption or alteration.

---

## 3. Frozen Models, Checkpoints, and Operating Points

### 3.1 Neural Network Checkpoints & Verified CFG-12 Configuration
- **Confirmatory Evaluated Model (ML-A v2):**
  - Checkpoint Path: `artifacts/ml_a/weights-v2-selected/artifact.bin`
  - Cryptographic Checksum (SHA-256): `2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2`
  - Architecture: Dual-branch 1D convolutional neural network (Global View: 201 bins; Local View: 61 bins).
  - **Authoritative CFG-12 Training Hyperparameters (Verified from `configs/ml_a_v2/cfg_12.json`):**
    - Loss Formulation: Focal Classification Loss + Pairwise Margin Ranking Loss
    - Focal Loss Parameters: Focusing parameter $\gamma_{\text{focal}} = 2.0$, class-weighting factor $\alpha_{\text{focal}} = 0.25$
    - Pairwise Margin Ranking Loss Weight: $\lambda_{\text{rank}} = 0.5$
    - Ranking Margin: $\text{margin} = 1.0$
    - Optimization: AdamW optimizer, initial learning rate $\eta = 1 \times 10^{-3}$, weight decay $1 \times 10^{-4}$
    - Regularization: Dropout rate $p_{\text{drop}} = 0.20$
    - Training Schedule: 25 epochs, batch size 64, deterministic random seed 42
    - Validation Performance (Epoch 9 Selection): Strict Top-1 recovery $113 / 238$ ($47.48\%$), Top-5 recovery $163 / 238$ ($68.49\%$), candidate classification accuracy $86.55\%$
- **Historical Baseline Model (ML-A v1 — Preserved Pristine):**
  - Checkpoint Path: `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin`
  - Cryptographic Checksum (SHA-256): `efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c`
  - Governance Directive: Preserved strictly read-only; never overwritten, re-evaluated, or deployed for confirmatory evaluation.

### 3.2 Detection Operating Points & Decision Thresholds
The following detection thresholds are frozen prior to R4 evaluation:

| Detector | Operating Point Descriptor | Detection Threshold ($\tau$) | Calibration Provenance | Target Empirical FAR |
| :--- | :--- | :---: | :--- | :---: |
| **BLS** | Nominal Operating Point | $\text{SDE} \ge 6.300237$ | R3 Presumed-Negative Quiet Stars | 5.00% |
| **TLS** | Nominal Operating Point | $\text{SDE} \ge 8.063254$ | R3 Presumed-Negative Quiet Stars | 5.00% |
| **ML-A v2** | Nominal Operating Point | $\text{Score} \ge 0.755072$ | R3 Presumed-Negative Quiet Stars | 5.00% |
| **ML-A v2** | Strict Operating Point | $\text{Score} \ge 0.887625$ | R3 Presumed-Negative Quiet Stars | 1.00% |
| **ML-A v2** | B2-Calibrated Matched Point | $\text{Score} \ge 0.701942$ | Remediation B2 Calibration Controls | 5.01% (Observed) |

---

## 4. Confirmatory Target Cohort & Data Governance

### 4.1 Cohort Architecture & Minimum Sample Size
- **Minimum Confirmatory Host Stars:** $M \ge 160$ independent quiet TESS targets.
- **Minimum Presumed-Negative Controls:** $C \ge 160$ independent un-injected quiet stars.
- **Total R4 Star Targets:** $\ge 320$ stars total.
- **Physical Injections per Star:** 1 to 3 realistic planetary transits per host star (target total injections $N \approx 470$–$480$ trials).
- **Physical Parameter Bounds:**
  - Orbital Period: $1.0 \le P \le 12.0$ days
  - Planet Radius: $1.0 \le R_p \le 4.0 \, R_\oplus$
  - Impact Parameter: $0.0 \le b \le 0.85$
  - Target Depth: $200 \le \delta \le 3000$ ppm

### 4.2 Light Curve Detrending Specification
- **Algorithm:** Robust moving biweight filter via `wotan`.
- **Window Length:** Unmasked $0.5$-day window ($12.0$ hours).
- **Cadence:** Standard TESS SPOC 2-minute cadence ($120$ seconds).
- **Flux Type:** Pre-search Data Conditioning Simple Aperture Photometry (`pdcsap_flux`).
- **Quality Masking:** Hard bitmask filtering removing all quality flags $> 0$ (momentum dumps, Earth/Moon stray light, cosmic ray hits).

### 4.3 Control Cohort Separation Governance
- **Remediated B2 Cohort Isolation:**
  - Calibration Cohort: Exactly 539 controls (500 original + 39 reclassified Sector 15 controls). Used strictly for exploratory calibration.
  - Evaluation Cohort: Exactly 500 untouched controls (461 original + 39 newly acquired replacements). Preserved with zero Sector 15 contamination.
- **R4 Control Cohort Invariants:**
  - Exactly 160 independent un-injected quiet stars acquired concurrently with R4 injection hosts.
  - Split deterministically into 80 R4 Calibration Controls and 80 R4 Evaluation Controls using PRNG seed `20261108`.
  - **NO R4 controls shall be used to tune, calibrate, or adjust detection thresholds for any confirmatory hypothesis.** The B2-calibrated threshold ($0.701942$) and nominal thresholds remain frozen.
  - The 80 R4 Calibration Controls are designated solely for the exploratory, non-confirmatory domain drift diagnostic metric (F-D1).

---

## 5. Execution Pipeline Integrity & Quarantine Directive

### 5.1 Strict Data Quarantine
1. **R3 Test Partition Quarantine:** The 80 stars and 239 injection trials of the Sector 14 R3 test partition remain strictly quarantined. Zero read, evaluation, or tuning operations shall access R3 test data.
2. **R4 Pre-Acquisition Freeze:** No astronomical target search, light curve download, injection generation, or pipeline execution for Phase R4 shall begin until this protocol suite is cryptographically verified, hashed, and locked.
3. **Execution Script Isolation:** R4 execution scripts shall read frozen configuration files directly and shall not contain hard-coded threshold adjustments or heuristic overrides.
"""

    r4_file = PROTOCOLS / "R4_Protocol.md"
    with open(r4_file, "w", encoding="utf-8") as f:
        f.write(r4_v22_content)
    print("  [CREATED] R4_Protocol.md (Version 2.2.0)")

    # C. Metrics Definitions v2.2.0
    metrics_v22_content = r"""# EXOAI-TESS — Phase R4 Confirmatory Metrics & Mathematical Definitions

**Document Title:** Phase R4 Confirmatory Metrics Definitions  
**Document Target:** Canonical Mathematical and Algorithmic Metric Definitions for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.2.0 (Statistical Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.1.0: `protocols/archive_v2.1/Metrics_Definitions.v2.1.md`  
- Version 2.0.0: `protocols/archive_v1/Metrics_Definitions.v1.md`  

---

## 1. Period Recovery Metrics

### 1.1 Strict Period Recovery (Primary Matching Criterion)
A detected period $\hat{P}$ is classified as a strict period match to the true injected orbital period $P_{\text{true}}$ if and only if the fractional period error is strictly less than 1%:
$$\mathcal{M}_{\text{strict}}(\hat{P}, P_{\text{true}}) = \mathbb{I}\left( \frac{|\hat{P} - P_{\text{true}}|}{P_{\text{true}}} < 0.01 \right)$$
Harmonics, sub-harmonics, and aliases are strictly excluded from the positive numerator under strict matching.

### 1.2 Lenient Period Recovery (C.4 Matching Criterion)
A detected period $\hat{P}$ is classified as a lenient period match if it matches the true period or its fundamental octave harmonics ($0.5\times, 1.0\times, 2.0\times$) within 1%:
$$\mathcal{M}_{\text{lenient}}(\hat{P}, P_{\text{true}}) = \mathbb{I}\left( \min_{\lambda \in \{0.5, 1.0, 2.0\}} \frac{|\hat{P} - \lambda P_{\text{true}}|}{\lambda P_{\text{true}}} < 0.01 \right)$$

### 1.3 Phase B 7-Alias Period Recovery
For detailed physical misclassification analysis, the full Phase B 7-alias harmonic set is evaluated:
$$\Lambda_{7} = \left\{ 0.5, 2.0, \frac{1}{3}, 3.0, 1.5, \frac{2}{3}, 1.0 \right\}$$
$$\mathcal{M}_{\text{alias7}}(\hat{P}, P_{\text{true}}) = \mathbb{I}\left( \min_{\lambda \in \Lambda_7} \frac{|\hat{P} - \lambda P_{\text{true}}|}{\lambda P_{\text{true}}} < 0.01 \right)$$

---

## 2. Detection, Ranking, and Candidate Funnel Metrics

### 2.1 Top-1 Gated Recovery Recall
For any detector $D \in \{\text{BLS}, \text{TLS}, \text{ML-A v2}\}$ operating at decision threshold $\tau_\alpha$:
$$y_{i, D}(\tau_\alpha) = \mathbb{I}\left( \mathcal{M}_{\text{strict}}(\hat{P}_{i, D}^{(1)}, P_{i, \text{true}}) = 1 \quad \wedge \quad s_{i, D}^{(1)} \ge \tau_\alpha \right)$$
where $\hat{P}_{i, D}^{(1)}$ and $s_{i, D}^{(1)}$ are the period and detection score of the Rank-1 candidate for trial $i$.

The cohort-level recall point estimate is:
$$\hat{R}_D(\tau_\alpha) = \frac{\sum_{i=1}^{N_{\text{trials}}} y_{i, D}(\tau_\alpha)}{N_{\text{trials}}}$$
where $N_{\text{trials}}$ is the total number of accepted injection trials across all host stars.

### 2.2 Candidate Pool Capture Ceiling (Top-5 Recovery)
For detectors evaluating multi-candidate pools (BLS frontend and ML-A v2):
$$y_{i, \text{pool}}^{(K)} = \mathbb{I}\left( \exists k \in \{1, \dots, K\} : \mathcal{M}_{\text{strict}}(\hat{P}_i^{(k)}, P_{i, \text{true}}) = 1 \right)$$
where $K = 5$. The candidate pool capture rate is:
$$\text{PoolCap}^{(K)} = \frac{\sum_{i=1}^{N_{\text{trials}}} y_{i, \text{pool}}^{(K)}}{N_{\text{trials}}}$$

### 2.3 Three-Stage Forensic Funnel Decomposition
The recovery pipeline for ML-A v2 decomposes into three mutually exclusive failure stages:
1. **Frontend Proposals:** Candidate pool capture rate $\text{PoolCap}^{(5)}$.
2. **Classifier Selection:** Strict Top-1 ranking rate among captured candidates.
3. **Threshold Gating:** Top-1 score passing operating threshold $\tau_\alpha$.

---

## 3. Photometric Noise & Signal Metrics

### 3.1 White Noise ($\sigma_w$)
Robust high-frequency photometric scatter estimated via the median absolute deviation (MAD) of first-order successive flux differences:
$$\sigma_w = \frac{\text{MAD}(f_{t+1} - f_t)}{\sqrt{2}}$$
where $\text{MAD}(x) = 1.4826 \times \text{median}(|x - \text{median}(x)|)$.

### 3.2 Red Noise ($\sigma_r$)
Correlated red noise on the transit duration timescale $\tau_{\text{dur}}$ estimated using the Pont, Zucker, & Queloz (2006) formulation:
$$\sigma_r = \sqrt{\max\left(0, \; \sigma_l^2 - \frac{\sigma_w^2}{n_w}\right)}$$
where $\sigma_l$ is the sample standard deviation of binned flux averages over sliding bins of length $l = \tau_{\text{dur}}$, and $n_w$ is the average number of points per bin.

### 3.3 Noise-Corrected Signal-to-Noise Ratio ($S_r$)
$$S_r = \frac{\delta \sqrt{N_{\text{tr}}}}{\sqrt{\frac{\sigma_w^2}{n_w} + \sigma_r^2}}$$
where $\delta$ is transit depth, $N_{\text{tr}}$ is the number of transits observed, and $n_w$ is the number of points in transit per event.

---

## 4. Empirical False Alarm Rates & Confidence Bounds

### 4.1 Empirical Star-Level False Alarm Rate (FAR)
On an un-injected quiet star control cohort of $C$ stars:
$$\widehat{\text{FAR}}(\tau) = \frac{1}{C} \sum_{c=1}^C \mathbb{I}\left( \max_{k \in \{1, \dots, K\}} s_{c}^{(k)} \ge \tau \right)$$

### 4.2 Clopper-Pearson Exact Confidence Intervals
For $k$ observed detections in $n$ trials, the exact $100(1-\alpha)\%$ binomial confidence interval $[\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}]$ is:
$$\text{CI}_{\text{lo}} = \text{Beta}\left( \frac{\alpha}{2}; \; k, \; n - k + 1 \right)$$
$$\text{CI}_{\text{hi}} = \text{Beta}\left( 1 - \frac{\alpha}{2}; \; k + 1, \; n - k \right)$$
with boundary conventions $\text{CI}_{\text{lo}} = 0$ for $k = 0$ and $\text{CI}_{\text{hi}} = 1$ for $k = n$.
"""

    metrics_file = PROTOCOLS / "Metrics_Definitions.md"
    with open(metrics_file, "w", encoding="utf-8") as f:
        f.write(metrics_v22_content)
    print("  [CREATED] Metrics_Definitions.md (Version 2.2.0)")

    # -------------------------------------------------------------------------
    # 4. Compute Version 2.2.0 SHA-256 Hashes
    # -------------------------------------------------------------------------
    print("\n[4/7] Computing Version 2.2.0 SHA-256 Hashes...")
    r4_v22_hash = compute_sha256(r4_file)
    metrics_v22_hash = compute_sha256(metrics_file)
    sap_v22_hash = compute_sha256(sap_file)

    print(f"  R4_Protocol.md (v2.2.0):            {r4_v22_hash}")
    print(f"  Metrics_Definitions.md (v2.2.0):    {metrics_v22_hash}")
    print(f"  Statistical_Analysis_Plan.md (v2.2): {sap_v22_hash}")

    # -------------------------------------------------------------------------
    # 5. Author Authoritative Protocol_Hash.txt (Version 2.2.0)
    # -------------------------------------------------------------------------
    print("\n[5/7] Authoring protocols/Protocol_Hash.txt (Version 2.2.0)...")
    hash_ledger_content = f"""# EXOAI-TESS — Phase R4 Confirmatory Protocol Cryptographic Freeze Ledger

**Document Target:** Cryptographic Seal & Provenance Ledger for Phase R4 Confirmatory Protocol Suite  
**Governance Standard:** PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)  
**Protocol Version:** 2.2.0 (Statistical Inference & Primary Hypothesis Testing Upgrade)  
**Freeze Date:** 2026-11-12T18:30:00+05:30  
**Sealing Auditor:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** <WORKDIR>  
**Seal Status:** PASS — R4 PROTOCOL FROZEN (CRYPTOGRAPHICALLY VERIFIED)  

---

## 1. Authoritative Protocol Document Checksums (SHA-256)

| Document Name | File Path | SHA-256 Cryptographic Checksum | Verification Status |
| :--- | :--- | :---: | :---: |
| **R4 Master Protocol** | `protocols/R4_Protocol.md` | `{r4_v22_hash}` | **VERIFIED & SEALED** |
| **Metrics Definitions** | `protocols/Metrics_Definitions.md` | `{metrics_v22_hash}` | **VERIFIED & SEALED** |
| **Statistical Analysis Plan** | `protocols/Statistical_Analysis_Plan.md` | `{sap_v22_hash}` | **VERIFIED & SEALED** |

---

## 2. Frozen Neural Network Checkpoints (SHA-256)

| Model Role | Artifact Path | SHA-256 Cryptographic Checksum | Governance Status |
| :--- | :--- | :---: | :---: |
| **Confirmatory ML-A v2 Checkpoint** | `artifacts/ml_a/weights-v2-selected/artifact.bin` | `2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2` | **FROZEN (CFG-12 Selected)** |
| **Historical ML-A v1 Checkpoint** | `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin` | `efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c` | **PRESERVED PRISTINE (Read-Only)** |

---

## 3. Protocol Scope & Governance Invariants

1. **Terminology Standard:** Sole authoritative designation is **"pre-specified, hashed protocol"**.
2. **Sole Confirmatory Cohort:** Phase R4 (\\ge 160 independent host stars) is the sole confirmatory dataset. Sector 14 exploratory, Sector 15 exploratory, and Phase B1 detrending are classified as exploratory.
3. **Primary Inferential Test:** Primary confirmatory superiority hypotheses (F-H1: ML-A v2 vs BLS; F-H2: ML-A v2 vs TLS) are tested via the Host-Clustered Paired Permutation Test ($P = 10,000$, seed 20261108, unit `tic`).
4. **Primary Uncertainty Estimation:** Host-clustered ratio-of-sums bootstrap ($B = 2,000$, seed 20261108, unit `tic`) provides 95% confidence intervals and standard errors. Confirmatory superiority requires both permutation $p \\le \\alpha_{{\\text{{Holm}}}}$ AND bootstrap $\\Delta_{{(50)}} > 0$.
5. **Multiplicity Control:** Holm-Bonferroni step-down applied strictly within each hypothesis family (Family 1: $m=2, \\alpha=0.05$).
6. **Zero In-Domain R4 Tuning:** No R4 controls shall be used to calibrate, adjust, or tune recovery thresholds.
7. **Absolute Quarantine:** Historical R3 test partition ($80$ stars, $239$ trials) remains strictly quarantined. Zero R4 data acquired prior to protocol freeze.

---

## 4. Archival Hash History & Provenance Ledger

| Version | Description | Date | Document Hashes (R4 / Metrics / SAP) |
| :--- | :--- | :--- | :--- |
| **2.0.0** | Initial Confirmatory Freeze | 2026-11-12 | `f94e1c36ccfe2d5e...` / `7262c684a0b8dc84...` / `b55cc6b7b628ee87...` |
| **2.1.0** | Consistency Correction Freeze | 2026-11-12 | `08d52e75d6845bb1...` / `1434727fd71e3102...` / `4e76fbc4603d522f...` |
| **2.2.0** | Statistical Inference Upgrade | 2026-11-12 | `{r4_v22_hash[:16]}...` / `{metrics_v22_hash[:16]}...` / `{sap_v22_hash[:16]}...` |
"""
    hash_file = PROTOCOLS / "Protocol_Hash.txt"
    with open(hash_file, "w", encoding="utf-8") as f:
        f.write(hash_ledger_content)
    print("  [CREATED] Protocol_Hash.txt (Version 2.2.0)")

    # -------------------------------------------------------------------------
    # 6. Verify Checkpoints & Disk Integrity
    # -------------------------------------------------------------------------
    print("\n[6/7] Verifying Checkpoints & Disk Integrity...")
    # Checkpoints
    ckpt_v2 = ROOT / "artifacts/ml_a/weights-v2-selected/artifact.bin"
    ckpt_v1 = ROOT / "artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin"

    assert ckpt_v2.exists(), f"Missing v2 checkpoint: {ckpt_v2}"
    assert ckpt_v1.exists(), f"Missing v1 checkpoint: {ckpt_v1}"

    h_v2 = compute_sha256(ckpt_v2)
    h_v1 = compute_sha256(ckpt_v1)

    expected_v2 = "2fca85a584166d47e0e91a8b084a4080f00870ce6e792ed1b555adf99b0f12d2"
    expected_v1 = "efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c"

    assert h_v2 == expected_v2, f"ML-A v2 checkpoint hash changed! Got {h_v2}"
    assert h_v1 == expected_v1, f"ML-A v1 checkpoint hash changed! Got {h_v1}"
    print(f"  [OK] Confirmatory Checkpoint ML-A v2: {h_v2}")
    print(f"  [OK] Historical Checkpoint ML-A v1:   {h_v1}")

    # Re-verify written protocol files
    assert compute_sha256(r4_file) == r4_v22_hash
    assert compute_sha256(metrics_file) == metrics_v22_hash
    assert compute_sha256(sap_file) == sap_v22_hash
    print("  [OK] Protocol documents verified on disk.")

    # -------------------------------------------------------------------------
    # 7. Audit Git Staging Area
    # -------------------------------------------------------------------------
    print("\n[7/7] Auditing Git Staging Area...")
    res = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True)
    if res.stdout.strip():
        print("ERROR: Git staging area is not clean:")
        print(res.stdout)
        sys.exit(1)
    print("  [OK] git diff --cached returned strictly 0 bytes (clean staging index).")

    print("\n" + "=" * 80)
    print("PASS — Phase R4 Confirmatory Protocol Suite Upgraded to Version 2.2.0 & Sealed")
    print("=" * 80)


if __name__ == "__main__":
    main()

