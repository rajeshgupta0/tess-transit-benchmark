# Exploratory Pre-Registration: Stronger ML Re-Ranker Baseline (`ML-B`) with BLS Power/Rank Features (`v2p`)

**Status:** EXPLORATORY / POST HOC (executed after sealed Phase R4 Protocol v2.3.0; **not** part of the sealed confirmatory protocol suite in `protocols/Protocol_Hash.txt`).  
**Written & Committed:** Prior to any R4 data access by `ML-B` extraction, training, calibration, or evaluation code.

---

## 1. Scientific Motivation & Hypotheses (Exploratory)

Confirmatory Phase R4 showed that `ML-A v2` (dual-view 1-D `TransitCNN` seeing only normalized phase-folded flux without access to BLS periodogram power, SDE, transit depth, or proposal rank) underperformed classical BLS (`173/478` vs `0/478` nominal; `44/478` at B2-matched `5%` FAR) and suffered a net loss relative to its own BLS candidate frontend (`23` promotions vs `94` demotions on R4).

To test whether that weakness is explained by missing scalar BLS periodogram information:

- **H-B1 (R3 Validation Re-ranking Check, Development Split, `N = 238` injections):** On the Sector 14 R3 validation set (`80` validation stars, `238` injections), does the flux + BLS-feature CNN re-ranker `ML-B1` achieve strict Period Rank-1 recovery ($\lvert P_{\text{rank1}} - P_{\text{true}}\rvert / P_{\text{true}} \le 0.01$) $\ge$ its own BLS frontend Rank-1 recovery?
- **H-B2 (R4 Matched-FAR Exploratory Comparison, `N = 478` accepted injections):** On the Sector 16 R4 cohort (`160` host stars, `478` accepted injections) at B2-calibrated `5.0%` FAR (`protocol_round`, `N = 539` B2 calibration controls, `k_fa = 27`), what is the two-sided exploratory paired difference ($\Delta$, `2,000`-rep host-clustered bootstrap 95% CI, exact McNemar $p$, Holm-adjusted) of:
  1. `ML-B1` vs `BLS`
  2. `ML-B1` vs `TLS`
  3. Ablation contrasts (`ML-B1` vs `ML-A v2`, `ML-B1` vs `ML-B0`, `ML-B0` vs `BLS`, `ML-B0` vs `TLS`, `ML-B0` vs `ML-A v2`)

All outcomes (including null or negative differences) will be reported without suppression or post-hoc re-tuning.

---

## 2. Data Use, Strict Quarantine & Isolation Rules

1. **Training Split (`R3 Train` ONLY):**
   - `240` Sector 14 training host stars (`targets_r3_split.csv`, `split == "train"`).
   - Identical candidate construction to `CFG-12` (`pilot_out/R3/m3_candidate_data/m3_candidates_train.csv` and `m3_views_train.npz`): `713` injected trials $\times 5$ BLS candidates (`3,565` rows) + `240` un-injected train stars $\times 5$ BLS distractor candidates (`1,200` rows) = `4,765` training candidate rows.
   - Feature standardization mean ($\mu_{\text{train}}$) and standard deviation ($\sigma_{\text{train}}$, `ddof=0`, zero-variance guard $\to 1.0$) are computed **strictly from these `4,765` R3 train rows only**.
2. **Model Selection Split (`R3 Val` ONLY):**
   - `80` Sector 14 validation stars (`targets_r3_split.csv`, `split == "val"`), `238` injections $\times 5$ candidates = `1,190` validation candidate rows.
   - Used solely for per-seed early stopping / epoch selection and selecting the single representative model seed per model family (`ML-B1` and `ML-B0`).
3. **Zero-Leakage Quarantine:**
   - **R3 Test (`80` stars, `239` trials)** is never loaded or inspected.
   - **R4 (`160` hosts, `478` accepted injections, `80` R4 cal + `80` R4 eval controls)** and **B2 (`539` cal + `500` eval controls)** are NOT used for training, feature scaling, architecture choice, hyperparameter tuning, or seed selection.
   - Automated `assert` checks verify zero TIC intersection between `R3 (train + val)` and `R3 test`, `B2`, and `R4`.

---

## 3. Candidate Generation & Per-Candidate BLS Features

