"""Cuma kapanışından sonra haftalık sektör raporu (Telegram). Cumartesi sabahı çalışır; hafta başına bir kez.

Kullanım:  python -m app.jobs.weekly_sectors            (gönderir)
           python -m app.jobs.weekly_sectors --dry-run  (sadece yazdırır)
"""
import sys
import time
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from app.alert_log import log_sent
from app.db import News, SentAlert, SessionLocal, init_db
from app.jobs import body, err, sym as _sym
from app.jobs.morning_news import LIMIT, split_messages, visible_len
from app.news_digest import NewsRow, agenda_label, is_macro, top_stories
from app.portfolio import load_positions
from app.providers.tiingo import RateLimited, fetch_history
from app.series import load_all_series
from app.telegram import send_message
from app.weekly_report import INDEXES, SECTORS, format_report, week_bounds, weekly_pct

KEY = "@SEKTOR"


def run(dry_run: bool = False) -> None:
    init_db()
    sectors, week_end = [], None
    with httpx.Client(timeout=30) as client:
        for sym, name in SECTORS:
            try:
                h = fetch_history(client, sym, days=21)
            except RateLimited:
                # Tiingo saatlik sınırı: eksik raporla gitme; ikinci deneme (2 saat sonra) gönderir
                print("Tiingo limiti doldu; rapor sonraki denemede gönderilecek.")
                return
            except httpx.HTTPError as e:
                print(f"HATA {_sym(sym)}: {err(e)}")
                continue
            p = weekly_pct([x["day"] for x in h], [x["adj_close"] for x in h])
            if p is not None:
                sectors.append((sym, name, p))
                week_end = max(week_end or h[-1]["day"], h[-1]["day"])
            time.sleep(1)
    holdings = load_positions()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        series = load_all_series(s, [h.symbol for h in holdings] + [i for i, _ in INDEXES])
        week_end = week_end or max((x.days[-1] for x in series.values() if x.days), default=None)
        if week_end is None:
            print("Veri yok.")
            return
        key = f"Haftalık sektör raporu {week_end:%d.%m.%Y}"
        if s.scalar(select(SentAlert.id).where(SentAlert.source == "weekly", SentAlert.text == key)):
            print("Bu hafta gönderildi.")
            return
        indexes = [(n, p) for i, n in INDEXES if (p := weekly_pct(series[i].days, series[i].closes)) is not None]
        start = end = 0.0
        movers = []
        for h in holdings:
            ser = series[h.symbol]
            b = week_bounds(ser.days)
            if not b or ser.days[b[1]] != week_end:
                continue
            start += ser.closes[b[0]] * h.shares
            end += ser.closes[b[1]] * h.shares
            movers.append((h.symbol, (ser.closes[b[1]] / ser.closes[b[0]] - 1) * 100))
        portfolio = ((end / start - 1) * 100, sorted(movers, key=lambda m: -m[1])) if start else None
        rows = [NewsRow(n.symbol, n.headline, n.url, n.source, n.published_at, n.status)
                for n in s.scalars(select(News).where(News.published_at >= now - timedelta(days=7)))]
        macro = top_stories(rows, lambda r: "Makro" if is_macro(r) else None, total=8, per_label=8)
        agenda = top_stories([r for r in rows if r.symbol != "@FED"], lambda r: agenda_label(r.headline),
                             total=10, per_label=2)
        msg = format_report(week_end, sectors, indexes, portfolio, macro, agenda)
        head, rest = msg.split("\n", 1)
        parts = [msg] if visible_len(msg) <= LIMIT else split_messages(head, [("", rest.split("\n"))], "")
        for part in parts:
            print(body(part))
            if not dry_run:
                send_message(part)
        if not dry_run:
            log_sent(s, "weekly", [(KEY, key)])
            s.commit()


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv)
