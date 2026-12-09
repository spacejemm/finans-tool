"""ABD piyasa saatleri (New York saatine göre, yaz/kış saati otomatik) ve NYSE tatilleri.
Tatiller kurallarla hesaplanır (liste güncellemek gerekmez). Yarım günler (Şükran Günü ertesi, Noel arifesi 13:00 kapanış)
ayrıca ele alınmaz: o günlerde 13:00-16:00 arası seans açık sanılır, zararsız.
23 saatlik işlem (Aralık 2026) DMA için kullanılmaz: ortalamalar normal seans kapanışıyla.
"""
from datetime import date, datetime, time, timedelta, timezone
from functools import cache
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
TR = ZoneInfo("Europe/Istanbul")
OPEN, CLOSE = time(9, 30), time(16, 0)


def _nth_weekday(y: int, m: int, weekday: int, n: int) -> date:
    """Ayın n. 'weekday' günü (0=Pzt); n=-1 son."""
    if n > 0:
        d = date(y, m, 1)
        return d + timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _easter(y: int) -> date:
    """Gregoryen Paskalya (Meeus/Jones/Butcher)."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return date(y, month, day + 1)


def _observed(d: date) -> date:
    return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d


@cache
def nyse_holidays(y: int) -> frozenset[date]:
    out = {
        _nth_weekday(y, 1, 0, 3),          # Martin Luther King Jr. Day
        _nth_weekday(y, 2, 0, 3),          # Washington's Birthday
        _easter(y) - timedelta(days=2),    # Good Friday
        _nth_weekday(y, 5, 0, -1),         # Memorial Day
        _observed(date(y, 7, 4)),          # Independence Day
        _nth_weekday(y, 9, 0, 1),          # Labor Day
        _nth_weekday(y, 11, 3, 4),         # Thanksgiving
        _observed(date(y, 12, 25)),        # Christmas
    }
    if y >= 2022:
        out.add(_observed(date(y, 6, 19)))  # Juneteenth
    ny = date(y, 1, 1)                     # Yılbaşı Cumartesiyse önceki Cuma tatil edilmez (NYSE kuralı)
    if ny.weekday() != 5:
        out.add(_observed(ny))
    return frozenset(out)


def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in nyse_holidays(d.year)


def previous_trading_day(d: date) -> date:
    """d dahil, d'den geriye ilk işlem günü."""
    while not is_trading_day(d):
        d -= timedelta(days=1)
    return d


def ny_now(now_utc: datetime | None = None) -> datetime:
    return (now_utc or datetime.now(timezone.utc)).astimezone(NY)


def is_regular_session(now_utc: datetime | None = None) -> bool:
    n = ny_now(now_utc)
    return is_trading_day(n.date()) and OPEN <= n.time() < CLOSE


def ny_date(ts_utc: datetime) -> date:
    return ts_utc.astimezone(NY).date()


def tr_time(ts_utc: datetime) -> str:
    return ts_utc.astimezone(TR).strftime("%H:%M")
