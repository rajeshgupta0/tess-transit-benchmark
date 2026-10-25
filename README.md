# transit-benchmark
Controlled injection–recovery comparison of ML, TLS and BLS transit detectors on real TESS noise.
Protocol: see docs/ (Dataset Plan and Experiment Protocol; Baseline Specification Sheet).

## Layout
- `data/raw/`        original downloads. READ-ONLY, never edited (checksums in `data/raw/MANIFEST.json`).
- `data/interim/`    cleaned light curves, QC tables (re-creatable from raw).
- `data/processed/`  injected/detrended sets, split file (`split.csv`: tic_id -> train/val/test).
- `configs/baseline/`  one YAML per baseline (bls, tls, ml_a). Frozen once baseline is frozen.
- `configs/proposed/`  protocol factors (detrenders, mask/unmask, FAR targets, noise bins).
- `src/tb/`  library code: data, injection, detrend, detectors, evaluation, tracking.
- `scripts/` thin entry points (run_experiment.py, make_split.py, audit_data.py).
- `results/runs/<exp_id>/`  per-run outputs; `results/logs/experiments.jsonl` is APPEND-ONLY.
- `artifacts/<name>/<version>/`  checkpoints and fitted scalers, versioned.
- `tests/`   leakage, metric and tracking tests. Run `pytest` before any experiment.

## Rules
1. Never write into `data/raw/`.
2. A run is `python scripts/run_experiment.py --config configs/baseline/bls.yaml`. It creates a new exp_id, saves the resolved config, and appends one line to the log. Nothing is overwritten.
3. Test set is touched once per frozen config (`--final` flag, refused if the config hash already ran on test).
4. Baseline configs are not edited after freeze; the proposed protocol adds factors in `configs/proposed/`, never inside baseline code.
5. Every checkpoint/scaler is saved with the config hash and data/split version it was fit on.
