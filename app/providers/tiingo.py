import os
from datetime import date, timedelta
import httpx

BASE = "https://api.tiingo.com/tiingo/daily"


class RateLimited(Exception):
    pass


def fetch_history(client: httpx.Client, symbol: str, days: int = 420) -> list[dict]:
    """[{day, close, adj_close}] döner. Kaynak: Tiingo."""
    start = (date.today() - timedelta(days=days)).isoformat()
    r = client.get(f"{BASE}/{symbol.lower().replace('.', '-')}/prices",
                   params={"startDate": start},
                   headers={"Authorization": f"Token {os.environ['TIINGO_API_KEY']}"})
    if r.status_code == 429:
        raise RateLimited(r.text[:200])
    r.raise_for_status()
    return [{"day": date.fromisoformat(x["date"][:10]), "close": x["close"], "adj_close": x["adjClose"]}
            for x in r.json()]
