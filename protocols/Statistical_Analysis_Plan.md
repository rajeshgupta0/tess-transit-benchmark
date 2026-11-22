# EXOAI-TESS — Phase R4 Confirmatory Statistical Analysis Plan (SAP)

**Document Title:** Phase R4 Confirmatory Statistical Analysis Plan  
**Document Target:** Canonical Statistical Methodology and Inference Procedures for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.3.0 (Scientific Weak-Null Inference & Primary Hypothesis Testing Upgrade)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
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
