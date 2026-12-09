"""Hisseden bağımsız haberleri saklar: Finnhub genel akış (Reuters/CNBC) + Fed RSS.
Sembol yerine MACRO / FED etiketiyle 'news' tablosuna yazılır. Finnhub sadece son ~100 haberi verdiği için
birkaç saatte bir çalışmalı.

Kullanım:  python -m app.jobs.update_macro_news
"""
import httpx
from sqlalchemy import select

from app.db import News, SessionLocal, init_db
from app.jobs import err
from app.providers.fed import fed_news
from app.providers.finnhub import general_news

MACRO, FED = "@MACRO", "@FED"


def store(s, tag: str, items: list[dict]) -> int:
    known = set(s.scalars(select(News.ext_id).where(News.symbol == tag)))
    n = 0
    for r in items:
        if r["ext_id"] in known:
            continue
        known.add(r["ext_id"])
        s.add(News(symbol=tag, ext_id=r["ext_id"], headline=r["headline"], summary=r["summary"][:2000],
                   source=r["source"][:80], url=r["url"], related=r["related"], published_at=r["published_at"],
                   status="normal", reason=""))
        n += 1
    s.commit()
    return n


def update() -> dict:
    stats = {}
    with httpx.Client(timeout=30) as client, SessionLocal() as s:
        for tag, fetch in ((MACRO, general_news), (FED, fed_news)):
            try:
                stats[tag] = store(s, tag, fetch(client))
            except (httpx.HTTPError, ValueError, SyntaxError) as e:  # SyntaxError: bozuk XML
                print(f"HATA {tag}: {err(e)}")
    return stats


if __name__ == "__main__":
    init_db()
    print(update())
