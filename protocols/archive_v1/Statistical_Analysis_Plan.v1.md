# EXOAI-TESS — Phase R4 Confirmatory Statistical Analysis Plan (SAP)

**Document Title:** Phase R4 Confirmatory Statistical Analysis Plan  
**Document Target:** Canonical Statistical Methodology and Inference Procedures for EXOAI-TESS Phase R4  
**Protocol Governance Status:** **PRE-SPECIFIED, HASHED PROTOCOL (SEALED PRE-EXECUTION)**  
**Version:** 2.0.0 (Confirmatory Freeze)  
**Date:** 2026-11-12  
**Auditor / Author:** Senior Scientific Software Engineer, Astronomical Data Scientist, and Independent Research Protocol Auditor  
**Workspace:** `C:\ByteRanger\Codes\WorkSpace\transit-benchmark`  
**Cryptographic Freeze Reference:** `protocols/Protocol_Hash.txt`  

---

## 1. Primary Inference: Host-Clustered Bootstrap

### 1.1 Justification of the Cluster Unit
In synthetic injection-recovery benchmarks on real astronomical photometry, multiple synthetic planetary transits are injected into the light curve of each host star (typically 1 to 3 trials per star). Because trials within the same host star share identical:
- High-frequency Gaussian noise amplitude ($\sigma_w$),
- Stellar rotation and correlated red noise amplitude ($\sigma_r$),
- SPOC momentum dumps, Earth/Moon stray light, and observational data gaps,
they violate the independent and identically distributed (i.i.d.) assumption of standard trial-level tests.

Therefore, the **Host Star TIC ID (`tic`)** is mandated as the sole unit of clustering for primary statistical inference.

### 1.2 Mathematical Formulation of Cluster Bootstrap
Let the confirmatory cohort contain $M$ unique host stars $\mathcal{U} = \{s_1, s_2, \dots, s_M\}$ with $M \ge 160$.
For host star $s \in \mathcal{U}$:
- $n_s \ge 1$ is the number of accepted injection trials on star $s$.
- $k_{s, D} \in \{0, \dots, n_s\}$ is the number of trials where detector $D$ successfully recovered the transit under strict Top-1 criteria.

Total injection trials: $N = \sum_{s \in \mathcal{U}} n_s$.  
Total recoveries: $K_D = \sum_{s \in \mathcal{U}} k_{s, D}$.  
Unbootstrapped point recall:
$$\hat{R}_D = rac{\sum_{s \in \mathcal{U}} k_{s, D}}{\sum_{s \in \mathcal{U}} n_s}$$

#### Resampling Algorithm
1. Fix pseudorandom number generator: NumPy `PCG64` via `np.random.default_rng(20261108)`.
2. Fix replicate count: $B = 2,000$.
3. For replicate $b = 1, \dots, B$:
   - Draw $M$ host stars uniformly with replacement from $\mathcal{U}$:
     $$\mathcal{S}^{(b)} = (s_{(1)}^{(b)}, \dots, s_{(M)}^{(b)})$$
   - Aggregate total detections and total trials across all resampled clusters:
     $$K_D^{(b)} = \sum_{j=1}^M k_{s_{(j)}^{(b)}, D}, \quad N^{(b)} = \sum_{j=1}^M n_{s_{(j)}^{(b)}}$$
   - Compute replicate-level recall via the ratio-of-sums:
     $$\hat{R}_D^{(b)} = rac{K_D^{(b)}}{N^{(b)}}$$
   - Compute paired difference:
     $$\Delta 	ext{Recall}^{(b)}(A - B) = \hat{R}_A^{(b)} - \hat{R}_B^{(b)}$$

### 1.3 Percentile Confidence Intervals & Empirical $p$-Values
Sort the $B = 2,000$ resampled paired differences: $\Delta_{(1)} \le \Delta_{(2)} \le \dots \le \Delta_{(B)}$.
- **Two-Sided 95% Bootstrap Confidence Interval:**
  $$	ext{CI}_{95} = \left[ \Delta_{(\lfloor B \cdot 0.025 floor)}, \; \Delta_{(\lceil B \cdot 0.975 ceil)} ight] = [\Delta_{(50)}, \; \Delta_{(1950)}]$$
