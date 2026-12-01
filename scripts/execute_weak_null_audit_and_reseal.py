# scripts/execute_weak_null_audit_and_reseal.py
"""
Script: scripts/execute_weak_null_audit_and_reseal.py
Purpose: Execute Phase R4 Confirmatory Protocol Upgrade to Version 2.3.0:
         1. Verify v1, v2.1, and v2.2 archival files
         2. Update protocols/Statistical_Analysis_Plan.md to Version 2.3.0:
            - Formulate Host-Clustered Studentized Ratio-of-Sums t-Test for scientific weak null (Delta <= 0)
            - Rigorously document distinction between weak null and sharp exchangeability null
            - Retain Host-Clustered Paired Permutation Test as secondary sharp-null sensitivity check
            - Retain Host-Clustered Ratio-of-Sums Bootstrap 95% CI for effect size estimation
         3. Update protocols/R4_Protocol.md to Version 2.3.0:
            - Update F-H1 and F-H2 test definitions to Host-Clustered Studentized Ratio-of-Sums t-Test
            - Maintain Holm step-down across Family 1 (m=2)
         4. Update protocols/Metrics_Definitions.md to Version 2.3.0
         5. Compute authoritative SHA-256 hashes of all Version 2.3.0 documents
         6. Author protocols/Protocol_Hash.txt (Version 2.3.0)
         7. Verify all disk hashes against memory
         8. Confirm frozen model checkpoints bit-for-bit
         9. Audit git staging area (must be strictly 0 bytes)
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
ARCHIVE_V22 = PROTOCOLS / "archive_v2.2"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def main():
    print("=" * 80)
    print("Phase R4 Confirmatory Protocol Version 2.3.0 Upgrade & Sealing")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # 1. Verify Archival Integrity (v1, v2.1, v2.2)
    # -------------------------------------------------------------------------
    print("\n[1/7] Verifying Archival Integrity...")
    v1_hashes = {
        "R4_Protocol.v1.md": "f94e1c36ccfe2d5e48b33c25b3e81554a67347a3bd8b401d5b9bfa2093b6b13f",
        "Metrics_Definitions.v1.md": "7262c684a0b8dc846dcad4f381ce4a6c4eedc61eac12c65f1e2e2005f8720b75",
        "Statistical_Analysis_Plan.v1.md": "b55cc6b7b628ee876771c7f2bf97ba16e6e1558607bb938b421fb4620153e1b7",
    }
    for fn, expected_h in v1_hashes.items():
        p = ARCHIVE_V1 / fn
        assert p.exists(), f"Missing v1 archive file: {p}"
        assert compute_sha256(p) == expected_h, f"v1 hash mismatch for {fn}"
    print("  [OK] v1 archives verified.")

    v21_hashes = {
        "R4_Protocol.v2.1.md": "08d52e75d6845bb1fcbe535ed02050f8c216e0fc67a51756abdf715f8a15be9f",
        "Metrics_Definitions.v2.1.md": "1434727fd71e3102cea075ba8f9620be7b9514455cc3f05c4358a936cf51fb5f",
        "Statistical_Analysis_Plan.v2.1.md": "4e76fbc4603d522f513a3b8373a8bce9535db207862b1259e1a1a8029a381850",
    }
    for fn, expected_h in v21_hashes.items():
        p = ARCHIVE_V21 / fn
        assert p.exists(), f"Missing v2.1 archive file: {p}"
        assert compute_sha256(p) == expected_h, f"v2.1 hash mismatch for {fn}"
    print("  [OK] v2.1 archives verified.")

    v22_hashes = {
        "R4_Protocol.v2.2.md": "851bbae79a1743b84eec5d68b324f2ac5f124d3f46ccf9e6a92f330c090d9037",
        "Metrics_Definitions.v2.2.md": "fb54b3e4fa11ca152e08afa2dbe1a545ae04129061d0f83e9306958c460bb3ee",
        "Statistical_Analysis_Plan.v2.2.md": "2476abea521a0f6e79b2dd0bf7cc3f8af64f69804aef99c1249ad0f9e4c0acf5",
        "Protocol_Hash.v2.2.txt": "47d93080d1d0f69aa6cfd599926a103672214651d011156609fa8b60400bbf3b",
    }
    for fn, expected_h in v22_hashes.items():
        p = ARCHIVE_V22 / fn
        assert p.exists(), f"Missing v2.2 archive file: {p}"
        assert compute_sha256(p) == expected_h, f"v2.2 hash mismatch for {fn}"
    print("  [OK] v2.2 archives verified.")

    # -------------------------------------------------------------------------
    # 2. Author Version 2.3.0 Protocol Documents
    # -------------------------------------------------------------------------
    print("\n[2/7] Generating Version 2.3.0 Protocol Documents...")

    # A. Statistical Analysis Plan (SAP) v2.3.0
    sap_v23_content = r"""# EXOAI-TESS — Phase R4 Confirmatory Statistical Analysis Plan (SAP)

