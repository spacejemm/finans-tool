"""Finnhub'tan canlı fiyatları çeker ve DB'ye yazar.

Finnhub ücretsiz: ~60 çağrı/dk. Saniyede en fazla 1 istek atılır; son MAX_AGE saniyede çekilmiş fiyat
tekrar çekilmez (panel döngüsü ve uyarı işi aynı anda çalışsa da limit aşılmasın diye). 429 gelirse durulur.
"""
import time
from datetime import datetime, timedelta, timezone
import httpx

from app.jobs import err, sym as _sym, syms
from app.db import Quote, SessionLocal, init_db
from app.portfolio import tracked_symbols
from app.providers.finnhub import quote

PAUSE = 1.05
MAX_AGE = 55


def refresh(symbols: list[str]) -> list[str]:
    failed = []
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with httpx.Client(timeout=15) as client, SessionLocal() as s:
        for i, sym in enumerate(symbols):
            old = s.get(Quote, sym)
            if old and old.fetched_at and now - old.fetched_at < timedelta(seconds=MAX_AGE):
                continue
            try:
                q = quote(client, sym)
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    print(f"Finnhub limiti doldu; {_sym(sym)} ve sonrası bu tur atlandı.")
                    failed += symbols[i:]
                    break
                print(f"HATA quote {_sym(sym)}: {e.response.status_code}")
                failed.append(sym)
                continue
            except httpx.HTTPError as e:
                print(f"HATA quote {_sym(sym)}: {err(e)}")
                failed.append(sym)
                continue
            if q:
                s.merge(Quote(symbol=sym, price=q["price"], prev_close=q["prev_close"],
                              ts=q["ts"].replace(tzinfo=None),
                              fetched_at=datetime.now(timezone.utc).replace(tzinfo=None)))
                s.commit()
            time.sleep(PAUSE)
    return failed


if __name__ == "__main__":
    init_db()
    print("Çekilemeyen:", syms(refresh(tracked_symbols())) or "yok")