- **Empirical One-Sided Bootstrap $p$-Value (testing $\mathcal{H}_0: \Delta \le 0$):**
  $$p_{	ext{boot}} = rac{1 + \sum_{b=1}^B \mathbb{I}(\Delta^{(b)} \le 0)}{B + 1}$$
  (with standard Monte Carlo continuity correction).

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
For any family with $m$ hypothesis tests and ordered $p$-values $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$:
1. Index $k = 1$.
2. Compare $p_{(k)}$ against adjusted alpha threshold $lpha_k = rac{lpha}{m - k + 1}$.
3. If $p_{(k)} \le lpha_k$, reject $\mathcal{H}_{0,(k)}$ and proceed to $k \leftarrow k + 1$.
4. If $p_{(k)} > lpha_k$, stop testing; do NOT reject $\mathcal{H}_{0,(j)}$ for any $j \ge k$.

---

## 3. Secondary Paired Analysis: Exact McNemar Test

As a complementary non-parametric test of marginal homogeneity on paired injection trials, exact two-sided McNemar tests are reported:
- Discordant pair counts: $b = N(A^+ B^-)$ and $c = N(A^- B^+)$.
- Test statistic: Under the null hypothesis of marginal homogeneity $H_0: p(A^+ B^-) = p(A^- B^+)$, $b \sim 	ext{Binomial}(b + c, 0.5)$.
- Exact two-sided $p$-value:
  $$p_{	ext{McNemar}} = 2 \sum_{i=0}^{\min(b, c)} inom{b+c}{i} 0.5^{b+c}$$
  (or $p = 1.0$ if $b = c$).

> [!WARNING]
> **Secondary Reporting Directive:** The McNemar test treats each injection trial as conditionally independent. Because trials nested within the same host star share noise backgrounds, the McNemar test is designated strictly as a secondary descriptive test. Primary scientific decisions are governed exclusively by the star-clustered bootstrap.

---

## 4. Correlated Noise & Detrending Modeling: Logistic GEE

To assess detector sensitivity as a continuous function of stellar and correlated red noise (C4 contribution), a Generalized Estimating Equations (GEE) population-averaged logistic model is fitted:
$$	ext{logit}\left(\mathbb{P}(Y_{ij} = 1)ight) = eta_0 + eta_1 \log(S_{r, ij}) + eta_2 \log(P_{ij}) + eta_3 \log(\sigma_{r, i}) + eta_4 	ext{Detector}_{ij} + eta_5 \left( 	ext{Detector}_{ij} 	imes \log(\sigma_{r, i}) ight)$$
- Clustering variable: Host star TIC ID (`tic`).
- Working correlation structure: Exchangeable.
- Robust variance estimator: Huber-White sandwich estimator.
- Hypotheses tested: Interaction coefficient $eta_5$ assesses whether the sensitivity gap between ML-A and classical matched filters widens significantly in high red-noise environments.

---

## 5. Strict Scientific Interpretation Rules

1. **Non-Equivalence Mandate:** A failure to reject the null hypothesis ($p > lpha$) must NEVER be interpreted or reported as proof of equivalence, non-inferiority, or model parity.
2. **Absence of Significance $
e$ Absence of Overfitting:** A non-significant performance gap between training/validation and confirmatory cohorts cannot be cited as proof of zero overfitting.
3. **Strict Adherence to Denominators:** Denominators for all recovery rates are fixed to the total number of accepted physical injections. Unphysical parameter draws rejected during generation are excluded from the denominator but fully reported in the rejection ledger.
4. **Missing Data & Light Curve Dropouts:** Light curves that fail download or corrupt data transfers must be recorded in the acquisition audit manifest and replaced by pre-specified reserve candidates drawn from the same sector pool prior to injection generation.