**Document Title:** Phase R4 Confirmatory Statistical Analysis Plan  
**Document Target:** Canonical Statistical Methodology and Inference Procedures for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.3.0 (Scientific Weak-Null Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.2.0: `protocols/archive_v2.2/Statistical_Analysis_Plan.v2.2.md`  
- Version 2.1.0: `protocols/archive_v2.1/Statistical_Analysis_Plan.v2.1.md`  
- Version 2.0.0: `protocols/archive_v1/Statistical_Analysis_Plan.v1.md`  

---

## 1. Primary Inference: Host-Clustered Weak-Null Testing & Estimation

### 1.1 Justification of the Cluster Unit
In synthetic injection-recovery benchmarks on real astronomical photometry, multiple synthetic planetary transits are injected into the light curve of each host star (typically 1 to 3 trials per star). Because trials within the same host star share identical:
- High-frequency Gaussian noise amplitude ($\sigma_w$),
- Stellar rotation, spot modulation, and correlated red noise amplitude ($\sigma_r$),
- SPOC momentum dumps, Earth/Moon stray light, and observational data gaps,
they violate the independent and identically distributed (i.i.d.) assumption of standard trial-level tests.

Therefore, the **Host Star TIC ID (`tic`)** is mandated as the sole unit of clustering for all primary statistical inference.

---

### 1.2 The Scientific Estimand & Weak Null Hypothesis

#### The Estimand
The primary scientific estimand is the pooled population injection-level difference in strict transit recovery recall between Detector A (ML-A v2) and Detector B (BLS or TLS):
$$\Delta = R_A - R_B = \frac{\mathbb{E}\left[ \sum_{i=1}^M k_{i, A} \right]}{\mathbb{E}\left[ \sum_{i=1}^M n_i \right]} - \frac{\mathbb{E}\left[ \sum_{i=1}^M k_{i, B} \right]}{\mathbb{E}\left[ \sum_{i=1}^M n_i \right]}$$
where $M \ge 160$ is the number of independent host stars, $n_i \ge 1$ is the number of accepted trials on star $i$, and $k_{i, D} \in \{0, \dots, n_i\}$ is the number of strict Top-1 recoveries by detector $D$.

Sample Estimator:
$$\hat{\Delta} = \frac{\sum_{i=1}^M k_{i, A}}{\sum_{i=1}^M n_i} - \frac{\sum_{i=1}^M k_{i, B}}{\sum_{i=1}^M n_i} = \frac{\sum_{i=1}^M D_i}{N}$$
where $D_i = k_{i, A} - k_{i, B}$ is the cluster-level difference in recoveries, and $N = \sum_{i=1}^M n_i$ is the fixed total number of injection trials across all clusters.

#### The Scientific Weak Null
The confirmatory scientific hypotheses F-H1 and F-H2 test whether ML-A v2 achieves strictly higher population-averaged recall than the classical matched-filter baseline:
$$\mathcal{H}_0^{\text{weak}}: \Delta \le 0 \quad \text{vs.} \quad \mathcal{H}_1^{\text{weak}}: \Delta > 0$$
This is a composite hypothesis on the expectation of the pooled recovery rate. It does NOT assume that detectors have identical performance on every individual host star.

---

### 1.3 Primary Inferential Hypothesis Test: Host-Clustered Studentized Ratio-of-Sums $t$-Test

The primary inferential test for F-H1 and F-H2 is the **Host-Clustered Studentized Ratio-of-Sums $t$-Test**.

#### Cluster-Robust Variance via Ratio Linearization
Using the delta method for ratio estimators (Cochran 1977; Fuller 2009; Wooldridge 2010; Cameron & Miller 2015), the linearized cluster residual for star $i$ is:
$$u_i = D_i - \hat{\Delta} n_i$$
By construction, $\sum_{i=1}^M u_i = 0$. The cluster-robust variance estimator with finite-sample $M / (M - 1)$ degrees-of-freedom correction is:
$$\widehat{\text{Var}}_{\text{cluster}}(\hat{\Delta}) = \frac{M}{M - 1} \frac{\sum_{i=1}^M u_i^2}{N^2}$$
$$\widehat{\text{SE}}_{\text{cluster}}(\hat{\Delta}) = \sqrt{\widehat{\text{Var}}_{\text{cluster}}(\hat{\Delta})}$$

#### Studentized Cluster Test Statistic
$$t_{\text{cluster}} = \frac{\hat{\Delta}}{\widehat{\text{SE}}_{\text{cluster}}(\hat{\Delta})}$$

#### Reference Distribution & Degrees of Freedom
By the Central Limit Theorem for independent cluster vectors $(D_i, n_i)_{i=1}^M$, with $M \ge 160$ independent host star clusters, $t_{\text{cluster}}$ asymptotically converges to $\mathcal{N}(0, 1)$ under $\mathcal{H}_0^{\text{weak}}$. For exact finite-sample inference, $t_{\text{cluster}}$ is evaluated against Student's $t$-distribution with $\nu = M - 1$ degrees of freedom ($\nu \ge 159$).

#### One-Sided Weak-Null Superiority $p$-Value
$$p_{t, \text{sup}} = 1 - F_{t_{M-1}}(t_{\text{cluster}})$$
where $F_{t_{M-1}}$ is the cumulative distribution function of Student's $t$ with $M - 1$ degrees of freedom.

Complementary deficit and two-sided $p$-values:
$$p_{t, \text{def}} = F_{t_{M-1}}(t_{\text{cluster}})$$
$$p_{t, \text{2-sided}} = 2 \min(p_{t, \text{sup}}, p_{t, \text{def}})$$

---

### 1.4 Methodological Distinction: Scientific Weak Null vs. Sharp Exchangeability Null

The statistical audit has resolved the fundamental distinction between the scientific weak null and the sharp permutation null:

1. **The Scientific Weak Null ($\mathcal{H}_0^{\text{weak}}: \Delta \le 0$):**  
   Asserts that on population average across host stars, ML-A v2 does not outperform the baseline. This allows detectors to have heterogeneous sensitivities across stellar noise regimes (e.g., ML-A performing better on quiet stars, baseline performing better on active stars), provided the net pooled advantage $\Delta \le 0$.
2. **The Sharp Exchangeability Null ($\mathcal{H}_{0, \text{sharp}}: D_i \stackrel{d}{=} -D_i$):**  
   Asserts that within *every* host star cluster, the detector outputs are exchangeable and symmetric. Because ML-A v2 and matched filters (BLS/TLS) have fundamentally different algorithmic mechanisms (deep convolutional neural network vs. template periodogram), their performance across host stars is intrinsically heterogeneous. Thus, the sharp exchangeability null is physically violated even when the scientific weak null $\Delta = 0$ is true.
3. **Sign-Flip Permutation Test as Secondary Sensitivity Check:**  
   The Host-Clustered Paired Sign-Flip Permutation Test ($P = 10,000$ permutations, seed `20261108`, unit `tic`) evaluates whether detectors are exchangeable on a star-by-star basis. Because it tests the sharp null rather than the weak null, it is designated as a secondary sensitivity check. Furthermore, the report clarifies that $P = 10,000$ represents a Monte Carlo approximation of the permutation space ($2^{160}$ combinations) with sampling standard error $\text{SE}_{\text{MC}} \approx 0.0016$ at $\alpha = 0.025$, rather than an exhaustive exact test.

---

### 1.5 Effect Size Uncertainty: Host-Clustered Ratio-of-Sums Bootstrap CI

Effect size uncertainty is independently quantified using the 2,000-replicate Host-Clustered Ratio-of-Sums Bootstrap:
- PRNG Seed: `20261108` via NumPy `PCG64`.
- Replicate count: $B = 2,000$.
- Resampling unit: Host star TIC ID (`tic`), drawing $M$ clusters with replacement.
- For replicate $b$: $\Delta^{(b)} = \frac{\sum k_{i, A}^{(b)}}{\sum n_i^{(b)}} - \frac{\sum k_{i, B}^{(b)}}{\sum n_i^{(b)}}$.
- Two-Sided 95% Percentile Confidence Interval:
  $$\text{CI}_{95} = [\Delta_{(50)}, \; \Delta_{(1950)}]$$

---

### 1.6 Confirmatory Superiority Decision Rule

Formal confirmatory superiority is declared for primary hypothesis F-H1 or F-H2 if and only if **BOTH** of the following pre-specified criteria are satisfied:
1. **Inferential Weak-Null Gate:** The one-sided studentized cluster $t$-test $p$-value satisfies $p_{t, \text{sup}} \le \alpha_{\text{Holm}}$ under Family 1 multiplicity control.
2. **Estimation Gate:** The lower bound of the two-sided 95% host-clustered bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).

