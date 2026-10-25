from .base import Detector

class TLS(Detector):
    name = "tls"
    def score(self, time, flux):
        from transitleastsquares import transitleastsquares   # lazy import
        pg = self.cfg["period_grid"]
        r = transitleastsquares(time, flux).power(period_min=pg["min_d"], period_max=pg["max_d"], show_progress_bar=False)
        return float(r.SDE), float(r.period)
