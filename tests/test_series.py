from datetime import date, datetime, timezone
from app.market import is_regular_session
from app.series import merge

FRI = date(2026, 11, 27)
MON_LIVE = datetime(2026, 11, 30, 19, 19, tzinfo=timezone.utc)  # 14:19 New York


def test_session_hours():
    assert is_regular_session(MON_LIVE)
    assert not is_regular_session(datetime(2026, 11, 30, 13, 0, tzinfo=timezone.utc))  # 08:00 NY
    assert not is_regular_session(datetime(2026, 11, 28, 18, 0, tzinfo=timezone.utc))  # Cumartesi


def test_live_price_appended_as_today():
    s = merge([FRI], [50.88], 54.74, MON_LIVE, 50.88, 50.88)
    assert s.live and s.closes == [50.88, 54.74] and s.days[-1] == date(2026, 11, 30)
    assert s.prev_close_raw == 50.88


def test_live_not_appended_if_same_day_close_exists():
    s = merge([date(2026, 11, 30)], [54.0], 54.74, MON_LIVE, 50.88, 54.0)
    assert not s.live and s.closes == [54.0]