If $p_{t, \text{sup}} > \alpha_{\text{Holm}}$ or if the 95% bootstrap CI spans zero ($\Delta_{(50)} \le 0 \le \Delta_{(1950)}$), the result is officially classified as **statistically inconclusive** and must NEVER be described as equivalence or model parity.

---

## 2. Hypothesis Testing & Family-Wise Error Rate Control

### 2.1 Pre-Specified Hypothesis Families
```
========================================================================================================
Table: Pre-Specified Hypothesis Families and Testing Specifications
========================================================================================================
Family    Hypothesis ID    Comparison            Endpoint         Operating Point    Primary Test
--------------------------------------------------------------------------------------------------------
Family 1  F-H1 (Primary)   ML-A v2 vs. BLS       Strict Top-1     Nominal FAR 0.05   Cluster t-test (m=2)
          F-H2 (Primary)   ML-A v2 vs. TLS       Strict Top-1     Nominal FAR 0.05   Cluster t-test (m=2)
--------------------------------------------------------------------------------------------------------
Family 2  F-H3 (Secondary) ML-A v2 vs. BLS       Lenient Top-1    Nominal FAR 0.05   Cluster t-test (m=4)
          F-H4 (Secondary) ML-A v2 vs. TLS       Lenient Top-1    Nominal FAR 0.05   Cluster t-test (m=4)
          F-H5 (Secondary) ML-A v2 vs. BLS       Strict Top-1     Nominal FAR 0.01   Cluster t-test (m=4)
          F-H6 (Secondary) ML-A v2 vs. TLS       Strict Top-1     Nominal FAR 0.01   Cluster t-test (m=4)
--------------------------------------------------------------------------------------------------------
Family 3  F-H7 (Matched)   ML-A v2 vs. BLS       Strict Top-1     B2-Matched FAR     Cluster t-test (m=2)
          F-H8 (Matched)   ML-A v2 vs. TLS       Strict Top-1     B2-Matched FAR     Cluster t-test (m=2)
========================================================================================================
```

