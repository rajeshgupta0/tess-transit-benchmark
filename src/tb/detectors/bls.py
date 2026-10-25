import numpy as np
from .base import Detector

class BLS(Detector):
    name = "bls"
    def score(self, time, flux):
        from astropy.timeseries import BoxLeastSquares      # lazy import
        pg = self.cfg["period_grid"]
        periods = np.exp(np.linspace(np.log(pg["min_d"]), np.log(pg["max_d"]), 20000))
        durations = self.cfg.get("duration_range_d") or [0.04, 0.08, 0.12, 0.2]
        res = BoxLeastSquares(time, flux).power(periods, durations, objective="snr")
        p = res.power
        sde = (p.max() - p.mean()) / p.std()
        return float(sde), float(res.period[np.argmax(p)])
