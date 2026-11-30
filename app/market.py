"""ABD piyasa saatleri (New York saatine göre, yaz/kış saati otomatik).
Not: resmi tatiller henüz hesaba katılmıyor; 23 saatlik işlem (Aralık 2026) için gece seansı ayrıca ele alınacak.
"""
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
TR = ZoneInfo("Europe/Istanbul")
OPEN, CLOSE = time(9, 30), time(16, 0)


def ny_now(now_utc: datetime | None = None) -> datetime:
    return (now_utc or datetime.now(timezone.utc)).astimezone(NY)


def is_regular_session(now_utc: datetime | None = None) -> bool:
    n = ny_now(now_utc)
    return n.weekday() < 5 and OPEN <= n.time() < CLOSE


def ny_date(ts_utc: datetime) -> date:
    return ts_utc.astimezone(NY).date()


def tr_time(ts_utc: datetime) -> str:
    return ts_utc.astimezone(TR).strftime("%H:%M")