### 2.2 Holm-Bonferroni Step-Down Procedure
For any family with $m$ hypothesis tests and ordered weak-null $p$-values $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$:
1. Index $k = 1$.
2. Compare $p_{(k)}$ against adjusted alpha threshold $\alpha_k = \frac{\alpha}{m - k + 1}$.
3. If $p_{(k)} \le \alpha_k$, reject $\mathcal{H}_{0,(k)}^{\text{weak}}$ and proceed to $k \leftarrow k + 1$.
4. If $p_{(k)} > \alpha_k$, stop testing; do NOT reject $\mathcal{H}_{0,(j)}^{\text{weak}}$ for any $j \ge k$.

For Family 1 ($m = 2, \alpha = 0.05$):
- Rank 1 threshold: $\alpha_1 = 0.05 / 2 = 0.025$.
- Rank 2 threshold: $\alpha_2 = 0.05 / 1 = 0.050$.

---

## 3. Secondary Paired Analyses

### 3.1 Host-Clustered Paired Sign-Flip Permutation Test (Sharp Exchangeability Check)
Reported as a secondary test of sharp detector exchangeability:
$$p_{\text{perm, sup}} = \frac{1 + \sum_{p=1}^{P} \mathbb{I}(T^{(p)} \ge T_{\text{obs}})}{P + 1}$$
with $P = 10,000$ permutations and seed `20261108`.

