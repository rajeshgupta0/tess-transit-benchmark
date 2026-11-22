# EXOAI-TESS — Phase R4 Confirmatory Statistical Analysis Plan (SAP)

**Document Title:** Phase R4 Confirmatory Statistical Analysis Plan  
**Document Target:** Canonical Statistical Methodology and Inference Procedures for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.2.0 (Statistical Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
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
