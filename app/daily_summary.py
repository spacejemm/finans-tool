"""Gün sonu portföy özeti: toplam değer ve günlük değişim, endeks kıyası (SPY/QQQ), en çok yükselen/düşen.
Kapanış sonrası turda DMA uyarılarıyla aynı mesajda gider; günde bir kez (sent_alerts ile)."""
from datetime import date

from sqlalchemy import select

from app.db import SentAlert
from app.dma import distance_pct
from app.portfolio_view import Row
from app.telegram import esc

INDEXES = (("SPY", "S&P 500"), ("QQQ", "Nasdaq 100"))
KEY = "@PORTFOY"


def already_sent(s, day: date) -> bool:
    return s.scalar(select(SentAlert.id).where(SentAlert.source == "summary", SentAlert.symbol == KEY,
                                               SentAlert.text == key_text(day))) is not None


def key_text(day: date) -> str:
    return f"Gün sonu özeti {day:%d.%m.%Y}"


def _usd(v: float) -> str:
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f}"


def _day_usd(r: Row) -> float:
    return r.value - r.value / (1 + r.day_pct / 100)


def format_summary(day: date, rows: list[Row], index_pct: dict[str, float]) -> str | None:
    rows = [r for r in rows if r.value and r.day_pct is not None]
    if not rows:
        return None
    total = sum(r.value for r in rows)
    change = sum(_day_usd(r) for r in rows)
    pct = change / (total - change) * 100 if total != change else 0.0
    lines = [f"<b>🌙 finanstool · Gün sonu</b>", f"<i>{day:%d.%m.%Y} ABD kapanışı</i>", "",
             f"<b>Portföy</b> ${total:,.0f} · bugün {_usd(change)} ({pct:+.2f}%)"]
    idx = [f"{esc(name)} {index_pct[sym]:+.2f}%" for sym, name in INDEXES if sym in index_pct]
    if idx:
        lines.append("Kıyas: " + " · ".join(idx))
    ranked = sorted(rows, key=lambda r: r.day_pct, reverse=True)
    fmt = lambda r: f"{esc(r.symbol)} {r.day_pct:+.1f}% ({_usd(_day_usd(r))})"  # noqa: E731
    up = [r for r in ranked if r.day_pct > 0][:3]
    down = [r for r in reversed(ranked) if r.day_pct < 0][:3]
    if up:
        lines.append("📈 " + " · ".join(fmt(r) for r in up))
    if down:
        lines.append("📉 " + " · ".join(fmt(r) for r in down))
    lines += ["", "<i>Kaynak: Tiingo günlük kapanış; değişim önceki kapanışa göre</i>"]
    return "\n".join(lines)


def index_changes(all_series: dict) -> dict[str, float]:
    out = {}
    for sym, _ in INDEXES:
        ser = all_series.get(sym)
        if ser and ser.closes and ser.prev_close_raw:
            out[sym] = distance_pct(ser.price, ser.prev_close_raw)
    return out