### 3.2 Exact Paired McNemar Test (Trial-Level Marginal Homogeneity)
Reported as an unclustered trial-level descriptive check on discordant pairs:
$$p_{\text{McNemar}} = 2 \sum_{i=0}^{\min(b, c)} \binom{b+c}{i} 0.5^{b+c}$$

---

## 4. Correlated Noise & Detrending Modeling: Logistic GEE

To assess detector sensitivity as a continuous function of stellar and correlated red noise (C4 contribution), a Generalized Estimating Equations (GEE) population-averaged logistic model is fitted:
$$\text{logit}\left(\mathbb{P}(Y_{ij} = 1)\right) = \beta_0 + \beta_1 \log(S_{r, ij}) + \beta_2 \log(P_{ij}) + \beta_3 \log(\sigma_{r, i}) + \beta_4 \text{Detector}_{ij} + \beta_5 \left( \text{Detector}_{ij} \times \log(\sigma_{r, i}) \right)$$
- Clustering variable: Host star TIC ID (`tic`).
- Working correlation structure: Exchangeable.
- Robust variance estimator: Huber-White sandwich estimator.

---

## 5. Strict Scientific Interpretation Rules

1. **Non-Equivalence Mandate:** A failure to reject the weak null ($p > \alpha$) must NEVER be interpreted or reported as proof of equivalence, non-inferiority, or model parity.
2. **Absence of Significance $\ne$ Absence of Overfitting:** A non-significant performance gap between training/validation and confirmatory cohorts cannot be cited as proof of zero overfitting.
3. **Strict Adherence to Denominators:** Denominators for all recovery rates are fixed to the total number of accepted physical injections. Unphysical parameter draws rejected during generation are excluded from the denominator but fully reported in the rejection ledger.
4. **Missing Data & Light Curve Dropouts:** Light curves that fail download or corrupt data transfers must be recorded in the acquisition audit manifest and replaced by pre-specified reserve candidates drawn from the same sector pool prior to injection generation.
"""

    sap_file = PROTOCOLS / "Statistical_Analysis_Plan.md"
    with open(sap_file, "w", encoding="utf-8") as f:
        f.write(sap_v23_content)
    print("  [CREATED] Statistical_Analysis_Plan.md (Version 2.3.0)")

    # B. R4 Protocol v2.3.0
    r4_v23_content = r"""# EXOAI-TESS — Phase R4 Confirmatory Experimental Protocol

**Document Title:** Phase R4 Confirmatory Experimental Protocol  
**Document Target:** Authoritative Confirmatory Benchmark Specification for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Protocol Version:** 2.3.0 (Scientific Weak-Null Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.2.0: `protocols/archive_v2.2/R4_Protocol.v2.2.md`  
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
- **Statistical Formulations (Scientific Weak Null):**
  $$\mathcal{H}_{0,1}^{\text{weak}}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{BLS}) \le 0$$
  $$\mathcal{H}_{1,1}^{\text{weak}}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{BLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{BLS}}$ (percentage points).
- **Primary Hypothesis Test:** Host-Clustered Studentized Ratio-of-Sums $t$-Test ($M \ge 160$ clusters, degrees of freedom $\nu = M - 1$, clustering unit `tic`).
- **Superiority $p$-Value:** Weak-null studentized cluster $p$-value:
  $$p_{t, \text{sup}} = 1 - F_{t_{M-1}}(t_{\text{cluster}})$$
