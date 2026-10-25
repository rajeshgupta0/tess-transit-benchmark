"""Real-data pilot, run stage by stage. Each stage ends with a GATE; a failed gate exits non-zero.
  python scripts/pilot_real.py --stage env
  python scripts/pilot_real.py --stage acquire --targets targets.csv --sector 14
  python scripts/pilot_real.py --stage qc      --run-id R1
  python scripts/pilot_real.py --stage null    --run-id R1      # REAL light curves only
  python scripts/pilot_real.py --stage inject  --run-id R1      # SYNTHETIC signals on real noise
  python scripts/pilot_real.py --stage report  --run-id R1
  python scripts/pilot_real.py --stage repro   --run-id R1
Stages append to CSVs and skip stars already done, so an interrupted run resumes."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tb import tracking, acquire, qc as qcm, preprocess, rednoise, injection, search, pilot_report


def gate(name, ok, detail=""):
    print(f"[GATE] {'PASS' if ok else 'FAIL'}  {name} {detail}")
    if not ok: sys.exit(2)

def append_rows(path, rows):
    df = pd.DataFrame(rows); header = not Path(path).exists()
    df.to_csv(path, mode="a", header=header, index=False)

def done_set(path):
    return set(pd.read_csv(path).tic) if Path(path).exists() else set()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["env", "acquire", "qc", "null", "inject", "report", "repro"])
    ap.add_argument("--config", default="configs/pilot/pilot_real.yaml"); ap.add_argument("--run-id", default=None)
    ap.add_argument("--targets"); ap.add_argument("--sector", type=int); ap.add_argument("--oracle", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    A = ap.parse_args()
    cfg = yaml.safe_load(open(A.config)); OUT = Path(cfg["out_dir"]); (OUT / "lc").mkdir(parents=True, exist_ok=True)
    RAW = Path("data/raw/lightkurve"); RAW.mkdir(parents=True, exist_ok=True)
    RUN = OUT / (A.run_id or time.strftime("run-%Y%m%d-%H%M%S")); RUN.mkdir(exist_ok=True)
    CAD_D = cfg["mission"]["exptime_s"] / 86400.0

    # On Windows, force TLS to single-thread to avoid spawn-based Pool re-importing this script
    if sys.platform == "win32":
        cfg["search"]["tls_threads"] = 1

    def load_lc(tic):
        z = np.load(OUT / "lc" / f"TIC{tic}.npz", allow_pickle=True)
        return z["time"], z["flux"], json.loads(str(z["meta"]))

    def noise_of(t, f_flat):
        r = rednoise.estimate_sigma_r(f_flat, CAD_D * 1440, cfg["rednoise"]["timescales_hours"])
        return dict(sigma_w=r["sigma_w"], sigma_r=r["sigma_r"], cadence_d=CAD_D)

    def search_all(t, f, stellar):
        tb, fb = search.bin_lc(t, f, cfg["search"]["bin_minutes"]); row = {}
        b = search.run_bls(tb, fb, cfg)
        row.update(bls_score=b["score"], bls_period=b["period"], bls_runtime=b["runtime_s"], bls_n_periods=b["n_periods"])
        if cfg["search"]["run_tls"]:
            r = search.run_tls(tb, fb, cfg, stellar)
            row.update(tls_score=r["score"], tls_period=r["period"], tls_runtime=r["runtime_s"], tls_n_periods=r["n_periods"])
        return row

    def null_row(tic):
        t, f, meta = load_lc(tic)
        t, f = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])
        td, fd, _ = preprocess.detrend(t, f, cfg)                   # nulls: always detrended UNMASKED
        nz = noise_of(td, fd)
        return dict(tic=tic, sector=meta["sector"], tmag=meta["tmag"], n_points=len(td), sigma_w=nz["sigma_w"], sigma_r=nz["sigma_r"],
                    detrend_masked=False, **search_all(td, fd, meta)), (t, f, meta, nz)

    # ---------------------------------------------------------------- stages
    if A.stage == "env":
        import importlib, platform
        v = {"python": platform.python_version(), "platform": platform.platform()}
        for m in ["numpy", "scipy", "pandas", "yaml", "astropy", "lightkurve", "batman", "wotan", "transitleastsquares", "astroquery"]:
            try: v[m] = getattr(importlib.import_module(m), "__version__", "ok")
            except Exception as e: v[m] = f"MISSING ({type(e).__name__})"
        v["git"] = tracking.git_commit(); (OUT / "env.json").write_text(json.dumps(v, indent=1)); print(json.dumps(v, indent=1))
        gate("all required packages importable", not [k for k, x in v.items() if str(x).startswith("MISSING") and k != "astroquery"])

    elif A.stage == "acquire":
        tg = pd.read_csv(A.targets); sec = A.sector or cfg["selection"]["sector"]
        # Fix B: Tmag prefilter before downloading
        tmag_col = None
        for col_name in ("tmag", "Tmag", "TESSMAG"):
            if col_name in tg.columns:
                tmag_col = col_name
                break
        n_candidates = len(tg)
        if tmag_col is not None:
            tmag_series = pd.to_numeric(tg[tmag_col], errors="coerce")
            valid_tmag = tmag_series.notna() & np.isfinite(tmag_series)
            n_missing = int((~valid_tmag).sum())
            tmin = float(cfg["selection"]["tmag_min"])
            tmax = float(cfg["selection"]["tmag_max"])
            tg_filtered = tg[valid_tmag & (tmag_series >= tmin) & (tmag_series <= tmax)]
            n_passing = len(tg_filtered)
            print(f"[PREFILTER] Candidates: {n_candidates}; Missing Tmag: {n_missing}; In-range [{tmin}, {tmax}]: {n_passing}")
            tg = tg_filtered
        else:
            print(f"[PREFILTER] Warning: No Tmag column found in {A.targets}. All {n_candidates} candidates considered.")

        # Deterministic limit applied AFTER magnitude prefilter
        if A.limit: tg = tg.head(A.limit)
        print(f"[ACQUIRE] Proceeding to download up to {len(tg)} eligible targets for sector {sec}...")
        rows = []
        for tic in tg.tic_id.astype(int):
            if (OUT / "lc" / f"TIC{tic}.npz").exists(): continue
            try: d = acquire.download_star(tic, sec, cfg, RAW)
            except Exception as e: rows.append(dict(tic=tic, status=f"error:{type(e).__name__}")); continue
            if d is None: rows.append(dict(tic=tic, status="no_spoc_2min")); continue
            meta = {k: (None if (isinstance(v, float) and not np.isfinite(v)) else v) for k, v in d.items() if k not in ("time", "flux")}
            np.savez(OUT / "lc" / f"TIC{tic}.npz", time=d["time"], flux=d["flux"], meta=json.dumps(meta, default=str))
            rows.append(dict(tic=tic, status="ok"))
        if rows: append_rows(RUN / "acquire_log.csv", rows)
        import astropy, lightkurve
        man = acquire.write_manifest(RAW, dict(lightkurve=lightkurve.__version__, astropy=astropy.__version__), "data/raw/MANIFEST.json")
        n_ok = len(list((OUT / "lc").glob("*.npz")))
        gate("raw checksums unchanged", man["ok"], f"(modified={len(man['modified'])}, added={man['added']})")
        gate("at least 20 light curves downloaded", n_ok >= 20, f"(n={n_ok})")

    elif A.stage == "qc":
        tg = pd.read_csv(A.targets) if A.targets else None; toi = set(tg[tg.in_toi].tic_id.astype(int)) if tg is not None and "in_toi" in tg else set()
        rows = []
        for p in sorted((OUT / "lc").glob("TIC*.npz")):
            tic = int(p.stem[3:]); t, f, meta = load_lc(tic)
            ok, m, why = qcm.qc_star(t, f, meta.get("tmag"), cfg, in_toi=tic in toi, cadence_d=CAD_D)
            cam = meta.get("camera")
            ccd = meta.get("ccd")
            rows.append(dict(
                tic=tic, sector=meta.get("sector"),
                camera=int(cam) if cam is not None and str(cam).isdigit() else (None if cam is None else str(cam)),
                ccd=int(ccd) if ccd is not None and str(ccd).isdigit() else (None if ccd is None else str(ccd)),
                passed=ok, reasons=";".join(why), **m
            ))
        q = pd.DataFrame(rows); q.to_csv(RUN / "qc_table.csv", index=False)
        wf = q.reasons.str.split(";").explode().value_counts(); print("exclusion waterfall:\n", wf.to_string())
        print(f"passed {int(q.passed.sum())} / {len(q)}")
        
        # Fix D: Camera/CCD grouped QC analysis
        cam_summary = qcm.camera_ccd_summary(q)
        if cam_summary is not None and not cam_summary.empty:
            print("\n--- Camera / CCD QC Summary ---")
            print(cam_summary.to_string(index=False))
            # Check for low valid fraction clustering
            low_vf = q[q.reasons.str.contains("low_valid_fraction", na=False)]
            if len(low_vf) > 0:
                print(f"\nLow-valid-fraction failures ({len(low_vf)} stars) distribution by Camera/CCD:")
                print(low_vf.groupby(["camera", "ccd"], dropna=False).size().to_string())

        gate("no duplicate TIC IDs", q.tic.is_unique); gate("at least 20 stars pass QC", int(q.passed.sum()) >= 20, f"(n={int(q.passed.sum())})")

    elif A.stage == "null":
        q = pd.read_csv(RUN / "qc_table.csv"); tics = list(q[q.passed].tic)[: A.limit or None]
        path = RUN / "null_results.csv"; done = done_set(path); t0 = time.time()
        for tic in tics:
            if tic in done: continue
            row, _ = null_row(tic); append_rows(path, [row])
        n = pd.read_csv(path)
        print(n[["sigma_w", "sigma_r", "bls_score"] + (["tls_score"] if cfg["search"]["run_tls"] else [])].describe().to_string())
        print("runtime/star (s): BLS median %.1f" % n.bls_runtime.median(), "TLS median %.1f" % n.tls_runtime.median() if "tls_runtime" in n else "")
        gate("sigma_r finite for >=90% of stars", n.sigma_r.notna().mean() >= 0.9)
        gate("search scores finite", np.isfinite(n.bls_score).all())
        gate("nulls were detrended unmasked", (~n.detrend_masked.astype(bool)).all())

    elif A.stage == "inject":
        q = pd.read_csv(RUN / "qc_table.csv"); tics = list(q[q.passed].tic)[: A.limit or None]
        path = RUN / "injection_results.csv"; done = done_set(path); rej = 0
        nul = pd.read_csv(RUN / "null_results.csv").set_index("tic")
        for tic in tics:
            if tic in done or tic not in nul.index: continue
            t, f, meta = load_lc(tic); t, f = preprocess.clean(t, f, cfg["clean"]["upper_clip_sigma"])
            nz = dict(sigma_w=float(nul.loc[tic, "sigma_w"]), sigma_r=float(nul.loc[tic, "sigma_r"]), cadence_d=CAD_D)
            rng = np.random.default_rng([cfg["seed"], int(tic)]); rows = []
            for j in range(cfg["injection"]["per_star"]):
                p = injection.draw_params(rng, nz, t, cfg, dict(radius=meta.get("radius"), logg=meta.get("logg")))
                if p is None: rej += 1; continue
                fi, model = injection.inject(t, f, p, cfg["injection"]["limb_dark"])
                ok, dep = injection.verify_depth(model, p["target_depth"], cfg["injection"]["depth_tolerance"])
                if not ok: rej += 1; continue
                mask = (model < 1.0) if A.oracle else None
                td, fd, _ = preprocess.detrend(t, fi, cfg, transit_mask=mask)
                srch = search_all(td, fd, meta)
                depth_ratio = float(dep / p["target_depth"]) if p["target_depth"] > 0 else np.nan
                rows.append(dict(
                    tic=tic, synthetic=True, true_period=p["P"], t0=p["t0"], duration=p["dur"],
                    target_s_r=p["target_s_r"], target_depth=p["target_depth"], model_depth=dep,
                    depth_ratio=depth_ratio, b=p["b"], k=p["k"],
                    u1=p.get("u1", cfg["injection"]["limb_dark"][0]),
                    u2=p.get("u2", cfg["injection"]["limb_dark"][1]),
                    ld_factor=p.get("ld_factor"), mask_oracle=bool(A.oracle), **srch
                ))
            if rows: append_rows(path, rows)
        inj = pd.read_csv(path); print(f"injections kept {len(inj)}; rejected (unphysical or depth gate) {rej}")
        gate("injected depth matches request (median within tolerance)", abs((inj.model_depth / inj.target_depth).median() - 1) <= cfg["injection"]["depth_tolerance"])
        gate("all injection rows flagged synthetic", inj.synthetic.all())

    elif A.stage == "report":
        nul = pd.read_csv(RUN / "null_results.csv"); inj = pd.read_csv(RUN / "injection_results.csv")
        common = sorted(set(nul.tic) & set(inj.tic)); sp = pilot_report.split_stars(common, cfg["seed"]); sp.to_csv(RUN / "split.csv", index=False)
        gate("star-disjoint split", sp.tic_id.is_unique)
        nul, inj = nul[nul.tic.isin(common)], inj[inj.tic.isin(common)]
        lines = [f"# Pilot report ({RUN.name})", "", "REAL-data null results and SYNTHETIC-injection results are kept apart below.",
                 f"Stars: {len(common)} (split {sp.split.value_counts().to_dict()}). Pilot n is small: intervals are wide by design.", ""]
        dets = [d for d in ("bls", "tls") if f"{d}_score" in nul.columns]
        for d in dets:
            t = pilot_report.detector_tables(nul, inj, sp, d, cfg)
            lines += [f"## {d.upper()}", "### Real nulls: FAR at thresholds set on validation nulls", pd.DataFrame(t["far"]).to_markdown(index=False) if t["far"] else "n too small", "",
                      "### SYNTHETIC injections on real noise: recall (test split)", pd.DataFrame(t["recall"]).to_markdown(index=False) if t["recall"] else "n too small", "",
                      "### Real nulls: FAR at nominal SDE by sigma_r tertile (H3 preview)", pd.DataFrame(pilot_report.far_by_sigma_r(nul, d, cfg["nominal_sde"])).to_markdown(index=False), ""]
        lines += ["## Runtime and memory", f"peak RSS {tracking.peak_memory_mb():.0f} MB (this stage only)"]
        for d in dets: lines.append(f"- {d.upper()} median runtime per light curve: nulls {nul[d+'_runtime'].median():.1f} s, injected {inj[d+'_runtime'].median():.1f} s")
        (RUN / "pilot_report.md").write_text("\n".join(lines)); print("\n".join(lines))
        tracking.append_log(dict(stage="pilot_report", run=RUN.name, config_hash=tracking.config_hash(cfg), n_stars=len(common), finished=time.time()))

    elif A.stage == "repro":
        q = pd.read_csv(RUN / "qc_table.csv"); tics = list(q[q.passed].tic)[:3]; prev = pd.read_csv(RUN / "null_results.csv").set_index("tic")
        same = True
        for tic in tics:
            row, _ = null_row(tic)
            for c in ("sigma_w", "sigma_r", "bls_score", "bls_period"):
                same &= bool(np.isclose(row[c], prev.loc[tic, c], rtol=1e-9, atol=0))
        gate("rerun of 3 stars reproduces stored values", same)


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
