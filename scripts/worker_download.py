"""Helper worker to download candidate light curves for a slice of candidates.
Saves extracted .npz files into pilot_out/lc/ for consumption by the main QC coordinator.
"""
import argparse
import json
from pathlib import Path
import sys
import time
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tb import acquire

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-idx", type=int, required=True)
    ap.add_argument("--end-idx", type=int, required=True)
    args = ap.parse_args()

    cfg = yaml.safe_load(open("configs/pilot/pilot_real.yaml"))
    lc_dir = Path("pilot_out/lc")
    raw_dir = Path("data/raw/lightkurve")
    cand_df = pd.read_csv("targets_r3_candidates.csv")

    toi_df = pd.read_csv("data/raw/toi.csv")
    toi_col = [c for c in toi_df.columns if c.strip().lower().startswith("tic")][0]
    toi_set = set(toi_df[toi_col].dropna().astype(int))

    slice_df = cand_df.iloc[args.start_idx:args.end_idx]
    print(f"Worker [{args.start_idx}, {args.end_idx}]: processing {len(slice_df)} candidates...")

    done = 0
    for _, row in slice_df.iterrows():
        tic = int(row["tic_id"])
        cand_tmag = float(row["tmag"]) if pd.notna(row["tmag"]) else None
        is_toi = (tic in toi_set) or bool(row.get("in_toi", False))

        npz_file = lc_dir / f"TIC{tic}.npz"
        if npz_file.exists():
            continue

        if cand_tmag is None or not (8.0 <= cand_tmag <= 13.0) or is_toi or not np.isfinite(cand_tmag):
            continue

        for attempt in range(1, 4):
            try:
                d = acquire.download_star(tic, 14, cfg, raw_dir)
                if d is not None:
                    meta = {k: (None if (isinstance(v, float) and not np.isfinite(v)) else v) for k, v in d.items() if k not in ("time", "flux")}
                    np.savez(npz_file, time=d["time"], flux=d["flux"], meta=json.dumps(meta, default=str))
                    done += 1
                    print(f"Worker [{args.start_idx}-{args.end_idx}]: TIC {tic} OK ({done} saved)")
                break
            except Exception as e:
                if attempt < 3:
                    time.sleep(2.0 * attempt)

    print(f"Worker [{args.start_idx}, {args.end_idx}] FINISHED: saved {done} light curves.")

if __name__ == "__main__":
    main()