- **Effect Size & Uncertainty Estimation:** 2,000-replicate host-clustered ratio-of-sums bootstrap 95% confidence interval ($B = 2,000$, seed `20261108`, unit `tic`): $\text{CI}_{95} = [\Delta_{(50)}, \Delta_{(1950)}]$.
- **Confirmatory Superiority Criterion:** $\mathcal{H}_{0,1}^{\text{weak}}$ is rejected in favor of $\mathcal{H}_{1,1}^{\text{weak}}$ if and only if $p_{t, \text{sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Tests:**
  1. Host-clustered paired sign-flip permutation test ($P = 10,000$, seed `20261108`, sharp exchangeability check).
  2. Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.2 Formal Confirmatory Hypothesis 2 (F-H2): ML-A v2 vs. TLS
- **Substantive Claim:** The deep learning classifier (ML-A v2), operating downstream of a BLS candidate proposal engine, achieves superior strict transit recovery relative to the Transit Least Squares (TLS) Top-1 baseline on the independent R4 confirmatory cohort at the pre-calibrated nominal False Alarm Rate of 0.05.
- **Statistical Formulations (Scientific Weak Null):**
  $$\mathcal{H}_{0,2}^{\text{weak}}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) \le 0$$
  $$\mathcal{H}_{1,2}^{\text{weak}}: \Delta \text{Recall}_{\text{strict}}(\text{ML-A v2} - \text{TLS}) > 0$$
- **Primary Endpoint:** Strict Top-1 period recovery ($|P_{\text{det}} - P_{\text{true}}| / P_{\text{true}} < 0.01$, harmonics excluded) at nominal FAR = 0.05.
- **Effect Measure:** Paired difference in recall $\Delta \text{Recall} = R_{\text{ML-A}} - R_{\text{TLS}}$ (percentage points).
- **Primary Hypothesis Test:** Host-Clustered Studentized Ratio-of-Sums $t$-Test ($M \ge 160$ clusters, degrees of freedom $\nu = M - 1$, clustering unit `tic`).
- **Superiority $p$-Value:** Weak-null studentized cluster $p$-value:
  $$p_{t, \text{sup}} = 1 - F_{t_{M-1}}(t_{\text{cluster}})$$
- **Effect Size & Uncertainty Estimation:** 2,000-replicate host-clustered ratio-of-sums bootstrap 95% confidence interval ($B = 2,000$, seed `20261108`, unit `tic`): $\text{CI}_{95} = [\Delta_{(50)}, \Delta_{(1950)}]$.
- **Confirmatory Superiority Criterion:** $\mathcal{H}_{0,2}^{\text{weak}}$ is rejected in favor of $\mathcal{H}_{1,2}^{\text{weak}}$ if and only if $p_{t, \text{sup}} \le \alpha_{\text{Holm}}$ and the lower bound of the two-sided 95% bootstrap confidence interval strictly exceeds zero ($\Delta_{(50)} > 0$).
- **Secondary Tests:**
  1. Host-clustered paired sign-flip permutation test ($P = 10,000$, seed `20261108`, sharp exchangeability check).
  2. Exact two-sided McNemar test on paired discordant trials.
- **Hypothesis Family:** **Family 1 (Primary Confirmatory Family)**.

### 2.3 Hypothesis Families & Multiplicity Control
Multiplicity is controlled separately within each pre-specified hypothesis family using the Holm-Bonferroni step-down procedure:

1. **Family 1 (Primary Confirmatory Family — FWER $\alpha = 0.05$):**
   - Members: **F-H1** (ML-A v2 vs. BLS Top-1 @ FAR 0.05) and **F-H2** (ML-A v2 vs. TLS Top-1 @ FAR 0.05).
   - Multiplicity Adjustment: Ordered weak-null $p$-values $p_{(1)} \le p_{(2)}$.
     - If $p_{(1)} \le 0.025$ ($\alpha / 2$), reject $\mathcal{H}_{0,(1)}^{\text{weak}}$.
     - If $\mathcal{H}_{0,(1)}^{\text{weak}}$ is rejected, test $p_{(2)} \le 0.05$ ($\alpha / 1$).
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
- **Historical Baseline Model (ML-A v1 — Preserved Pristine):**
  - Checkpoint Path: `artifacts/ml_a/m3_candidate_aligned_v1/artifact.bin`
  - Cryptographic Checksum (SHA-256): `efd76a355b00054a9c1393b9d03e0bbbfaa6ae617731d58dbb06c673b600290c`
  - Governance Directive: Preserved strictly read-only; never overwritten, re-evaluated, or deployed for confirmatory evaluation.

### 3.2 Detection Operating Points & Decision Thresholds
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

### 4.2 Light Curve Detrending Specification
- **Algorithm:** Robust moving biweight filter via `wotan`.
- **Window Length:** Unmasked $0.5$-day window ($12.0$ hours).
- **Cadence:** Standard TESS SPOC 2-minute cadence ($120$ seconds).
- **Flux Type:** Pre-search Data Conditioning Simple Aperture Photometry (`pdcsap_flux`).
- **Quality Masking:** Hard bitmask filtering removing all quality flags $> 0$.

### 4.3 Control Cohort Separation Governance
- **Remediated B2 Cohort Isolation:**
  - Calibration Cohort: Exactly 539 controls (500 original + 39 reclassified Sector 15 controls).
  - Evaluation Cohort: Exactly 500 untouched controls (461 original + 39 newly acquired replacements).
- **R4 Control Cohort Invariants:**
  - Exactly 160 independent un-injected quiet stars acquired concurrently with R4 injection hosts.
  - Split deterministically into 80 R4 Calibration Controls and 80 R4 Evaluation Controls using PRNG seed `20261108`.
  - **NO R4 controls shall be used to tune, calibrate, or adjust detection thresholds for any confirmatory hypothesis.**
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
        f.write(r4_v23_content)
    print("  [CREATED] R4_Protocol.md (Version 2.3.0)")

    # C. Metrics Definitions v2.3.0
    metrics_v23_content = r"""# EXOAI-TESS — Phase R4 Confirmatory Metrics & Mathematical Definitions

**Document Title:** Phase R4 Confirmatory Metrics Definitions  
**Document Target:** Canonical Mathematical and Algorithmic Metric Definitions for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.3.0 (Scientific Weak-Null Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `<WORKDIR>`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  
**Archival References:**  
- Version 2.2.0: `protocols/archive_v2.2/Metrics_Definitions.v2.2.md`  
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
        f.write(metrics_v23_content)
    print("  [CREATED] Metrics_Definitions.md (Version 2.3.0)")

    # -------------------------------------------------------------------------
    # 3. Compute Version 2.3.0 SHA-256 Hashes
    # -------------------------------------------------------------------------
    print("\n[3/7] Computing Version 2.3.0 SHA-256 Hashes...")
    r4_v23_hash = compute_sha256(r4_file)
    metrics_v23_hash = compute_sha256(metrics_file)
    sap_v23_hash = compute_sha256(sap_file)

    print(f"  R4_Protocol.md (v2.3.0):            {r4_v23_hash}")
    print(f"  Metrics_Definitions.md (v2.3.0):    {metrics_v23_hash}")
    print(f"  Statistical_Analysis_Plan.md (v2.3): {sap_v23_hash}")

    # -------------------------------------------------------------------------
    # 4. Author Authoritative Protocol_Hash.txt (Version 2.3.0)
    # -------------------------------------------------------------------------
    print("\n[4/7] Authoring protocols/Protocol_Hash.txt (Version 2.3.0)...")
    hash_ledger_content = f"""# EXOAI-TESS — Phase R4 Confirmatory Protocol Cryptographic Freeze Ledger

**Document Target:** Cryptographic Seal & Provenance Ledger for Phase R4 Confirmatory Protocol Suite  
**Governance Standard:** PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)  
**Protocol Version:** 2.3.0 (Scientific Weak-Null Inference & Primary Hypothesis Testing Upgrade)  
**Freeze Date:** 2026-11-12T18:45:00+05:30  
**Sealing Auditor:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** <WORKDIR>  
**Seal Status:** PASS — R4 PROTOCOL FROZEN (CRYPTOGRAPHICALLY VERIFIED)  

