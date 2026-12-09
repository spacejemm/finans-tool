"""DMA uyarı kararları: neyin anında gönderileceği ve tekrarın engellenmesi."""
from dataclasses import dataclass
from datetime import date

from app.dma import classify, distance_pct, sma

WINDOWS = (50, 200)
REARM_PCT = 7.0  # fiyat ortalamadan bu kadar uzaklaşınca 'kritik' uyarısı yeniden kurulur
INSTANT = {"critical", "cross_up", "cross_down"}
LIVE_CROSS_MIN_PCT = 1.0  # seans içinde kesişme ancak fiyat ortalamayı bu kadar geçmişse anında gider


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


def instant_in_session(sig: Signal | None) -> bool:
    """Seans içinde anında gönderilebilir mi? Sadece net kesişmeler (|uzaklık| >= LIVE_CROSS_MIN_PCT).
    'Kritik' ve kıl payı kesişmeler gün içinde gidip gelir; kapanış sonrası tek mesaja bırakılır
    (durum değiştirilmez, kapanışta hâlâ geçerliyse orada gönderilir)."""
    return bool(sig and sig.kind in ("cross_up", "cross_down") and abs(sig.distance) >= LIVE_CROSS_MIN_PCT)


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
