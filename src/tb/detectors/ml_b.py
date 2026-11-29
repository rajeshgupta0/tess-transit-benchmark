"""Exploratory ML-B candidate re-ranker (flux CNN + scalar BLS periodogram features).

Pre-registered post hoc ablation in protocols/exploratory/ML_B_Preregistration_v2p.md
to test whether missing BLS power/rank/period/depth/duration/transit-count information
explains ML-A's underperformance relative to BLS and TLS.

DOES NOT modify sealed files or src/tb/detectors/ml_a.py.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn

from .ml_a import TransitCNN, phase_fold_and_bin

FEATURE_NAMES: tuple[str, ...] = (
    "sde",
    "peak_power",
    "power_ratio_top1",
    "rank",
    "log_period",
    "duration",
    "depth",
    "n_transits",
)

PREREG_SEEDS: tuple[int, ...] = (42, 101, 202, 303, 404)


def count_observed_transits(time: np.ndarray, period: float, t0: float, duration: float) -> int:
    """Count distinct transit epochs with >= 1 observed cadence within +/- 0.5*duration."""
    t = np.asarray(time, dtype=float)
    if len(t) == 0 or not np.isfinite(period) or period <= 0.0:
        return 0
    cadence_d = 120.0 / 86400.0
    half_win = max(0.5 * float(duration) / float(period), 0.5 * cadence_d / float(period))
    epoch_idx = np.floor((t - float(t0) + 0.5 * float(period)) / float(period)).astype(np.int64)
    phase = ((t - float(t0) + 0.5 * float(period)) % float(period)) / float(period) - 0.5
    in_tr = np.abs(phase) <= half_win
    if not np.any(in_tr):
        return 0
    return int(len(np.unique(epoch_idx[in_tr])))


def extract_bls_candidates_with_features(
    time: np.ndarray,
    flux: np.ndarray,
    n_candidates: int = 5,
    period_min: float = 0.5,
    period_max: float = 13.0,
    durations: list[float] | None = None,
) -> list[dict[str, float]]:
    """Deterministic BLS top-K extractor matching ml_a.extract_bls_candidates plus 8 scalar features."""
    from astropy.timeseries import BoxLeastSquares

    durs = durations or [0.04, 0.08, 0.12, 0.2]
    bls = BoxLeastSquares(time, flux)
    periods = bls.autoperiod(
        durs,
        minimum_period=period_min,
        maximum_period=period_max,
        frequency_factor=1.0,
    )
    periods = periods[(periods >= period_min) & (periods <= period_max)]
    if len(periods) == 0:
        return []

    res = bls.power(periods, durs, objective="snr")
    power = np.asarray(res.power, dtype=float)
    per_arr = np.asarray(res.period, dtype=float)
    dur_arr = np.asarray(res.duration, dtype=float)
    t0_arr = np.asarray(res.transit_time, dtype=float)
    depth_arr = np.asarray(res.depth, dtype=float)

    p_mean = float(np.mean(power))
    p_std = float(np.std(power))
    if not np.isfinite(p_std) or p_std <= 1e-12:
        p_std = 1.0

    sorted_indices = np.argsort(power)[::-1]
    selected: list[dict[str, float]] = []
    for idx in sorted_indices:
        p = float(per_arr[idx])
        if not (period_min <= p <= period_max):
            continue
        if any(abs(p - c["period"]) / c["period"] < 0.02 for c in selected):
            continue
        pk = float(power[idx])
        sde = float((pk - p_mean) / p_std)
        t0 = float(t0_arr[idx])
        dur = float(dur_arr[idx])
        depth = float(depth_arr[idx])
        top1_pow = selected[0]["peak_power"] if selected else pk
        selected.append(
            {
                "rank": float(len(selected) + 1),
                "period": p,
                "t0": t0,
                "duration": dur,
                "peak_power": pk,
                "sde": sde,
                "power_ratio_top1": float(pk / top1_pow) if top1_pow > 1e-12 else 0.0,
                "log_period": float(np.log(max(p, 1e-12))),
                "depth": depth if np.isfinite(depth) else 0.0,
                "n_transits": float(count_observed_transits(time, p, t0, dur)),
            }
        )
        if len(selected) >= n_candidates:
            break

    if not selected:
        for idx in sorted_indices:
            p = float(per_arr[idx])
            if period_min <= p <= period_max:
                pk = float(power[idx])
                t0 = float(t0_arr[idx])
                dur = float(dur_arr[idx])
                depth = float(depth_arr[idx])
                selected.append(
                    {
                        "rank": 1.0,
                        "period": p,
                        "t0": t0,
                        "duration": dur,
                        "peak_power": pk,
                        "sde": float((pk - p_mean) / p_std),
                        "power_ratio_top1": 1.0,
                        "log_period": float(np.log(max(p, 1e-12))),
                        "depth": depth if np.isfinite(depth) else 0.0,
                        "n_transits": float(count_observed_transits(time, p, t0, dur)),
                    }
                )
                break

    return selected


def candidates_to_feature_matrix(cands: list[dict[str, float]]) -> np.ndarray:
    """Convert candidate dicts to (N, 8) float32 array in FEATURE_NAMES order."""
    if not cands:
        return np.zeros((0, len(FEATURE_NAMES)), dtype=np.float32)
    return np.array([[float(c[name]) for name in FEATURE_NAMES] for c in cands], dtype=np.float32)


def fit_feature_scaler(x_train: np.ndarray) -> dict[str, Any]:
    """Fit zero-mean unit-std scaler strictly on training matrix."""
    arr = np.asarray(x_train, dtype=np.float64)
    assert arr.ndim == 2 and arr.shape[1] == len(FEATURE_NAMES)
    mu = np.mean(arr, axis=0)
    sd = np.std(arr, axis=0, ddof=0)
    sd_safe = np.where(np.isfinite(sd) & (sd > 1e-8), sd, 1.0)
    return {
        "feature_names": list(FEATURE_NAMES),
        "n_train_rows": int(arr.shape[0]),
        "mean": [float(v) for v in mu],
        "std": [float(v) for v in sd_safe],
    }


def transform_features(x: np.ndarray, scaler: dict[str, Any]) -> np.ndarray:
    """Apply fixed train-only standardization to (N, 8) feature matrix."""
    arr = np.asarray(x, dtype=np.float64)
    mu = np.asarray(scaler["mean"], dtype=np.float64)
    sd = np.asarray(scaler["std"], dtype=np.float64)
    z = (arr - mu) / sd
    return np.nan_to_num(z, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)


class TransitCNNWithBLSFeatures(nn.Module):
    """Dual-branch 1D TransitCNN with 8 standardized BLS scalar features fused in the head."""

    def __init__(
        self,
        global_bins: int = 201,
        local_bins: int = 61,
        n_bls_features: int = len(FEATURE_NAMES),
        dropout: float = 0.2,
        view_mode: str = "dual",
    ):
        super().__init__()
        self.n_bls_features = int(n_bls_features)
        self.cnn = TransitCNN(
            global_bins=global_bins,
            local_bins=local_bins,
            dropout=dropout,
            view_mode=view_mode,
        )
        # Replace linear-only head usage with fused 512 + n_bls_features head
        self.head = nn.Sequential(
            nn.Linear(512 + self.n_bls_features, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
            nn.Sigmoid(),
        )

    def get_logits(
        self,
        x_global: torch.Tensor,
        x_local: torch.Tensor,
        x_bls: torch.Tensor,
    ) -> torch.Tensor:
        """Compute pre-sigmoid logits from CNN features + standardized BLS features."""
        f_cnn = self.cnn.extract_features(x_global, x_local)
        fused = torch.cat([f_cnn, x_bls], dim=1)
        x = fused
        for layer in self.head[:-1]:
            x = layer(x)
        return x.squeeze(-1)

    def forward(
        self,
        x_global: torch.Tensor,
        x_local: torch.Tensor,
        x_bls: torch.Tensor,
        return_logits: bool = False,
    ) -> torch.Tensor:
        logits = self.get_logits(x_global, x_local, x_bls)
        if return_logits:
            return logits
        return self.head[-1](logits)


def predict_mlb1_scores(
    model: TransitCNNWithBLSFeatures,
    xg: np.ndarray,
    xl: np.ndarray,
    xf_norm: np.ndarray,
    batch_size: int = 1024,
) -> np.ndarray:
    """Predict calibrated probability scores for ML-B1 in eval mode."""
    model.eval()
    preds: list[np.ndarray] = []
    with torch.no_grad():
        for i in range(0, len(xg), batch_size):
            bg = torch.tensor(xg[i : i + batch_size], dtype=torch.float32)
            bl = torch.tensor(xl[i : i + batch_size], dtype=torch.float32)
            bf = torch.tensor(xf_norm[i : i + batch_size], dtype=torch.float32)
            p = torch.sigmoid(model(bg, bl, bf, return_logits=True)).cpu().numpy()
            preds.append(p)
    return np.concatenate(preds, axis=0) if preds else np.zeros((0,), dtype=np.float32)


def predict_mlb0_scores(model_dict: dict[str, Any], xf_norm: np.ndarray) -> np.ndarray:
    """Predict sigmoid probabilities from persisted JSON LogisticRegression parameters."""
    coef = np.asarray(model_dict["coef"], dtype=np.float64).reshape(-1)
    intercept = float(model_dict["intercept"])
    logits = np.asarray(xf_norm, dtype=np.float64) @ coef + intercept
    logits_clip = np.clip(logits, -60.0, 60.0)
    return (1.0 / (1.0 + np.exp(-logits_clip))).astype(np.float64)


def extract_views_and_features_for_lc(
    time_det: np.ndarray,
    flux_det: np.ndarray,
    n_candidates: int = 5,
    period_min: float = 0.5,
    period_max: float = 13.0,
    durations: list[float] | None = None,
    global_bins: int = 201,
    local_bins: int = 61,
) -> tuple[list[dict[str, float]], np.ndarray, np.ndarray, np.ndarray]:
    """Extract top-K BLS candidates, folded views, and (K, 8) raw BLS feature matrix."""
    cands = extract_bls_candidates_with_features(
        time_det,
        flux_det,
        n_candidates=n_candidates,
        period_min=period_min,
        period_max=period_max,
        durations=durations,
    )
    gv, lv = [], []
    for c in cands:
        g, l = phase_fold_and_bin(
            time_det,
            flux_det,
            period=c["period"],
            t0=c["t0"],
            duration=c["duration"],
            global_bins=global_bins,
            local_bins=local_bins,
        )
        gv.append(g)
        lv.append(l)
    xg = np.array(gv, dtype=np.float32) if gv else np.zeros((0, global_bins), dtype=np.float32)
    xl = np.array(lv, dtype=np.float32) if lv else np.zeros((0, local_bins), dtype=np.float32)
    xf = candidates_to_feature_matrix(cands)
    return cands, xg, xl, xf


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def json_save(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