---

## 1. Authoritative Protocol Document Checksums (SHA-256)

| Document Name | File Path | SHA-256 Cryptographic Checksum | Verification Status |
| :--- | :--- | :---: | :---: |
| **R4 Master Protocol** | `protocols/R4_Protocol.md` | `{r4_v23_hash}` | **VERIFIED & SEALED** |
| **Metrics Definitions** | `protocols/Metrics_Definitions.md` | `{metrics_v23_hash}` | **VERIFIED & SEALED** |
| **Statistical Analysis Plan** | `protocols/Statistical_Analysis_Plan.md` | `{sap_v23_hash}` | **VERIFIED & SEALED** |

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
3. **Primary Inferential Test:** Primary confirmatory superiority hypotheses (F-H1: ML-A v2 vs BLS; F-H2: ML-A v2 vs TLS) are tested via the Host-Clustered Studentized Ratio-of-Sums $t$-Test ($M \\ge 160$, $\\nu = M - 1$, unit `tic`), testing the scientific weak null $\\mathcal{{H}}_0^{{\\text{{weak}}}}: \\Delta \\le 0$.
4. **Primary Uncertainty Estimation:** Host-clustered ratio-of-sums bootstrap ($B = 2,000$, seed 20261108, unit `tic`) provides 95% confidence intervals and standard errors. Confirmatory superiority requires both $p_{{t, \\text{{sup}}}} \\le \\alpha_{{\\text{{Holm}}}}$ AND bootstrap $\\Delta_{{(50)}} > 0$.
5. **Secondary Sensitivity Tests:** Host-clustered paired sign-flip permutation test ($P = 10,000$, seed 20261108, unit `tic`) evaluates sharp exchangeability. Exact McNemar test evaluates trial-level marginal homogeneity.
6. **Multiplicity Control:** Holm-Bonferroni step-down applied strictly within each hypothesis family (Family 1: $m=2, \\alpha=0.05$).
7. **Zero In-Domain R4 Tuning:** No R4 controls shall be used to calibrate, adjust, or tune recovery thresholds.
8. **Absolute Quarantine:** Historical R3 test partition ($80$ stars, $239$ trials) remains strictly quarantined. Zero R4 data acquired prior to protocol freeze.

