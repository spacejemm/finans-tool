from datetime import date

from app.weekly_report import format_report, heat, weekly_pct

DAYS = [date(2026, 12, 3), date(2026, 12, 4), date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 11)]


def test_weekly_pct_uses_previous_week_close():
    # önceki haftanın son kapanışı 4 Ara (100), bu haftanın son kapanışı 11 Ara (110)
    assert round(weekly_pct(DAYS, [90, 100, 101, 102, 110]), 6) == 10.0
    assert weekly_pct(DAYS[2:], [1, 2, 3]) is None     # önceki hafta verisi yok


def test_heat_and_format():
    assert [heat(p) for p in (4, 1.5, 0, -2, -5)] == ["🟩", "🟢", "⚪", "🔴", "🟥"]
    msg = format_report(date(2026, 12, 11), [("XLK", "Teknoloji", 2.0), ("XLE", "Enerji", -3.5)],
                        [("S&P 500", 1.0)], (1.5, [("NVDA", 5.0), ("MU", -2.0)]), [], [])
    assert msg.index("XLK") < msg.index("XLE") and "S&amp;P 500 +1.00%" in msg
    assert "07.12–11.12.2026" in msg and "📈 NVDA +5.0%" in msg and "📉 MU -2.0%" in msg
