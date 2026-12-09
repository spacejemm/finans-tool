from datetime import date, datetime

from app.jobs.watchdog import find_problems

NOW = datetime(2026, 12, 10, 6, 0)  # Perşembe sabahı UTC; beklenen son seans 9 Ara


def test_all_fresh():
    assert find_problems(NOW, ["A", "B"], {"A": date(2026, 12, 9), "B": date(2026, 12, 9)},
                         datetime(2026, 12, 9, 20, 45), datetime(2026, 12, 10, 5, 0), datetime(2026, 12, 10, 6, 0)) == []


def test_stale_everything():
    p = find_problems(NOW, ["A", "B"], {"A": date(2026, 12, 8), "B": date(2026, 12, 9)},
                      datetime(2026, 12, 8, 20, 45), datetime(2026, 12, 8, 10, 0), None)
    assert len(p) == 4 and "1 hisse (A)" in p[0]


def test_monday_expects_friday():
    mon = datetime(2026, 12, 14, 6, 0)
    assert find_problems(mon, ["A"], {"A": date(2026, 12, 11)}, datetime(2026, 12, 11, 20, 45),
                         datetime(2026, 12, 14, 5, 0), datetime(2026, 12, 14, 6, 0)) == []
