from datetime import datetime, timedelta
from app.news_filter import Item, filter_items, mentions, name_aliases

NOW = datetime(2026, 11, 30, 12, 0)
ALIASES = {"AVGO": name_aliases("Broadcom Inc"), "MU": name_aliases("Micron Technology Inc"),
           "BE": name_aliases("Bloom Energy Corp"), "RKLB": name_aliases("Rocket Lab USA, Inc.")}


def mk(key, headline, hours_ago, related="", symbol="AVGO", summary=""):
    return Item(key, symbol, headline, related, NOW - timedelta(hours=hours_ago), summary)


def run(*items):
    filter_items(list(items), NOW, ALIASES)
    return {i.key: i.status for i in items}


def test_aliases():
    assert name_aliases("Rocket Lab USA, Inc.") == {"rocket lab"}
    assert name_aliases("Bloom Energy Corp") == {"bloom energy", "bloom"}
    assert "micron" in name_aliases("Micron Technology Inc")


def test_short_ticker_needs_marker():
    assert mentions("BE", set(), "Shares of Bloom (NYSE: BE) rose")
    assert not mentions("BE", set(), "Stocks could BE volatile")


def test_duplicate_merged_keeps_first():
    r = run(mk("a", "Broadcom shares jump after strong AI chip demand", 10),
            mk("b", "Broadcom shares jump after strong AI chip demand report", 9))
    assert r == {"a": "normal", "b": "duplicate"}


def test_old_listicle_is_noise_but_fresh_is_kept():
    r = run(mk("old", "3 Stocks to Buy Right Now Including Broadcom", 20),
            mk("new", "5 Stocks to Buy Right Now Including Micron", 1, symbol="MU"))
    assert r == {"old": "noise", "new": "normal"}


def test_important_only_if_relevant():
    r = run(mk("x", "Broadcom raises guidance", 30), mk("y", "SpaceX-Tesla merger could happen", 1))
    assert r == {"x": "important", "y": "unrelated"}


def test_relevance_uses_summary():
    assert run(mk("s", "Chip stocks rally", 1, summary="Broadcom led the gains.")) == {"s": "normal"}


def test_real_news_not_lost():
    ALIASES["CRWD"] = name_aliases("CrowdStrike Holdings, Inc.")
    r = run(mk("a", "Alphabet Just Shared Bad News For Broadcom Investors. Here's Why I'm Not Selling.", 30),
            mk("c", "CrowdStrike Is Buying Zscaler for $43.9 Billion. Don't Get Too Comfortable Yet.", 30, symbol="CRWD"))
    assert r == {"a": "important", "c": "important"}


def test_important_needs_company_in_headline():
    r = run(mk("m", "Micron stock rises as chipmakers rebound ahead of earnings", 1, symbol="MU"),
            mk("n", "Micron stock rises as chipmakers rebound ahead of earnings season", 1,
               summary="Broadcom also gained."))
    assert r == {"m": "important", "n": "normal"}


def test_iren_news_not_tagged_bloom():
    assert run(mk("i", "IREN Soars 8% as letter says contracts signed", 1, "IREN,BE,MSFT", "BE")) == {"i": "unrelated"}
