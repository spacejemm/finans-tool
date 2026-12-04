"""Yahoo Finance (yfinance, resmi olmayan API): gerçekleşen EPS için ikinci kaynak. Gelir vermez."""
import re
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


ABBREV = re.compile(r"(?:\b(?:Inc|Corp|Co|Ltd|Ltda|Plc|Bros|No|St|Mr|Dr|U\.S|S\.A|N\.V|L\.P|Jr|Sr|vs|approx)|\b[A-Z])$")


def first_sentence(text: str, max_len: int = 220) -> str:
    """İlk cümle ("Inc." gibi kısaltmalarda bölmez); uzunsa kelime sınırında kısaltılır."""
    text = " ".join((text or "").split())
    out = text
    for m in re.finditer(r"\.\s+(?=[A-Z])", text):
        if not ABBREV.search(text[:m.start()]):
            out = text[:m.start() + 1]
            break
    if len(out) > max_len:
        out = out[:max_len].rsplit(" ", 1)[0].rstrip(",;") + "…"
    return out


def company_info(symbol: str) -> dict | None:
    """{name, industry, summary}. Hata/veri yoksa None (yedek bilgi)."""
    try:
        import yfinance as yf
        i = yf.Ticker(symbol.replace(".", "-")).info or {}
    except Exception:  # noqa: BLE001 - resmi olmayan API
        return None
    if not (i.get("longName") or i.get("shortName")):
        return None
    return {"name": i.get("longName") or i.get("shortName") or "", "industry": i.get("industry") or "",
            "summary": first_sentence(i.get("longBusinessSummary") or "")}
