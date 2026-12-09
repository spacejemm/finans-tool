"""Bilanço takvimini Finnhub'tan günceller; 14/7/5/3/1 gün kala tek Telegram mesajında uyarır.
Günde bir kez çalışması yeterli (örn. 09:00 TSİ).

Kullanım:  python -m app.jobs.check_earnings            (gönderir)
           python -m app.jobs.check_earnings --dry-run  (sadece yazdırır, durumu değiştirmez)
"""
import sys
import time
from datetime import datetime, timezone

import httpx
from sqlalchemy import select

from app.alert_log import log_sent
from app.jobs import body, err, sym as _sym, syms
from app.db import Earnings, EarningsAlert, SessionLocal, init_db
from app.earnings import Upcoming, due_tiers, format_message, tier_to_send
from app.market import ny_now, tr_time
from app.portfolio import load_watchlist, tracked_symbols
from app.providers.finnhub import next_earnings
from app.telegram import send_message

FINNHUB_PAUSE = 1.1  # ücretsiz katman: ~60 çağrı/dk


def run(dry_run: bool = False) -> None:
    init_db()
    symbols = tracked_symbols()
    watch = frozenset(load_watchlist())
    now = datetime.now(timezone.utc)
    today = ny_now(now).date()
    items, changed, failed = [], [], []
    with httpx.Client(timeout=30) as client, SessionLocal() as s:
        for sym in symbols:
            try:
                e = next_earnings(client, sym, today)
            except httpx.HTTPError as ex:
                print(f"HATA {_sym(sym)}: {err(ex)}")
                failed.append(sym)
                continue
            finally:
                time.sleep(FINNHUB_PAUSE)
            row = s.get(Earnings, sym) or Earnings(symbol=sym)
            sent = set(s.scalars(select(EarningsAlert.tier).where(
                EarningsAlert.symbol == sym, EarningsAlert.day == row.day))) if row.day else set()
            # Uyarısı gönderilmiş bir bilançonun tarihi kaydıysa haber ver
            if e and row.day and row.day >= today and e["day"] != row.day and sent:
                changed.append((sym, row.day, e["day"]))
            if not dry_run:
                row.day = e["day"] if e else None
                for k in ("hour", "quarter", "year", "eps_est", "rev_est"):
                    setattr(row, k, (e or {}).get(k, "" if k == "hour" else None))
                row.fetched_at = now.replace(tzinfo=None)
                s.merge(row)
            if not e:
                continue
            left = (e["day"] - today).days
            sent = set(s.scalars(select(EarningsAlert.tier).where(
                EarningsAlert.symbol == sym, EarningsAlert.day == e["day"])))
            tier = tier_to_send(left, sent)
            if tier is None:
                continue
            items.append((Upcoming(sym, **e), left))
            if not dry_run:
                for t in due_tiers(left):
                    if t not in sent:
                        s.add(EarningsAlert(symbol=sym, day=e["day"], tier=t))
        if items or changed:
            msg = format_message(items, changed, tr_time(now), watch)
            print(body(msg))
            if not dry_run:
                # sesli: portföyde yarın bilanço ya da tarih değişikliği; uzak hatırlatmalar ve takip listesi sessiz
                loud = (any(left <= 1 and u.symbol not in watch for u, left in items)
                        or any(sym not in watch for sym, _, _ in changed))
                send_message(msg, loud=loud)  # gönderim başarısızsa commit yok, sonraki çalıştırmada tekrar denenir
                log_sent(s, "earnings",
                         [(u.symbol, f"Bilanço {u.day:%d.%m}, {left} gün kaldı") for u, left in items]
                         + [(sym, f"Bilanço tarihi değişti: {old:%d.%m} → {new:%d.%m}") for sym, old, new in changed])
        else:
            print("Gönderilecek bilanço uyarısı yok.")
        if not dry_run:
            s.commit()
    if failed:
        print(f"Uyarı: bilanço verisi çekilemeyen hisseler: {syms(failed)}")


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv)
