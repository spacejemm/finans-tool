"""Yahoo Finance (yfinance, resmi olmayan API): gerçekleşen EPS için ikinci kaynak. Gelir vermez."""
from datetime import date

from app.market import NY


def reported_eps(symbol: str, day: date) -> tuple[float | None, float | None] | None:
    """(beklenen EPS, gerçekleşen EPS); o gün bilanço satırı yoksa None. Hata olursa None (yedek kaynak)."""
    try:
        import yfinance as yf
        df = yf.Ticker(symbol.replace(".", "-")).get_earnings_dates(limit=8)
    except Exception:  # noqa: BLE001 - resmi olmayan API; her türlü hata "veri yok" sayılır
        return None
    if df is None:
        return None
    for ts, row in df.iterrows():
        if ts.tz_convert(NY).date() == day:
            est, act = row.get("EPS Estimate"), row.get("Reported EPS")
            return (None if est != est else float(est), None if act != act else float(act))  # NaN → None
    return None
