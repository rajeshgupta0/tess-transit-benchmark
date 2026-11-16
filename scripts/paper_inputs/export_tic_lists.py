#!/usr/bin/env python3
"""
scripts/paper_inputs/export_tic_lists.py

Exports standardized TIC lists for all cohorts:
- tic_lists/r3_targets.csv (TIC, sector, role: train_host, val_host, test_host, val_control, test_control)
- tic_lists/sector15_targets.csv (TIC, sector, role: injection_host, control)
- tic_lists/b2_controls.csv (TIC, sector, role: calibration_control, evaluation_control)
- tic_lists/r4_cohort.csv (TIC, sector, role: injection_host, calibration_control, evaluation_control)
"""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "tic_lists"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def export_r3():
    # 400 injection hosts
    df_hosts = pd.read_csv(ROOT / "targets_r3_split.csv")
    host_rows = []
    for _, r in df_hosts.iterrows():
        role = f"{r['split']}_host"
        host_rows.append({
            "tic_id": int(r["tic_id"]),
            "sector": int(r["sector"]) if "sector" in r and pd.notna(r["sector"]) else 14,
            "role": role
        })

    # 80 validation controls
    df_val_ctrl = pd.read_csv(ROOT / "pilot_out" / "R3" / "validation_null_results_0.5d.csv")
    ctrl_rows = []
    for _, r in df_val_ctrl.iterrows():
        ctrl_rows.append({
            "tic_id": int(r["tic"]),
            "sector": int(r["sector"]) if "sector" in r and pd.notna(r["sector"]) else 14,
            "role": "val_control"
        })

    # 80 test controls
    df_test_ctrl = pd.read_csv(ROOT / "pilot_out" / "R3" / "ml_a_test_null_results.csv")
    for _, r in df_test_ctrl.iterrows():
        ctrl_rows.append({
            "tic_id": int(r["tic"]),
            "sector": 14,
            "role": "test_control"
        })

    df_r3 = pd.DataFrame(host_rows + ctrl_rows)
    out_p = OUT_DIR / "r3_targets.csv"
    df_r3.to_csv(out_p, index=False)
    print(f"Exported {len(df_r3)} R3 targets to {out_p.name} (400 hosts + 160 controls)")

def export_s15():
    df_inj = pd.read_csv(ROOT / "pilot_out" / "P3_independent_cohort" / "bls_injection_results.csv")
    inj_tics = sorted(df_inj["tic"].unique())
    inj_rows = [{"tic_id": int(t), "sector": 15, "role": "injection_host"} for t in inj_tics]

    df_ctrl = pd.read_csv(ROOT / "pilot_out" / "P3_independent_cohort" / "bls_control_results.csv")
    ctrl_tics = sorted(df_ctrl["tic"].unique())
    ctrl_rows = [{"tic_id": int(t), "sector": 15, "role": "control"} for t in ctrl_tics]

    df_s15 = pd.DataFrame(inj_rows + ctrl_rows)
    out_p = OUT_DIR / "sector15_targets.csv"
    df_s15.to_csv(out_p, index=False)
    print(f"Exported {len(df_s15)} Sector 15 targets to {out_p.name} ({len(inj_rows)} hosts + {len(ctrl_rows)} controls)")

def export_b2():
    df_cal = pd.read_csv(ROOT / "reports" / "b2_calibration_manifest_remediated.csv")
    cal_rows = [{"tic_id": int(r["tic_id"]), "sector": int(r["sector"]), "role": "calibration_control"} for _, r in df_cal.iterrows()]

    df_eval = pd.read_csv(ROOT / "reports" / "b2_evaluation_manifest_remediated.csv")
    eval_rows = [{"tic_id": int(r["tic_id"]), "sector": int(r["sector"]), "role": "evaluation_control"} for _, r in df_eval.iterrows()]

    df_b2 = pd.DataFrame(cal_rows + eval_rows)
    out_p = OUT_DIR / "b2_controls.csv"
    df_b2.to_csv(out_p, index=False)
    print(f"Exported {len(df_b2)} B2 controls to {out_p.name} ({len(cal_rows)} cal + {len(eval_rows)} eval)")

def export_r4():
    df_r4 = pd.read_csv(ROOT / "r4_target_manifest.csv")
    rows = []
    for _, r in df_r4.iterrows():
        rows.append({
            "tic_id": int(r["tic_id"]),
            "sector": int(r["sector"]),
            "role": str(r["acquisition_role"])
        })
    df_out = pd.DataFrame(rows)
    out_p = OUT_DIR / "r4_cohort.csv"
    df_out.to_csv(out_p, index=False)
    print(f"Exported {len(df_out)} R4 cohort targets to {out_p.name}")

if __name__ == "__main__":
    export_r3()
    export_s15()
    export_b2()
    export_r4()
