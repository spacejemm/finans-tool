from datetime import date

from app.db import Suggestion
from app.peers_scan import find_links, format_weekly, parse_callback

D = date(2026, 12, 8)


def test_find_links_ranks_portfolio_first_and_skips_tracked():
    cal = [{"symbol": "THO", "day": D, "hour": ""}, {"symbol": "SNPS", "day": D, "hour": "amc"},
           {"symbol": "PLTR", "day": D, "hour": "amc"}, {"symbol": "ZZZ", "day": D, "hour": ""}]
    tracked = ["PLTR", "TSLA", "DDOG"]
    peers = {"PLTR": ["SNPS", "ADBE"], "DDOG": ["SNPS"], "TSLA": ["THO"]}
    links = find_links(cal, tracked, {"PLTR"}, peers)
    assert [l.symbol for l in links] == ["SNPS", "THO"]  # PLTR zaten takipte, ZZZ bağlantısız
    assert links[0].related == ["PLTR", "DDOG"]


def test_format_weekly_buttons_and_status():
    a = Suggestion(id=1, week=D, symbol="SNPS", day=D, hour="amc", related="PLTR,DDOG", status="pending", market_cap=81_900)
    b = Suggestion(id=2, week=D, symbol="THO", day=D, hour="", related="TSLA", status="added", market_cap=None)
    text, buttons = format_weekly([a, b], {"PLTR"}, date(2026, 12, 7))
    assert buttons == [[("➕ SNPS takibe ekle", "s:1:a")]]  # eklenmiş olanın butonu yok
    assert "PLTR (portföy) · DDOG (takip)" in text and "$81.90B" in text
    assert "✅ takibe eklendi" in text and text.index("<b>Portföy</b>") < text.index("SNPS") < text.index("<b>Takip listesi</b>")


def test_parse_callback():
    assert parse_callback("s:12:a") == (12, "added")
    assert parse_callback("s:12:s") is None  # eski "Geç" butonu artık yok
    assert parse_callback("s:x:a") is None and parse_callback("rm -rf") is None and parse_callback("") is None
