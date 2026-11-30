"""Finnhub canlı fiyatını birkaç sembolde dener ve saati gösterir."""
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import httpx
from dotenv import load_dotenv

load_dotenv()
now = datetime.now(timezone.utc)
print("TSİ:", now.astimezone(ZoneInfo("Europe/Istanbul")).strftime("%H:%M"), "| New York:", now.astimezone(ZoneInfo("America/New_York")).strftime("%a %H:%M"))
with httpx.Client(timeout=20) as c:
    for s in ("RKLB", "VOO", "QQQM", "SOXX", "CPER", "DRAM", "MGV"):
        j = c.get("https://finnhub.io/api/v1/quote", params={"symbol": s}, headers={"X-Finnhub-Token": os.environ["FINNHUB_API_KEY"]}).json()
        t = datetime.fromtimestamp(j.get("t") or 0, tz=timezone.utc).astimezone(ZoneInfo("Europe/Istanbul")).strftime("%d.%m %H:%M")
        print(f"{s:5} fiyat {j.get('c')}  önceki kapanış {j.get('pc')}  gün {j.get('dp')}%  zaman {t} TSİ")
