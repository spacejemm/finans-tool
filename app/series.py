"""Bir hisse için fiyat serisi: tamamlanmış günlük kapanışlar (Tiingo) + varsa bugünün canlı fiyatı (Finnhub).

Canlı fiyat, son kayıtlı kapanıştan SONRAKİ bir seans gününe aitse seriye geçici bugünkü mum olarak eklenir;
böylece SMA ve uzaklık anlık fiyatla hesaplanır (grafik platformlarındaki günlük SMA ile aynı mantık).
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from sqlalchemy import select

from app.db import Price, Quote
from app.market import ny_date


@dataclass
class Series:
    days: list[date]
    closes: list[float]          # düzeltilmiş kapanışlar (+ varsa canlı fiyat)
    live: bool                   # son eleman canlı fiyat mı
    live_ts: datetime | None     # canlı fiyatın zamanı (UTC, tz'li)
    prev_close_raw: float | None # günlük % için önceki ham kapanış

    @property
    def price(self) -> float | None:
        return self.closes[-1] if self.closes else None


def merge(days: list[date], closes: list[float], q_price: float | None, q_ts: datetime | None,
          q_prev: float | None, last_raw: float | None) -> Series:
    if q_price is not None and q_ts is not None and days and ny_date(q_ts) > days[-1]:
        return Series(days + [ny_date(q_ts)], closes + [q_price], True, q_ts, q_prev or last_raw)
    prev_raw = None
    return Series(days, closes, False, None, prev_raw)


def load_series(s, symbol: str) -> Series:
    return load_all_series(s, [symbol])[symbol]


def load_all_series(s, symbols: list[str]) -> dict[str, Series]:
    """Tüm semboller için iki toplu sorgu (uzak veritabanında sembol başına gidiş-dönüşten kaçınır)."""
    by_sym: dict[str, list[Price]] = defaultdict(list)
    for p in s.scalars(select(Price).where(Price.symbol.in_(symbols)).order_by(Price.symbol, Price.day)):
        by_sym[p.symbol].append(p)
    quotes = {q.symbol: q for q in s.scalars(select(Quote).where(Quote.symbol.in_(symbols)))}
    return {sym: _build(by_sym[sym], quotes.get(sym)) for sym in symbols}


def _build(prices: list[Price], q: Quote | None) -> Series:
    days, closes = [p.day for p in prices], [p.adj_close for p in prices]
    q_ts = q.ts.replace(tzinfo=timezone.utc) if q else None
    ser = merge(days, closes, q.price if q else None, q_ts, q.prev_close if q else None,
                prices[-1].close if prices else None)
    if not ser.live and len(prices) > 1:
        ser.prev_close_raw = prices[-2].close
    return ser
