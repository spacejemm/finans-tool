from datetime import date, datetime, timezone

from app.jobs.update_prices import expected_last_session
from app.market import is_regular_session, is_trading_day, nyse_holidays

NYSE_2026 = {date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16), date(2026, 4, 3), date(2026, 5, 25),
             date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7), date(2026, 11, 26), date(2026, 12, 25)}


def test_nyse_2026():
    assert nyse_holidays(2026) == NYSE_2026


def test_2027_observed_rules():
    h = nyse_holidays(2027)
    assert date(2027, 3, 26) in h          # Good Friday
    assert date(2027, 6, 18) in h          # Juneteenth Cumartesi -> Cuma
    assert date(2027, 7, 5) in h           # 4 Temmuz Pazar -> Pazartesi
    assert date(2027, 12, 24) in h         # Noel Cumartesi -> Cuma
    assert date(2027, 12, 31) not in h     # 2028 yılbaşı Cumartesi: Cuma tatil edilmez
    assert len(h) == 10


def test_christmas_effects():
    assert not is_trading_day(date(2026, 12, 25))
    assert not is_regular_session(datetime(2026, 12, 25, 16, 0, tzinfo=timezone.utc))
    # 26 Aralık Cumartesi sabahı beklenen son kapanış 24 Aralık
    assert expected_last_session(datetime(2026, 12, 28, 6, 0, tzinfo=timezone.utc)) == date(2026, 12, 24)
