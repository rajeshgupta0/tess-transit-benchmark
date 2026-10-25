# Real-data pilot runbook (run on your machine; ~100 stars, one sector)

## 0. Environment
    conda env create -f environment.yml && conda activate transit-benchmark
    pip install -e .
    pytest                                   # all tests must pass before touching data
    python scripts/pilot_real.py --stage env # GATE: required packages importable

## 1. Targets (REAL data)
    python scripts/make_targets.py --ra <RA> --dec <DEC> --radius-deg 6 --n 400 --toi toi.csv --out targets.csv
    # toi.csv: download the TOI table from ExoFOP yourself (needs a 'TIC ID' column). Pick a sky position inside the chosen sector.

## 2. Acquire -> QC -> null -> inject -> report -> repro   (use ONE run id throughout)
    python scripts/pilot_real.py --stage acquire --targets targets.csv --sector <S> --run-id R1
    python scripts/pilot_real.py --stage qc      --targets targets.csv --run-id R1
    python scripts/pilot_real.py --stage null    --run-id R1      # real light curves only, detrended unmasked
    python scripts/pilot_real.py --stage inject  --run-id R1      # SYNTHETIC transits on real noise (add --oracle for the masked upper bound, in a separate run id)
    python scripts/pilot_real.py --stage report  --run-id R1
    python scripts/pilot_real.py --stage repro   --run-id R1
Each stage prints GATE PASS/FAIL and exits non-zero on FAIL. Do not continue past a FAIL.
Start with `--limit 5` on null and inject to check runtime (TLS is slow) before the full set.

## 3. What to send back
pilot_out/R1/pilot_report.md, qc_table.csv, null_results.csv, injection_results.csv, pilot_out/env.json, data/raw/MANIFEST.json.

## 4. What the pilot can and cannot tell you
- Can: pipeline correctness on real light curves, runtime per detector, sigma_r distribution, injection depth check, FAR/recall code path.
- Cannot: any final claim. n is small, thresholds come from few validation nulls, and the CIs will be wide.
- Real nulls and synthetic injections are in separate tables; never mix them in one number.
