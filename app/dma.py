"""Günlük ortalama (SMA) hesabı ve yaklaşma/kesişme sınıflandırması."""
from dataclasses import dataclass


def sma(closes: list[float], window: int) -> float | None:
    if len(closes) < window:
        return None
    return sum(closes[-window:]) / window


def distance_pct(price: float, average: float) -> float:
    """Fiyatın ortalamaya uzaklığı (%). Pozitif: ortalamanın üstünde."""
    return (price - average) / average * 100


@dataclass(frozen=True)
class Thresholds:
    approaching: float = 5.0  # %5 -> günlük özete
    critical: float = 2.0     # %2 -> anında


def classify(price: float, average: float, prev_price: float | None = None,
             prev_average: float | None = None, t: Thresholds = Thresholds()) -> str | None:
    """'cross_up', 'cross_down', 'critical', 'approaching' veya None döner.
    Kesişme: önceki gün fiyat önceki günün ortalamasının bir tarafında, bugün bugünün ortalamasının öbür tarafında."""
    if prev_price is not None and prev_average is not None:
        if prev_price < prev_average and price >= average:
            return "cross_up"
        if prev_price > prev_average and price <= average:
            return "cross_down"
    d = abs(distance_pct(price, average))
    if d <= t.critical:
        return "critical"
    if d <= t.approaching:
        return "approaching"
    return None
