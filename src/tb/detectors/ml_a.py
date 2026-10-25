from .base import Detector

class MLA(Detector):
    """Fold + CNN on BLS top-N candidate periods; detection score = max candidate score.
    Skeleton only: fill after Phase 0 fixes N, views and framework."""
    name = "ml_a"
    def fit(self, train_curves, train_labels):
        raise NotImplementedError("implement training; fit scalers on TRAIN only and save via tracking.save_artifact")
    def score(self, time, flux):
        raise NotImplementedError
