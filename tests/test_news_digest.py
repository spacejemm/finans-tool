from datetime import datetime

from app.jobs.morning_news import split_messages, window_hours
from app.news_digest import Deduper, NewsRow, pick_agenda, pick_company, pick_macro

T = datetime(2026, 12, 9, 12, 0)


def row(sym, headline, status="normal", minute=0):
    return NewsRow(sym, headline, "https://x", "Reuters", T.replace(minute=minute), status)


def test_company_caps_clickbait_and_dupes():
    rows = [row("NVDA", "Nvidia beats earnings estimates", "important", 1),
            row("NVDA", "Nvidia beats earnings estimates again", "important", 2),
            row("NVDA", "Wedbush Raises Nvidia Target. Is It Still Too Low?", "important", 3),
            row("NVDA", "Nvidia signs deal with Saudi fund", "important", 4),
            row("NVDA", "Nvidia CEO resigns", "important", 5),
            row("AMD", "AMD cuts guidance", "normal", 6)]
    got = pick_company(rows, {"NVDA", "AMD"}, 2, 10, Deduper())
    assert [r.headline for r in got] == ["Nvidia CEO resigns", "Nvidia signs deal with Saudi fund"]


def test_agenda_people_need_econ_for_trump():
    rows = [row("MSFT", "Trump shares snow globe with friend"),
            row("MSFT", "Trump presses Fed for lower rates", minute=1),
            row("CRWV", "Anthropic CEO Dario Amodei warns against an AI pause", "unrelated", 2)]
    labels = [l for l, _ in pick_agenda(rows, 2, 10, Deduper())]
    assert labels == ["Dario Amodei", "Trump"]


def test_macro_fed_first_then_us():
    rows = [row("@MACRO", "Rupee drifts higher ahead of Fed", minute=5),
            row("@MACRO", "ECB to hike rates", minute=4),
            row("@MACRO", "Senate passes spending bill to avert government shutdown", minute=3),
            row("@FED", "Federal Reserve issues FOMC statement", minute=1)]
    got = [r.headline for r in pick_macro(rows, 3, Deduper())]
    assert got[0].startswith("Federal Reserve") and "ECB to hike rates" not in got


def test_split_and_window():
    lines = [f"• haber {i} " + "x" * 200 for i in range(40)]
    msgs = split_messages("H", [("A", lines)], "F")
    assert len(msgs) >= 2 and all(len(m) <= 4000 for m in msgs) and msgs[-1].endswith("F")
    assert window_hours(datetime(2026, 12, 14, 6, 0).astimezone()) in (24, 72)


def test_labels_and_fed_policy():
    from app.news_digest import agenda_label, is_macro
    assert agenda_label("Nvidia Lawyer Saw No Red Flags Where Alice Huang Worked") is None
    assert agenda_label("Jensen Huang appears before Congress") == "Jensen Huang"
    assert agenda_label("Nvidia, Palo Alto, Anthropic, and More Stocks That Explain Today's Market") is None
    fed = lambda h: NewsRow("@FED", h, "https://x", "Fed duyuru", T, "normal")  # noqa: E731
    assert not is_macro(fed("Federal Reserve Board announces approval of application by First Bancorp"))
    assert is_macro(fed("Federal Reserve issues FOMC statement"))


def test_split_untitled_section_has_no_empty_heading():
    msgs = split_messages("H", [("", [f"satır {i} " + "y" * 300 for i in range(30)])], "")
    assert len(msgs) >= 2 and all("<b></b>" not in m for m in msgs)
    assert msgs[1].startswith("H (devam)")
