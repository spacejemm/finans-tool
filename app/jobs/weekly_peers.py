"""Haftalık bağlantılı şirket taraması (Pazartesi sabahı): bu hafta bilanço açıklayan rakipleri butonlu mesajla önerir.

Kullanım:  python -m app.jobs.weekly_peers            (gönderir)
           python -m app.jobs.weekly_peers --dry-run  (yazdırır; gönderilmez, öneri kaydedilmez)
           python -m app.jobs.weekly_peers --dry-run --week 2026-12-07  (başka bir haftayı dener)
"""
import sys
import time
from datetime import date, datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from app.db import CompanyInfo, Peer, SessionLocal, Suggestion, init_db
from app.jobs import body, err, sym as _sym
from app.market import ny_now
from app.peers_scan import MAX_INFO_SHOWS, MAX_SUGGESTIONS, MIN_CAP, find_links, format_weekly, info_text
from app.portfolio import load_positions, tracked_symbols
from app.providers import finnhub, yahoo
from app.telegram import send_message

PEERS_MAX_AGE = timedelta(days=30)
INFO_MAX_AGE = timedelta(days=90)
PAUSE = 1.05  # Finnhub ~60 çağrı/dk


def refresh_peers(s, client: httpx.Client, symbols: list[str]) -> dict[str, list[str]]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    have = {p.symbol: p for p in s.scalars(select(Peer))}
    for sym in symbols:
        p = have.get(sym)
        if p and now - p.fetched_at < PEERS_MAX_AGE:
            continue
        try:
            lst = finnhub.peers(client, sym)
        except httpx.HTTPError as e:
            print(f"HATA peers {_sym(sym)}: {err(e)}")
            continue
        p = s.merge(Peer(symbol=sym, peers=",".join(lst), fetched_at=now))
        have[sym] = p
        s.commit()
        time.sleep(PAUSE)
    return {sym: p.peers.split(",") if p.peers else [] for sym, p in have.items()}


def attach_info(s, sugs: list[Suggestion], dry_run: bool) -> None:
    """Tanıtımı MAX_INFO_SHOWS kez gösterilmemiş şirketlerin önerisine ekler; gösterim sayısını artırır."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for sg in sugs:
        ci = s.get(CompanyInfo, sg.symbol)
        if ci and ci.shown >= MAX_INFO_SHOWS:
            continue
        if ci is None or now - ci.fetched_at > INFO_MAX_AGE:
            d = yahoo.company_info(sg.symbol)
            if d is None and ci is None:
                continue
            if d:
                ci = s.merge(CompanyInfo(symbol=sg.symbol, shown=ci.shown if ci else 0, fetched_at=now, **d))
        sg.info = info_text(ci.name, ci.industry, ci.summary)
        if not dry_run:
            ci.shown += 1


def run(dry_run: bool, week: date | None = None) -> None:
    init_db()
    today = ny_now().date()
    week = week or today - timedelta(days=today.weekday())  # Pazartesi
    tracked = tracked_symbols()
    held = {p.symbol for p in load_positions()}
    with httpx.Client(timeout=30) as client, SessionLocal() as s:
        if s.scalar(select(Suggestion).where(Suggestion.week == week).limit(1)):
            print("Bu haftanın önerileri zaten gönderilmiş.")
            return
        peers = refresh_peers(s, client, tracked)
        cal = finnhub.earnings_calendar(client, week, week + timedelta(days=4))
        links = find_links(cal, tracked, held, peers)
        sugs = []
        for l in links:
            if len(sugs) >= MAX_SUGGESTIONS:
                break
            try:
                cap = finnhub.metrics(client, l.symbol)["market_cap"]
            except httpx.HTTPError as e:
                print(f"HATA metrik {_sym(l.symbol)}: {err(e)}")
                cap = None
            time.sleep(PAUSE)
            if cap is not None and cap < MIN_CAP:
                continue
            sugs.append(Suggestion(week=week, symbol=l.symbol, day=l.day, hour=l.hour,
                                   related=",".join(l.related), market_cap=cap))
        print(f"Takvimde {len(cal)} bilanço, bağlantılı {len(links)} şirket, eşik sonrası {len(sugs)} öneri.")
        if not sugs:
            return
        attach_info(s, sugs, dry_run)
        if dry_run:
            for i, sg in enumerate(sugs, 1):
                sg.id, sg.status = i, "pending"
            text, buttons = format_weekly(sugs, held, week)
            print(body(text))
            print(f"{len(buttons)} buton satırı")
            return
        s.add_all(sugs)
        s.flush()  # id'ler butonlara lazım
        text, buttons = format_weekly(sugs, held, week)
        print(body(text))
        mid = send_message(text, buttons)
        for sg in sugs:
            sg.message_id = mid
        s.commit()


if __name__ == "__main__":
    wk = sys.argv[sys.argv.index("--week") + 1] if "--week" in sys.argv else None
    run(dry_run="--dry-run" in sys.argv, week=date.fromisoformat(wk) if wk else None)
