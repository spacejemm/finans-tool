"""Finnhub'tan haberleri çeker, filtreler ve DB'ye yazar. Filtre haber silmez (durum + gerekçe yazar);
KEEP_DAYS'ten eski haberler tablo büyümesin diye silinir."""
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
import httpx
from sqlalchemy import delete, select

from app.jobs import err, sym as _sym
from app.db import Company, News, SessionLocal, init_db
from app.news_filter import Item, filter_items, name_aliases
from app.portfolio import tracked_symbols
from app.providers.finnhub import company_name, company_news

FINNHUB_PAUSE = 1.1  # ücretsiz katman: ~60 çağrı/dk
KEEP_DAYS = 90


def ensure_company_names(client: httpx.Client, s, symbols: list[str]) -> dict[str, str]:
    names = {c.symbol: c.name for c in s.scalars(select(Company).where(Company.symbol.in_(symbols)))}
    for sym in symbols:
        if sym in names:
            continue
        try:
            names[sym] = company_name(client, sym)
        except httpx.HTTPError as e:
            print(f"HATA ad {_sym(sym)}: {err(e)}")
            continue
        s.add(Company(symbol=sym, name=names[sym]))
        s.commit()
        time.sleep(FINNHUB_PAUSE)
    return names


def update(symbols: list[str]) -> Counter:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    stats: Counter = Counter()
    with httpx.Client(timeout=30) as client, SessionLocal() as s:
        names = ensure_company_names(client, s, symbols)
        aliases = {sym: name_aliases(n) for sym, n in names.items()}
        for sym in symbols:
            try:
                raw = company_news(client, sym)
            except httpx.HTTPError as e:
                print(f"HATA {_sym(sym)}: {err(e)}")
                continue
            known = {n.ext_id for n in s.scalars(select(News).where(News.symbol == sym))}
            items = [Item(r["ext_id"], sym, r["headline"], r["related"], r["published_at"], r["summary"]) for r in raw]
            by_id = {r["ext_id"]: r for r in raw}
            for it in filter_items(items, now, aliases):
                if it.key in known:
                    continue
                r = by_id[it.key]
                s.add(News(symbol=sym, ext_id=it.key, headline=r["headline"], summary=r["summary"], source=r["source"],
                           url=r["url"], related=r["related"], published_at=r["published_at"],
                           status=it.status, reason=it.reason))
                stats[it.status] += 1
            s.commit()
            time.sleep(FINNHUB_PAUSE)
        stats["silinen"] = s.execute(delete(News).where(News.published_at < now - timedelta(days=KEEP_DAYS))).rowcount
        s.commit()
    return stats


if __name__ == "__main__":
    init_db()
    print(dict(update(tracked_symbols())))
