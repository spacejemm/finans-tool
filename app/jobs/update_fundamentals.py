"""Portföy ve takip listesi için temel metrikleri (P/E, Forward P/E, PEG, gelir büyümesi, 52H zirve,
piyasa değeri) Finnhub'tan çeker. Günde bir kez yeterli; ~113 sembol ≈ 2 dk (ücretsiz katman ~60 çağrı/dk).

Kullanım:  python -m app.jobs.update_fundamentals
"""
import time
from datetime import datetime, timezone

import httpx

from app.jobs import err, sym as _sym, syms
from app.db import Fundamental, SessionLocal, init_db
from app.portfolio import tracked_symbols
from app.providers.finnhub import metrics

PAUSE = 1.1


def update(symbols: list[str]) -> list[str]:
    failed = []
    with httpx.Client(timeout=30) as client, SessionLocal() as s:
        for sym in symbols:
            try:
                m = metrics(client, sym)
            except httpx.HTTPError as e:
                print(f"HATA {_sym(sym)}: {err(e)}")
                failed.append(sym)
                continue
            finally:
                time.sleep(PAUSE)
            s.merge(Fundamental(symbol=sym, fetched_at=datetime.now(timezone.utc).replace(tzinfo=None), **m))
            s.commit()
    return failed


if __name__ == "__main__":
    init_db()
    print("Çekilemeyen:", syms(update(tracked_symbols())) or "yok")
