"""Veri kaynaklarının ücretsiz katmanda çalıştığını doğrular. Anahtarları yazdırmaz."""
import os
from datetime import date, timedelta
import httpx
from dotenv import load_dotenv

load_dotenv()
T = os.environ.get("TIINGO_API_KEY", "")
F = os.environ.get("FINNHUB_API_KEY", "")
start = (date.today() - timedelta(days=400)).isoformat()


def show(name, r, summary=None):
    extra = ""
    if r.status_code == 200 and summary:
        try:
            extra = summary(r.json())
        except Exception as e:  # noqa: BLE001
            extra = f"özet hatası: {e}"
    print(f"{name}: HTTP {r.status_code} {extra}" if r.status_code == 200 else f"{name}: HTTP {r.status_code} {r.text[:120]}")
    return r


with httpx.Client(timeout=20) as c:
    show("Tiingo günlük (RKLB)", c.get(
        "https://api.tiingo.com/tiingo/daily/rklb/prices",
        params={"startDate": start}, headers={"Authorization": f"Token {T}"}),
        lambda j: f"{len(j)} gün, son {j[-1]['date'][:10]} kapanış {j[-1]['close']}")
    show("Finnhub quote (RKLB)", c.get(
        "https://finnhub.io/api/v1/quote", params={"symbol": "RKLB"},
        headers={"X-Finnhub-Token": F}), lambda j: f"fiyat {j.get('c')}")
    show("Finnhub bilanço takvimi", c.get(
        "https://finnhub.io/api/v1/calendar/earnings",
        params={"from": date.today().isoformat(), "to": (date.today() + timedelta(days=30)).isoformat(), "symbol": "AVGO"},
        headers={"X-Finnhub-Token": F}),
        lambda j: f"{len(j.get('earningsCalendar', []))} kayıt")
    show("Finnhub şirket haberi (AVGO)", c.get(
        "https://finnhub.io/api/v1/company-news",
        params={"symbol": "AVGO", "from": (date.today() - timedelta(days=3)).isoformat(), "to": date.today().isoformat()},
        headers={"X-Finnhub-Token": F}), lambda j: f"{len(j)} haber")
