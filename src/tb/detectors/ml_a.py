"""Fold + CNN on BLS top-N candidate periods; detection score = max candidate score.
Implements dual-view 1D CNN (global view 201 bins, local view 61 bins) in PyTorch.
"""
import io
import json
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader

from .base import Detector
from .. import tracking


class TransitCNN(nn.Module):
    """Dual-branch 1D CNN processing global (201-bin) and local (61-bin) transit views."""

    def __init__(
        self,
        global_bins: int = 201,
        local_bins: int = 61,
        dropout: float = 0.2,
        view_mode: str = "dual",
    ):
        super().__init__()
        self.view_mode = view_mode
        self.dropout_rate = dropout
        # Global view feature extractor (full orbital phase [-0.5, 0.5])
        self.global_branch = nn.Sequential(
            nn.Conv1d(1, 16, kernel_size=5, padding=2),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            nn.MaxPool1d(2),
            nn.Conv1d(16, 32, kernel_size=5, padding=2),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.MaxPool1d(2),
            nn.AdaptiveAvgPool1d(8),
        )

        # Local view feature extractor (zoomed transit window [-2*T14, +2*T14])
        self.local_branch = nn.Sequential(
            nn.Conv1d(1, 16, kernel_size=3, padding=1),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            nn.MaxPool1d(2),
            nn.Conv1d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.MaxPool1d(2),
            nn.AdaptiveAvgPool1d(8),
        )

        # Dense classification head (32*8 + 32*8 = 512 inputs)
        self.head = nn.Sequential(
            nn.Linear(512, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
            nn.Sigmoid(),
        )

    def extract_features(self, x_global: torch.Tensor, x_local: torch.Tensor) -> torch.Tensor:
        """Extract concatenated 512-dim dual-branch feature representations."""
        if x_global.dim() == 2:
            x_global = x_global.unsqueeze(1)
        if x_local.dim() == 2:
            x_local = x_local.unsqueeze(1)

        if self.view_mode == "local_only":
            f_g = torch.zeros(x_global.size(0), 256, device=x_global.device, dtype=x_global.dtype)
            f_l = self.local_branch(x_local).view(x_local.size(0), -1)
        elif self.view_mode == "global_only":
            f_g = self.global_branch(x_global).view(x_global.size(0), -1)
            f_l = torch.zeros(x_local.size(0), 256, device=x_local.device, dtype=x_local.dtype)
        else:
            f_g = self.global_branch(x_global).view(x_global.size(0), -1)
            f_l = self.local_branch(x_local).view(x_local.size(0), -1)
        return torch.cat([f_g, f_l], dim=1)

    def get_logits(self, x_global: torch.Tensor, x_local: torch.Tensor) -> torch.Tensor:
        """Compute pre-sigmoid logits without fragile manual layer indexing."""
        feat = self.extract_features(x_global, x_local)
        x = feat
        for layer in self.head[:-1]:
            x = layer(x)
        return x.squeeze(-1)

    def forward(
        self,
        x_global: torch.Tensor,
        x_local: torch.Tensor,
        return_logits: bool = False,
    ) -> torch.Tensor:
        logits = self.get_logits(x_global, x_local)
        if return_logits:
            return logits
        return self.head[-1](logits)


def bin_series(phase: np.ndarray, flux: np.ndarray, bin_edges: np.ndarray) -> np.ndarray:
    """Bin flux by phase edges using median with linear interpolation for empty bins."""
    n_bins = len(bin_edges) - 1
    idx = np.digitize(phase, bin_edges) - 1
    binned = np.empty(n_bins, dtype=np.float32)

    for i in range(n_bins):
        m = idx == i
        if np.any(m):
            binned[i] = float(np.median(flux[m]))
        else:
            binned[i] = np.nan

    # Interpolate empty bins
    nan_mask = np.isnan(binned)
    if np.all(nan_mask):
        return np.zeros(n_bins, dtype=np.float32)
    if np.any(nan_mask):
        valid_idx = np.where(~nan_mask)[0]
        nan_idx = np.where(nan_mask)[0]
        binned[nan_mask] = np.interp(nan_idx, valid_idx, binned[~nan_mask])

    return binned


def phase_fold_and_bin(
    time: np.ndarray,
    flux: np.ndarray,
    period: float,
    t0: float,
    duration: float,
    global_bins: int = 201,
    local_bins: int = 61,
) -> tuple[np.ndarray, np.ndarray]:
    """Fold light curve and generate standardized global and local views."""
    t = np.asarray(time, dtype=float)
    f = np.asarray(flux, dtype=float)

    # Normalize flux to median 0
    f_norm = f - np.median(f)

    # Fold phase in [-0.5, 0.5]
    phase = ((t - t0 + 0.5 * period) % period) / period - 0.5

    # 1. Global View (full phase [-0.5, 0.5])
    g_edges = np.linspace(-0.5, 0.5, global_bins + 1)
    g_view = bin_series(phase, f_norm, g_edges)

    # Standardize global view
    g_std = np.std(g_view)
    if g_std > 1e-9:
        g_view = (g_view - np.median(g_view)) / g_std
    else:
        g_view = g_view - np.median(g_view)

    # 2. Local View (transit window zoomed into [-2*dur, +2*dur])
    dur_phase = max(float(duration / period), 0.005)
    win = 2.0 * dur_phase
    m_local = np.abs(phase) <= win

    if np.sum(m_local) >= 10:
        l_phase = phase[m_local] / win  # map to [-1.0, 1.0]
        l_flux = f_norm[m_local]
    else:
        # Fallback to full series if local window has insufficient points
        l_phase = phase / max(win, 0.01)
        l_flux = f_norm

    l_edges = np.linspace(-1.0, 1.0, local_bins + 1)
    l_view = bin_series(l_phase, l_flux, l_edges)

    # Standardize local view
    l_std = np.std(l_view)
    if l_std > 1e-9:
        l_view = (l_view - np.median(l_view)) / l_std
    else:
        l_view = l_view - np.median(l_view)

    return g_view, l_view


def extract_bls_candidates(
    time: np.ndarray,
    flux: np.ndarray,
    n_candidates: int = 5,
    period_min: float = 0.5,
    period_max: float = 13.0,
    durations: list[float] | None = None,
) -> list[dict]:
    """Find top distinct candidate peaks from BLS periodogram."""
    from astropy.timeseries import BoxLeastSquares

    durations = durations or [0.04, 0.08, 0.12, 0.2]
    bls = BoxLeastSquares(time, flux)
    periods = bls.autoperiod(
        durations,
        minimum_period=period_min,
        maximum_period=period_max,
        frequency_factor=1.0,
    )
    # Enforce strict period bounds on the search grid (eliminates Astropy frequency-rounding overshoot)
    periods = periods[(periods >= period_min) & (periods <= period_max)]
    if len(periods) == 0:
        return []

    res = bls.power(periods, durations, objective="snr")

    power = np.asarray(res.power)
    per_arr = np.asarray(res.period)
    dur_arr = np.asarray(res.duration)
    t0_arr = np.asarray(res.transit_time)

    sorted_indices = np.argsort(power)[::-1]
    candidates = []

    for idx in sorted_indices:
        p = float(per_arr[idx])
        # Enforce strict bounds during candidate ranking
        if not (period_min <= p <= period_max):
            continue

        # Enforce distinct period peaks (at least 2% period separation)
        if any(abs(p - c["period"]) / c["period"] < 0.02 for c in candidates):
            continue

        candidates.append(
            {
                "period": p,
                "t0": float(t0_arr[idx]),
                "duration": float(dur_arr[idx]),
                "power": float(power[idx]),
            }
        )
        if len(candidates) >= n_candidates:
            break

    # If fewer candidates found, pad with highest remaining that satisfies period bounds
    if not candidates:
        for idx in sorted_indices:
            p = float(per_arr[idx])
            if period_min <= p <= period_max:
                candidates.append(
                    {
                        "period": p,
                        "t0": float(t0_arr[idx]),
                        "duration": float(dur_arr[idx]),
                        "power": float(power[idx]),
                    }
                )
                break

    return candidates


class MLA(Detector):
    """Fold + CNN on BLS top-N candidate periods; detection score = max candidate score."""

    name = "ml_a"

    def __init__(self, cfg: dict):
        super().__init__(cfg)
        cand_cfg = cfg.get("candidates", {})
        self.n_candidates = cand_cfg.get("n", 5)

        views_cfg = cfg.get("views", {})
        self.global_bins = views_cfg.get("global_bins", 201)
        self.local_bins = views_cfg.get("local_bins", 61)

        pg = cfg.get("period_grid", {})
        self.period_min = pg.get("min_d", 0.5)
        self.period_max = pg.get("max_d", 13.0)
        self.durations = cfg.get("duration_range_d") or [0.04, 0.08, 0.12, 0.2]

        self.model = TransitCNN(global_bins=self.global_bins, local_bins=self.local_bins)
        self.fitted = False
        self.checkpoint_meta: dict = {}

        seed = cfg.get("seed", 1)
        torch.manual_seed(seed)
        np.random.seed(seed)

    def fit(
        self,
        train_curves: list[tuple[np.ndarray, np.ndarray, dict]],
        train_labels: list[int | float],
        val_curves: list[tuple[np.ndarray, np.ndarray, dict]] | None = None,
        val_labels: list[int | float] | None = None,
        split_version: str = "v1",
        epochs: int = 30,
        batch_size: int = 32,
        lr: float = 1e-3,
    ) -> "MLA":
        """Fit CNN on folded candidates. Scalers/model saved via tracking.save_artifact."""
        train_cfg = self.cfg.get("train", {})
        patience = train_cfg.get("early_stopping_patience", 20) or 20

        # Build training dataset of (global_view, local_view, label)
        x_g_list, x_l_list, y_list = [], [], []
        for (time, flux, meta), label in zip(train_curves, train_labels):
            p = meta.get("period") or meta.get("true_period") or 2.0
            t0 = meta.get("t0", float(time.min()))
            dur = meta.get("duration", 0.1)
            g, l = phase_fold_and_bin(
                time,
                flux,
                period=p,
                t0=t0,
                duration=dur,
                global_bins=self.global_bins,
                local_bins=self.local_bins,
            )
            x_g_list.append(g)
            x_l_list.append(l)
            y_list.append(float(label))

        if not x_g_list:
            raise ValueError("train_curves cannot be empty")

        x_g = torch.tensor(np.array(x_g_list), dtype=torch.float32)
        x_l = torch.tensor(np.array(x_l_list), dtype=torch.float32)
        y = torch.tensor(np.array(y_list), dtype=torch.float32)

        dataset = TensorDataset(x_g, x_l, y)
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        optimizer = optim.Adam(self.model.parameters(), lr=lr)
        criterion = nn.BCELoss()

        self.model.train()
        best_loss = float("inf")
        patience_counter = 0

        for _ in range(epochs):
            total_loss = 0.0
            for bg, bl, by in loader:
                optimizer.zero_grad()
                pred = self.model(bg, bl)
                loss = criterion(pred, by)
                loss.backward()
                optimizer.step()
                total_loss += float(loss.item()) * len(by)

            avg_loss = total_loss / len(dataset)
            if avg_loss < best_loss:
                best_loss = avg_loss
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    break

        self.fitted = True
        self.model.eval()

        # Save model artifact
        buffer = io.BytesIO()
        torch.save(self.model.state_dict(), buffer)
        cfg_hash = tracking.config_hash(self.cfg)
        version = f"weights-{cfg_hash[:8]}"
        tracking.save_artifact(
            buffer.getvalue(),
            name="ml_a",
            version=version,
            cfg_hash=cfg_hash,
            split_version=split_version,
        )

        return self

    def load_artifact(self, artifact_path: str | Path) -> "MLA":
        """Load fitted weights from artifact directory or file.
        Supports both legacy raw state_dict checkpoints and packaged checkpoints.
        """
        p = Path(artifact_path)
        if p.is_dir():
            p = p / "artifact.bin"
        if not p.exists():
            raise FileNotFoundError(f"Checkpoint file not found: {p}")

        data = torch.load(p, map_location="cpu", weights_only=True)
        if isinstance(data, dict) and "model_state_dict" in data:
            state_dict = data["model_state_dict"]
            self.checkpoint_meta = {k: v for k, v in data.items() if k != "model_state_dict"}
        else:
            state_dict = data
            self.checkpoint_meta = {}

        self.model.load_state_dict(state_dict)
        self.model.eval()
        self.fitted = True
        return self

    def score(self, time: np.ndarray, flux: np.ndarray) -> tuple[float, float]:
        """Return (max_candidate_cnn_score, best_period_days)."""
        candidates = extract_bls_candidates(
            time,
            flux,
            n_candidates=self.n_candidates,
            period_min=self.period_min,
            period_max=self.period_max,
            durations=self.durations,
        )

        views_g, views_l = [], []
        for cand in candidates:
            g, l = phase_fold_and_bin(
                time,
                flux,
                period=cand["period"],
                t0=cand["t0"],
                duration=cand["duration"],
                global_bins=self.global_bins,
                local_bins=self.local_bins,
            )
            views_g.append(g)
            views_l.append(l)

        xg = torch.tensor(np.array(views_g), dtype=torch.float32)
        xl = torch.tensor(np.array(views_l), dtype=torch.float32)

        self.model.eval()
        with torch.no_grad():
            scores = self.model(xg, xl).numpy()

        best_idx = int(np.argmax(scores))
        best_score = float(scores[best_idx])
        best_period = float(candidates[best_idx]["period"])

        return best_score, best_period
