"""Sabah haber özeti (Telegram): Portföy ve takip listesinin önemli haberleri, Gündem (kişiler/konular), Makro.
Pazartesi hafta sonunu da kapsar (72 saat). Uzun olursa bölümlere göre birden fazla mesaja bölünür.

Kullanım:  python -m app.jobs.morning_news            (gönderir)
           python -m app.jobs.morning_news --dry-run  (sadece yazdırır)
"""
import re
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db import News, SessionLocal, init_db
from app.jobs import body
from app.market import TR
from app.news_digest import Deduper, NewsRow, pick_agenda, pick_company, pick_macro
from app.portfolio import load_positions, load_watchlist
from app.telegram import esc, send_message

LIMIT = 3800  # Telegram 4096 görünür karakter; pay bırak
CAPS = {"portfolio": (2, 15), "watch": (1, 10), "agenda": (2, 15), "macro": 12}


def window_hours(now: datetime) -> int:
    return 72 if now.astimezone(TR).weekday() == 0 else 24


def _line(r: NewsRow, prefix: str) -> str:
    return f"• {prefix}<a href=\"{esc(r.url)}\">{esc(r.headline)}</a> <i>· {esc(r.source)}</i>"


def build_sections(rows: list[NewsRow], portfolio: set[str], watch: set[str]) -> list[tuple[str, list[str]]]:
    dd = Deduper()
    p = pick_company(rows, portfolio, *CAPS["portfolio"], dd)
    w = pick_company(rows, watch, *CAPS["watch"], dd)
    company_rows = [r for r in rows if not r.symbol.startswith("@")]
    a = pick_agenda(company_rows + [r for r in rows if r.symbol == "@MACRO"], *CAPS["agenda"], dd)
    m = pick_macro([r for r in rows if r.symbol.startswith("@")], CAPS["macro"], dd)
    return [(t, lines) for t, lines in (
        ("💼 Portföy", [_line(r, f"<b>{esc(r.symbol)}</b> ") for r in p]),
        ("👁 Takip listesi", [_line(r, f"<b>{esc(r.symbol)}</b> ") for r in w]),
        ("🌐 Gündem", [_line(r, f"<i>{esc(label)}</i>: ") for label, r in a]),
        ("🏛 Makro", [_line(r, "") for r in m]),
    ) if lines]


def visible_len(s: str) -> int:
    """Telegram'ın saydığı uzunluk: HTML etiketleri ve link adresleri sayılmaz."""
    return len(re.sub(r"<[^>]+>", "", s))


def split_messages(header: str, sections: list[tuple[str, list[str]]], footer: str) -> list[str]:
    msgs, cur = [], [header]
    for title, lines in sections:
        head = [f"\n<b>{title}</b>"] if title else []  # başlıksız bölüm: satırlar olduğu gibi
        for i, line in enumerate(head + lines):
            if visible_len("\n".join(cur + [line, footer])) > LIMIT:
                msgs.append("\n".join(cur))
                cur = [header + " (devam)"] + (head if i and head else [])
            cur.append(line)
    msgs.append("\n".join(cur + [footer]))
    return msgs


def run(dry_run: bool = False) -> None:
    init_db()
    now = datetime.now(timezone.utc)
    hours = window_hours(now)
    since = now.replace(tzinfo=None) - timedelta(hours=hours)
    portfolio = {p.symbol for p in load_positions()}
    watch = set(load_watchlist()) - portfolio
    with SessionLocal() as s:
        rows = [NewsRow(n.symbol, n.headline, n.url, n.source, n.published_at, n.status)
                for n in s.scalars(select(News).where(News.published_at >= since))]
    sections = build_sections(rows, portfolio, watch)
    if not sections:
        print("Gönderilecek haber yok.")
        return
    header = f"<b>📰 finanstool · Sabah haberleri</b>\n<i>Son {hours} saat · {now.astimezone(TR):%d.%m.%Y}</i>"
    footer = "\n<i>Kaynak: Finnhub (şirket + genel akış), Fed RSS; başlıklar orijinal habere bağlı</i>"
    for msg in split_messages(header, sections, footer):
        print(body(msg))
        if not dry_run:
            send_message(msg)


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv)
