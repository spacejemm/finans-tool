from datetime import date

from app.daily_summary import format_summary
from app.portfolio_view import Row


def r(sym, value, pct):
    x = Row(sym, "", 1, 1)
    x.value, x.day_pct = value, pct
    return x


def test_summary_totals_and_ranking():
    msg = format_summary(date(2026, 12, 9), [r("A", 1100, 10.0), r("B", 900, -10.0), r("C", 500, 0.0)],
                         {"SPY": 0.4, "QQQ": -0.2})
    assert "$2,500" in msg and "bugün +$0" in msg          # +100 ve -100 birbirini götürür
    assert "S&amp;P 500 +0.40%" in msg                    # Telegram HTML: & kaçışlı olmalı
    assert "📈 A +10.0% (+$100)" in msg and "📉 B -10.0% (-$100)" in msg


def test_summary_empty():
    assert format_summary(date(2026, 12, 9), [], {}) is None
