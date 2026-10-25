from abc import ABC, abstractmethod

class Detector(ABC):
    """Every detector (baseline or proposed variant) returns (score, period) for a light curve.
    Higher score = more transit-like. Thresholds are set outside, on validation nulls."""
    name = "base"

    def __init__(self, cfg: dict):
        self.cfg = cfg

    def fit(self, train_curves, train_labels):    # classical detectors: no-op
        return self

    @abstractmethod
    def score(self, time, flux) -> tuple[float, float]:
        """Return (detection_score, best_period_days)."""
