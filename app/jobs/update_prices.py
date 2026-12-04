"""Portföy hisseleri için Tiingo'dan geçmişi çeker, DB'ye yazar, 50/200 DMA uzaklığını yazdırır."""
import time
from datetime import date, datetime, timedelta, timezone
import httpx
from sqlalchemy import func, select

from app.db import Price, SessionLocal, init_db
from app.jobs import err, sym as _sym, syms
from app.dma import classify, distance_pct, sma
from app.portfolio import tracked_symbols
from app.providers.tiingo import RateLimited, fetch_history


def expected_last_session(now_utc: datetime) -> date:
    """Tiingo'da olması beklenen son kapanış günü. ABD kapanışı ~21:00 UTC; EOD verisi için 23:00 UTC'yi bekleriz.
    Not: resmi tatiller henüz hesaba katılmıyor (tatilde gereksiz ama zararsız bir yeniden deneme olur)."""
    d = now_utc.date() if now_utc.hour >= 23 else now_utc.date() - timedelta(days=1)
    while d.weekday() >= 5:  # Cumartesi/Pazar
        d -= timedelta(days=1)
    return d


def update(symbols: list[str]) -> list[str]:
    """Sadece verisi eksik/eski olan hisseleri çeker (Tiingo ücretsiz: ~50 istek/saat)."""
    failed = []
    target = expected_last_session(datetime.now(timezone.utc))
    with httpx.Client(timeout=30) as client, SessionLocal() as s:
        latest_by = dict(s.execute(select(Price.symbol, func.max(Price.day))
                                   .where(Price.symbol.in_(symbols)).group_by(Price.symbol)).all())
        for sym in symbols:
            latest = latest_by.get(sym)
            if latest is not None and latest >= target:
                continue
            try:
                rows = fetch_history(client, sym)
            except RateLimited as e:
                print(f"LİMİT: {_sym(sym)} ve sonrası çekilemedi: {e}")
                failed += symbols[symbols.index(sym):]
                break
            except httpx.HTTPError as e:
                print(f"HATA {_sym(sym)}: {err(e)}")
                failed.append(sym)
                continue
            have = {p.day: p for p in s.scalars(select(Price).where(Price.symbol == sym))}
            for r in rows:
                if r["day"] in have:
                    have[r["day"]].close, have[r["day"]].adj_close = r["close"], r["adj_close"]
                else:
                    s.add(Price(symbol=sym, **r))
            s.commit()
            time.sleep(0.3)
    return failed


def report(symbols: list[str]) -> None:
    print(f"{'Sembol':7}{'Fiyat':>10}{'SMA50':>10}{'%50':>8}{'SMA200':>10}{'%200':>8}  Durum")
    with SessionLocal() as s:
        rows = []
        for sym in symbols:
            ps = list(s.scalars(select(Price).where(Price.symbol == sym).order_by(Price.day)))
            closes = [p.adj_close for p in ps]
            if not closes:
                continue
            last, prev = closes[-1], closes[-2] if len(closes) > 1 else None
            a50, a200 = sma(closes, 50), sma(closes, 200)
            d50 = distance_pct(last, a50) if a50 else None
            d200 = distance_pct(last, a200) if a200 else None
            flags = []
            for n, a in ((50, a50), (200, a200)):
                k = classify(last, a, prev, sma(closes[:-1], n)) if a else None
                if k:
                    flags.append(f"{n}:{k}")
            nearest = min((abs(d) for d in (d50, d200) if d is not None), default=999)
            def fmt(v, w, p):
                return f"{v:{w}.{p}f}" if v is not None else f"{'—':>{w}}"
            rows.append((nearest,
                         f"{sym:7}{last:10.2f}{fmt(a50, 10, 2)}{fmt(d50, 8, 1)}{fmt(a200, 10, 2)}{fmt(d200, 8, 1)}  {' '.join(flags)}"))
        for _, line in sorted(rows):
            print(line)


if __name__ == "__main__":
    init_db()
    syms = tracked_symbols()
    failed = update(syms)
    print(f"Çekilemeyen: {syms(failed) if failed else 'yok'}\n")
    report(syms)
