"""python scripts/make_split.py manifest.csv  -> data/processed/split.csv (refuses to overwrite)."""
import sys, yaml, pandas as pd
from pathlib import Path
from tb.splits import make_split
cfg = yaml.safe_load(open("configs/proposed/protocol.yaml"))
ids = pd.read_csv(sys.argv[1])["tic_id"].tolist()
out = Path("data/processed/split.csv")
assert not out.exists(), "split.csv exists; create split_v2.csv instead of overwriting"
make_split(ids, {k: cfg["split"][k] for k in ("train", "val", "test")}, seed=1234).to_csv(out, index=False)
