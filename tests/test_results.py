from datetime import date, datetime

from app.db import EarningsResult
from app.providers.sec import pick_exhibit
from app.results import compare, covers, format_result, mode_for, window
from app.market import NY


def test_pick_exhibit():
    assert pick_exhibit(["R1.htm", "tm1_8k.htm", "tm2_ex99-1.htm"], "tm1_8k.htm") == "tm2_ex99-1.htm"
    assert pick_exhibit(["R1.htm", "rbrk.htm", "rubrikinc-991pressrelease1.htm"], "rbrk.htm") == "rubrikinc-991pressrelease1.htm"
    assert pick_exhibit(["crwd-8k.htm", "crwd-20261123xex991.htm"], "crwd-8k.htm") == "crwd-20261123xex991.htm"
    assert pick_exhibit(["R1.htm", "main.htm"], "main.htm") is None


def test_compare():
    assert compare(1.2, 1.0) == "✅ beklentinin %20.0 üstünde"
    assert compare(0.9, 1.0) == "❌ beklentinin %10.0 altında"
    assert compare(1.111, 1.1133) == "🟰 beklentiye eşit"
    assert compare(1.0, None) == "" and compare(None, 1.0) == ""


def test_window_and_mode():
    a, b = window(date(2026, 12, 1), "amc")  # kış: ET = UTC-5
    assert (a.hour, a.minute, b.hour, b.minute) == (20, 45, 23, 30)
    a, _ = window(date(2026, 7, 1), "bmo")   # yaz: ET = UTC-4
    assert (a.hour, a.minute) == (10, 0)
    assert mode_for(datetime(2026, 12, 1, 7, tzinfo=NY)) == "bmo"
    assert mode_for(datetime(2026, 12, 1, 15, tzinfo=NY)) == "amc"
    assert covers("amc", "amc") and not covers("bmo", "amc") and covers("", "bmo") and covers("dmh", "amc")


def test_message_pending_numbers():
    r = EarningsResult(symbol="NVDA", day=date(2026, 12, 1), hour="amc", quarter=3, year=2027, detected_by="SEC",
                       announced_at=datetime(2026, 12, 1, 21, 5), url="https://x/ex99.htm",
                       eps_est=1.5, eps_act=None, eps_source="", rev_est=5e10, rev_act=None)
    msg = format_result(r, frozenset())
    assert "<b>Portföy</b>" in msg and "02.12 00:05 TSİ" in msg
    assert "EPS ⏳ bekleniyor (beklenti $1.50)" in msg and "Gelir ⏳ bekleniyor (beklenti $50.00B)" in msg
    assert 'href="https://x/ex99.htm"' in msg


def test_message_detected_by_yahoo():
    r = EarningsResult(symbol="LLY", day=date(2026, 12, 1), hour="bmo", detected_by="Yahoo",
                       announced_at=datetime(2026, 12, 1, 12, 0), url="", eps_est=7.0, eps_act=7.5,
                       eps_source="Yahoo", rev_est=None, rev_act=None)
    msg = format_result(r, frozenset({"LLY"}))
    assert "<b>Takip listesi</b>" in msg and "rakamlardan tespit" in msg
    assert "EPS $7.50 · beklenti $7.00 · ✅" in msg and "Basın bülteni" not in msg
    assert "Yahoo (EPS)" in msg and "SEC EDGAR" not in msg
