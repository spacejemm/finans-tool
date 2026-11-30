"""DMA uyarı kararları: neyin anında gönderileceği ve tekrarın engellenmesi."""
from dataclasses import dataclass
from datetime import date

from app.dma import classify, distance_pct, sma

WINDOWS = (50, 200)
REARM_PCT = 7.0  # fiyat ortalamadan bu kadar uzaklaşınca 'kritik' uyarısı yeniden kurulur
INSTANT = {"critical", "cross_up", "cross_down"}


@dataclass
class Signal:
    symbol: str
    window: int
    kind: str          # approaching | critical | cross_up | cross_down
    price: float
    average: float
    distance: float    # % (pozitif: ortalamanın üstünde)
    day: date          # kapanış günü


@dataclass
class State:
    armed: bool = True             # 'kritik' uyarısı gönderilebilir mi
    last_cross_day: date | None = None


def signals_for(symbol: str, days: list[date], closes: list[float]) -> list[Signal]:
    """Düzeltilmiş kapanışlardan (eskiden yeniye) sinyalleri üretir."""
    if len(closes) < 2:
        return []
    out = []
    price, prev = closes[-1], closes[-2]
    for w in WINDOWS:
        avg = sma(closes, w)
        if avg is None:
            continue
        kind = classify(price, avg, prev, sma(closes[:-1], w))
        if kind:
            out.append(Signal(symbol, w, kind, price, avg, distance_pct(price, avg), days[-1]))
    return out


def decide(state: State, sig: Signal | None, distance: float | None) -> tuple[bool, State]:
    """(gönderilsin mi, yeni durum). sig None ise sadece yeniden kurma kontrolü yapılır."""
    new = State(state.armed, state.last_cross_day)
    send = False
    if sig and sig.kind in ("cross_up", "cross_down"):
        if new.last_cross_day != sig.day:
            send, new.last_cross_day, new.armed = True, sig.day, False
    elif sig and sig.kind == "critical":
        if new.armed:
            send, new.armed = True, False
    if distance is not None and abs(distance) > REARM_PCT:
        new.armed = True
    return send, new
