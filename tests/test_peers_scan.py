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


def test_first_sentence_skips_abbreviations_and_truncates():
    from app.providers.yahoo import first_sentence
    assert first_sentence("Synopsys, Inc. provides EDA software. It has two segments.") == "Synopsys, Inc. provides EDA software."
    assert first_sentence("Acme Corp. makes U.S. goods. More.") == "Acme Corp. makes U.S. goods."
    long = first_sentence("Word " * 100, max_len=30)
    assert len(long) <= 31 and long.endswith("…")


def test_info_shown_at_most_five_times(monkeypatch):
    from app.db import CompanyInfo, SessionLocal, init_db
    from app.jobs import weekly_peers
    from app.peers_scan import MAX_INFO_SHOWS
    init_db()
    calls = []
    monkeypatch.setattr(weekly_peers.yahoo, "company_info",
                        lambda sym: calls.append(sym) or {"name": "Thor <Ind>", "industry": "RV", "summary": "Makes RVs."})
    with SessionLocal() as s:
        s.query(CompanyInfo).filter_by(symbol="THO").delete()
        shown = []
        for _ in range(MAX_INFO_SHOWS + 2):
            sg = Suggestion(week=D, symbol="THO", day=D, hour="", related="TSLA", status="pending")
            weekly_peers.attach_info(s, [sg], dry_run=False)
            shown.append(bool(sg.info))
        assert shown == [True] * MAX_INFO_SHOWS + [False, False]
        assert calls == ["THO"]  # Yahoo'ya bir kez gidilir, sonra DB'den
        sg = Suggestion(week=D, symbol="THO", day=D, hour="", related="TSLA", status="pending", info="")
    sg.info = "RV · <i>Makes RVs.</i>"
    text, _ = format_weekly([sg], set(), date(2026, 12, 7))
    assert "   RV · <i>Makes RVs.</i>\n   Rakibi: TSLA (takip)" in text


def test_short_summary():
    from app.peers_scan import info_text, short_summary
    assert short_summary("THOR Industries, Inc.", "THOR Industries, Inc., together with its subsidiaries, "
                         "manufactures and sells recreational vehicles.") == "Manufactures and sells recreational vehicles."
    assert short_summary("Adobe Inc.", "Adobe Inc. operates as a technology company worldwide.") == "A technology company worldwide."
    assert short_summary("Synopsys Inc", "Synopsys, Inc. provides design IP.") == "Provides design IP."
    assert info_text("X Corp.", "Uranium", "X Corp. engages in uranium mining.") == "Uranium · <i>Uranium mining.</i>"
