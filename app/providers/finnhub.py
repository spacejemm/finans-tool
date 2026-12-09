import os
import re
from datetime import date, datetime, timedelta, timezone
import httpx

BASE = "https://finnhub.io/api/v1"


def _get(client: httpx.Client, path: str, params: dict):
    r = client.get(f"{BASE}{path}", params=params, headers={"X-Finnhub-Token": os.environ["FINNHUB_API_KEY"]})
    r.raise_for_status()
    return r.json()


def quote(client: httpx.Client, symbol: str) -> dict | None:
    """Canlı fiyat. Kaynak: Finnhub /quote. Veri yoksa None."""
    j = _get(client, "/quote", {"symbol": symbol})
    if not j.get("c") or not j.get("t"):
        return None
    return {"price": j["c"], "prev_close": j.get("pc"), "ts": datetime.fromtimestamp(j["t"], tz=timezone.utc)}


def company_name(client: httpx.Client, symbol: str) -> str:
    """Şirket adı (ETF'ler için boş dönebilir). Kaynak: Finnhub profile2."""
    return _get(client, "/stock/profile2", {"symbol": symbol}).get("name", "") or ""


def company_news(client: httpx.Client, symbol: str, days: int = 3) -> list[dict]:
    """Kaynak: Finnhub (her haberin orijinal url'si ile)."""
    to = date.today()
    raw = _get(client, "/company-news", {"symbol": symbol, "from": (to - timedelta(days=days)).isoformat(), "to": to.isoformat()})
    return [{
        "ext_id": str(x["id"]), "headline": x["headline"], "summary": x.get("summary", "") or "",
        "source": x.get("source", ""), "url": x["url"], "related": x.get("related", ""),
        "published_at": datetime.fromtimestamp(x["datetime"], tz=timezone.utc).replace(tzinfo=None),
    } for x in raw if x.get("headline") and x.get("url")]


def next_earnings(client: httpx.Client, symbol: str, today: date, days_ahead: int = 120) -> dict | None:
    """Bugün veya sonrasındaki ilk bilanço. Kaynak: Finnhub /calendar/earnings. Yoksa (ör. ETF) None.
    hour: bmo (açılış öncesi) | amc (kapanış sonrası) | dmh (seans içi) | '' (belli değil)."""
    j = _get(client, "/calendar/earnings",
             {"symbol": symbol, "from": today.isoformat(), "to": (today + timedelta(days=days_ahead)).isoformat()})
    rows = sorted((x for x in j.get("earningsCalendar") or [] if x.get("date")), key=lambda x: x["date"])
    for x in rows:
        d = date.fromisoformat(x["date"])
        if d >= today:
            return {"day": d, "hour": x.get("hour") or "", "quarter": x.get("quarter"), "year": x.get("year"),
                    "eps_est": x.get("epsEstimate"), "rev_est": x.get("revenueEstimate")}
    return None


def metrics(client: httpx.Client, symbol: str) -> dict:
    """Temel metrikler. Kaynak: Finnhub /stock/metric. Olmayan alanlar None."""
    m = _get(client, "/stock/metric", {"symbol": symbol, "metric": "all"}).get("metric") or {}
    return {"pe": m.get("peTTM"), "forward_pe": m.get("forwardPE"), "peg": m.get("pegTTM"),
            "rev_growth": m.get("revenueGrowthQuarterlyYoy"), "high52": m.get("52WeekHigh"),
            "market_cap": m.get("marketCapitalization"), "ps": m.get("psTTM"),
            "eps_growth": m.get("epsGrowthTTMYoy"), "gross_margin": m.get("grossMarginTTM"),
            "net_margin": m.get("netProfitMarginTTM"), "debt_equity": m.get("totalDebt/totalEquityQuarterly"),
            "beta": m.get("beta"), "ytd_return": m.get("yearToDatePriceReturnDaily")}


def earnings_actual(client: httpx.Client, symbol: str, day: date) -> dict | None:
    """O günkü bilançonun beklenen ve gerçekleşen rakamları. Kaynak: Finnhub /calendar/earnings.
    Açıklanmadıysa *_act alanları None olur; o gün bilanço yoksa None."""
    j = _get(client, "/calendar/earnings", {"symbol": symbol, "from": day.isoformat(), "to": day.isoformat()})
    for x in j.get("earningsCalendar") or []:
        if x.get("date") == day.isoformat():
            return {"eps_est": x.get("epsEstimate"), "eps_act": x.get("epsActual"),
                    "rev_est": x.get("revenueEstimate"), "rev_act": x.get("revenueActual"),
                    "quarter": x.get("quarter"), "year": x.get("year")}
    return None


US_SYMBOL = re.compile(r"[A-Z]{1,5}(\.[A-Z])?")


def peers(client: httpx.Client, symbol: str) -> list[str]:
    """Aynı sektördeki rakipler. Kaynak: Finnhub /stock/peers. Yabancı borsa sembolleri (2330.TW vb.) ve kendisi çıkarılır."""
    out = []
    for p in _get(client, "/stock/peers", {"symbol": symbol}) or []:
        if p != symbol and p not in out and US_SYMBOL.fullmatch(p):
            out.append(p)
    return out


def earnings_calendar(client: httpx.Client, start: date, end: date) -> list[dict]:
    """Aralıktaki tüm ABD bilançoları: [{symbol, day, hour}]. Kaynak: Finnhub /calendar/earnings."""
    j = _get(client, "/calendar/earnings", {"from": start.isoformat(), "to": end.isoformat()})
    return [{"symbol": x["symbol"], "day": date.fromisoformat(x["date"]), "hour": x.get("hour") or ""}
            for x in j.get("earningsCalendar") or [] if x.get("symbol") and x.get("date")]


def general_news(client: httpx.Client, category: str = "general") -> list[dict]:
    """Hisseden bağımsız piyasa haberleri (ağırlıkla Reuters/CNBC). Finnhub sadece son ~100 haberi verir;
    kaçırmamak için birkaç saatte bir çekilip saklanır."""
    raw = _get(client, "/news", {"category": category})
    return [{
        "ext_id": str(x["id"]), "headline": x["headline"], "summary": x.get("summary", "") or "",
        "source": x.get("source", ""), "url": x["url"], "related": x.get("related", "") or "",
        "published_at": datetime.fromtimestamp(x["datetime"], tz=timezone.utc).replace(tzinfo=None),
    } for x in raw if x.get("headline") and x.get("url")]