1. **Candidate Frontend (Identical to ML-A):**
   - Same preprocessing as Phase R4 / M3: `preprocess.clean(upper_clip_sigma=5.0)` followed by unmasked `wotan` biweight detrending (`window_days=0.5`, `break_tolerance_days=0.5`, `edge_cutoff_days=0.0`).
   - Same BLS frontend: `astropy.timeseries.BoxLeastSquares(td, fd)` with `durations = [0.04, 0.08, 0.12, 0.20]` d, `autoperiod(durations, minimum_period=0.5, maximum_period=13.0, frequency_factor=1.0)`, period bounds `[0.5, 13.0]` d, `objective="snr"`, top `K = 5` distinct peaks separated by $\ge 2\%$ in period.
   - Folded flux views: `201`-bin global view and `61`-bin local view via `phase_fold_and_bin`.
2. **8 Per-Candidate BLS Features (Deterministic, Train-Standardized):**
   For candidate $k \in \{1, \dots, 5\}$ from periodogram index $i_k$:
   1. `sde`: `(res.power[i_k] - mean(res.power)) / max(std(res.power), 1e-12)` (periodogram z-score / SDE across the full `[0.5, 13.0]` d BLS spectrum)
   2. `peak_power`: `float(res.power[i_k])` (`objective="snr"` peak value)
   3. `power_ratio_top1`: `float(res.power[i_k] / max(res.power[i_1], 1e-12))` (ratio to Rank-1 candidate peak power)
   4. `rank`: `float(k)` ($1.0$ to $5.0$)
   5. `log_period`: `float(np.log(period_k))`
   6. `duration`: `float(duration_k)` (BLS candidate transit duration in days)
   7. `depth`: `float(res.depth[i_k])` (BLS least-squares transit depth)
   8. `n_transits`: integer count of distinct transit epochs in `td` containing $\ge 1$ observation within $\lvert \text{phase} \rvert \le \max(0.5 \cdot \text{duration}_k / P_k, 0.5 \cdot \text{cadence}_d / P_k)$

---

## 4. Model Specifications & Pre-Registered Seeds

- **Pre-registered Seeds (5 per model):** `[42, 101, 202, 303, 404]` (`seed = 42` matches `CFG-12`).
- **`ML-B1` (Flux CNN + BLS Features Fused into Head):**
  - Identical dual-branch 1-D convolutional trunk to `TransitCNN` (`src/tb/detectors/ml_a.py`: `global_branch` -> `256` dims, `local_branch` -> `256` dims, concatenated `512` dims).
  - Head concatenates the `512`-dim CNN representation with the `8`-dim train-standardized BLS feature vector (`520` total inputs): `Linear(520, 64) -> ReLU -> Dropout(0.2) -> Linear(64, 1) -> Sigmoid`.
  - Loss, scheduler, batch size, epochs, and optimizer match `CFG-12` (`train_ml_a_v2.py` + `configs/ml_a_v2/cfg_12.json`): Focal Loss ($\gamma = 2.0, \alpha = 0.25$) + `0.5 * PairwiseMarginRankingLoss(margin=1.0)`, `epochs=25`, `batch_size=64`, early stopping `patience=10`, `CosineAnnealingLR(T_max=25)`, `lr=0.001`, `weight_decay=1e-4`.
  - **Optimizer Disclosure (consistent with `DEV-12`):** Uses `torch.optim.Adam(lr=0.001, weight_decay=1e-4)` exactly as implemented in `scripts/train_ml_a_v2.py:L513` (whereas sealed Protocol Section 3.4 wrote `AdamW`).
- **`ML-B0` (Features-Only Linear Control — No Flux Input):**
  - Picked model family: `sklearn.linear_model.LogisticRegression(penalty="l2", C=1.0, class_weight="balanced", solver="lbfgs", max_iter=1000, random_state=seed)` trained strictly on the `8` train-standardized BLS features (`no flux views`), serving as the ablation control isolating what the CNN flux branches contribute beyond scalar BLS features alone. (Note: `lbfgs` optimization on convex L2 logistic regression is expected to be nearly/fully invariant across seeds; per-seed metrics will still be logged across all 5 seeds.)

---

## 5. Model Selection & Threshold Calibration Rules