---

## 4. Archival Hash History & Provenance Ledger

| Version | Description | Date | Document Hashes (R4 / Metrics / SAP) |
| :--- | :--- | :--- | :--- |
| **2.0.0** | Initial Confirmatory Freeze | 2026-11-12 | `f94e1c36ccfe2d5e...` / `7262c684a0b8dc84...` / `b55cc6b7b628ee87...` |
| **2.1.0** | Consistency Correction Freeze | 2026-11-12 | `08d52e75d6845bb1...` / `1434727fd71e3102...` / `4e76fbc4603d522f...` |
| **2.2.0** | Statistical Inference Upgrade | 2026-11-12 | `851bbae79a1743b8...` / `fb54b3e4fa11ca15...` / `2476abea521a0f6e...` |
| **2.3.0** | Scientific Weak-Null Upgrade | 2026-11-12 | `{r4_v23_hash[:16]}...` / `{metrics_v23_hash[:16]}...` / `{sap_v23_hash[:16]}...` |
"""
    hash_file = PROTOCOLS / "Protocol_Hash.txt"
    with open(hash_file, "w", encoding="utf-8") as f:
        f.write(hash_ledger_content)
    print("  [CREATED] Protocol_Hash.txt (Version 2.3.0)")

    # -------------------------------------------------------------------------
    # 5. Verify Checkpoints & Disk Integrity
    # -------------------------------------------------------------------------
    print("\n[5/7] Verifying Checkpoints & Disk Integrity...")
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
    assert compute_sha256(r4_file) == r4_v23_hash
    assert compute_sha256(metrics_file) == metrics_v23_hash
    assert compute_sha256(sap_file) == sap_v23_hash
    print("  [OK] Protocol documents verified on disk.")

    # -------------------------------------------------------------------------
    # 6. Audit Git Staging Area
    # -------------------------------------------------------------------------
    print("\n[6/7] Auditing Git Staging Area...")
    res = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True)
    if res.stdout.strip():
        print("ERROR: Git staging area is not clean:")
        print(res.stdout)
        sys.exit(1)
    print("  [OK] git diff --cached returned strictly 0 bytes (clean staging index).")

    print("\n" + "=" * 80)
    print("PASS — Phase R4 Confirmatory Protocol Suite Upgraded to Version 2.3.0 & Sealed")
    print("=" * 80)


if __name__ == "__main__":
    main()

