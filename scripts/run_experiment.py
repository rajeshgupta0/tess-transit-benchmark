"""python scripts/run_experiment.py --config configs/baseline/bls.yaml [--final]
Creates a new run directory, saves the resolved config, appends one line to the log."""
import argparse, json, time, yaml
from tb import tracking

ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True)
ap.add_argument("--final", action="store_true", help="evaluate on the test split (once per config hash)")
ap.add_argument("--tag", default="")
a = ap.parse_args()

cfg = yaml.safe_load(open(a.config)); cfg["_config_file"] = a.config
h = tracking.config_hash(cfg)
if a.final and tracking.test_already_used(h):
    raise SystemExit(f"test split already used for config {h}; change the config or justify a new test run")
run = tracking.new_run(cfg, tag=a.tag)
split = "test" if a.final else "val"
# TODO: load split.csv, load light curves for `split`, run detector, compute metrics via tb.evaluation
metrics = {}                                   # fill with recall/FAR tables
(run["dir"] / "metrics.json").write_text(json.dumps(metrics, indent=2))
tracking.append_log({**run["meta"], "split": split, "finished": time.time(), "metrics_file": str(run["dir"] / "metrics.json")})
print("run", run["meta"]["exp_id"])