1. **Epoch & Seed Selection Rule (Strictly on `R3 Val`, `N = 238` injections):**
   - Within each `ML-B1` training run, retain the epoch checkpoint maximizing R3 val strict-1% Top-1 recovery count ($\lvert P_{\text{rank1}} - P_{\text{true}}\rvert / P_{\text{true}} \le 0.01$, tie-breakers: `val_label_pos_top1`, then `val_candidate_auc`, then earlier epoch).
   - Across the 5 seeds `[42, 101, 202, 303, 404]` for each model family (`ML-B1`, `ML-B0`), select the winning seed on `R3 Val` maximizing strict-1% Top-1 recovery count (`k/238`), with deterministic tie-breakers:
     1. Highest R3 val candidate-level ROC-AUC (`val_candidate_auc`)
     2. Lowest R3 val loss (`ML-B1` focal+rank loss; `ML-B0` log-loss)
     3. Lowest seed integer
   - All `5` seed checkpoints + the selected artifact + `TRAIN` scaler stats are persisted under `artifacts/ml_b/` with SHA-256 digests before any R4 evaluation.
2. **Matched-FAR Threshold Rule (`B2 Calibration Controls`, `N = 539`):**
   - Star-level score for a light curve: $S_{\text{star}} = \max_{k \in \{1..5\}} p_k$ (same multi-candidate max-pool rule as `Metrics_Definitions.md`).
   - Primary quantile rule: `protocol_round`, $k_{\text{fa}} = \text{round}(539 \times \text{FAR}_{\text{target}})$ at $\text{FAR}_{\text{target}} \in \{0.01, 0.025, 0.05, 0.10\}$ ($k_{\text{fa}} = 5, 13, 27, 54$; $\tau = \text{sorted}(S_{\text{cal}})[539 - k_{\text{fa}}]$).
   - Sensitivity rule reported alongside: `v2h_floor`, $k_{\text{fa}} = \lfloor 539 \times \text{FAR}_{\text{target}} \rfloor$ ($5, 13, 26, 53$).
   - Raw ungated strict Top-1 recovery ($\lvert P_{\text{rank1}} - P_{\text{true}}\rvert / P_{\text{true}} \le 0.01$) is also reported.
   - Evaluated empirical FAR is also measured on untouched `B2_EVAL` (`500` controls) and logged on `R4_CAL` (`80`) + `R4_EVAL` (`80`) without feedback into thresholds.

---

## 6. Statistical Analysis, Holm Family & Stopping Rule

1. **Metrics & Uncertainty (`R4`, `N = 478` accepted injections across `M = 160` host stars):**
   - Recovery counts `k/478`, rates (`%`), and `2,000`-replicate host-clustered bootstrap `95%` CIs (`seed = 20261108`, cluster unit `tic_id`).
   - Paired differences ($\Delta$ in percentage points), host-clustered bootstrap `95%` CIs, discordant counts `(b, c)`, and exact two-sided McNemar `p`-values (`scipy.stats.binomtest`).
   - Re-ranking table of `ML-B1` (and `ML-B0`) vs the 4-duration BLS frontend Rank-1 (`promotions b`, `demotions c`, `net`, exact McNemar `p`), reported under strict `<= 1%` period matching applied uniformly to both frontend and CNN.
   - Per-seed variability table reporting all 5 seeds on `R3 Val` and R4 `5%` matched-FAR (for variability audit only; seed selection remains fixed by `R3 Val`).
2. **Pre-Declared Holm Families:**
   - **Primary Family B1 (`m = 7` pairwise contrasts at B2-matched `5.0%` FAR, `protocol_round`):**
     `ML-B1 vs BLS`, `ML-B1 vs TLS`, `ML-B1 vs ML-A v2`, `ML-B1 vs ML-B0`, `ML-B0 vs BLS`, `ML-B0 vs TLS`, `ML-B0 vs ML-A v2`.
   - **Secondary Multi-FAR Family B2 (`m = 28` contrasts = `4` target FAR levels $\{1\%, 2.5\%, 5\%, 10\%\} \times 7$ contrasts).**
3. **Stopping Rule (One-Shot R4 Evaluation):**
   - `R4` (`478` injections + `160` R4 controls) is evaluated **EXACTLY ONCE** after this pre-registration is committed on `release/clean-v2g` and after all R3 model selection and B2 threshold calibration are frozen.
   - The R4 evaluation script must verify `git` commit existence and unmodified checksum equality of this file (`protocols/exploratory/ML_B_Preregistration_v2p.md`) before reading any R4 file, and will refuse to run if un-committed or modified.
   - Zero re-tuning, zero architecture/feature changes, and zero seed re-selection are permitted after observing any R4 score.
