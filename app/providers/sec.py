"""SEC EDGAR: şirketlerin bilanço açıklaması bildirimi (8-K, Item 2.02 "Results of Operations").

SEC otomatik istemcilerden User-Agent'ta iletişim bilgisi ister (SEC_USER_AGENT, .env / GitHub secret).
Limit: saniyede 10 istek.
"""
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
import httpx

ARCHIVES = "https://www.sec.gov/Archives/edgar/data"


@dataclass
class Filing:
    accession: str
    accepted_at: datetime  # UTC
    url: str               # basın bülteni (Exhibit 99) ya da bulunamazsa bildirim dizini


def client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": os.environ["SEC_USER_AGENT"]}, timeout=20)


def cik_map(c: httpx.Client) -> dict[str, int]:
    """Sembol → CIK. SEC sınıf hisselerini tireyle yazar (BRK-B); bizde nokta (BRK.B), ikisi de eklenir."""
    out = {}
    for v in c.get("https://www.sec.gov/files/company_tickers.json").raise_for_status().json().values():
        out[v["ticker"]] = out[v["ticker"].replace("-", ".")] = v["cik_str"]
    return out


def earnings_filing(c: httpx.Client, cik: int, since_utc: datetime) -> Filing | None:
    """since_utc'den sonra kabul edilmiş ilk 8-K Item 2.02 bildirimi."""
    r = c.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").raise_for_status().json()["filings"]["recent"]
    hits = []
    for form, items, acc, accepted, primary in zip(r["form"], r["items"], r["accessionNumber"],
                                                   r["acceptanceDateTime"], r["primaryDocument"]):
        at = datetime.fromisoformat(accepted.replace("Z", "+00:00")).astimezone(timezone.utc)
        if at < since_utc:
            break  # liste yeniden eskiye sıralı
        if form in ("8-K", "8-K/A") and "2.02" in items.split(","):
            hits.append((at, acc, primary))
    if not hits:
        return None
    at, acc, primary = min(hits)
    return Filing(acc, at, exhibit_url(c, cik, acc, primary))


def pick_exhibit(names: list[str], primary: str) -> str | None:
    """Bildirimdeki dosyalardan basın bültenini (Exhibit 99.x) seçer."""
    cands = [n for n in names if n.lower().endswith((".htm", ".html")) and n != primary
             and not re.fullmatch(r"R\d+\.htm", n) and "index" not in n.lower()]
    for pat in (r"ex[-_]?99[-_.]?0?1", r"99[-_.]?1", r"ex[-_]?99", r"99", r"press"):
        for n in cands:
            if re.search(pat, n.lower()):
                return n
    return None


def exhibit_url(c: httpx.Client, cik: int, acc: str, primary: str) -> str:
    base = f"{ARCHIVES}/{cik}/{acc.replace('-', '')}"
    try:
        items = c.get(f"{base}/index.json").raise_for_status().json()["directory"]["item"]
        name = pick_exhibit([x["name"] for x in items], primary)
        if name:
            return f"{base}/{name}"
    except (httpx.HTTPError, KeyError, ValueError):
        pass
    return f"{base}/{acc}-index.html"
