from datetime import date
from app.alerts import Signal, State, decide, instant_in_session

D1, D2 = date(2026, 11, 27), date(2026, 11, 30)


def sig(kind, day=D1, dist=1.0):
    return Signal("VOO", 200, kind, 100, 99, dist, day)


def test_critical_sent_once_until_rearmed():
    send, s = decide(State(), sig("critical"), 1.0)
    assert send and not s.armed
    send, s = decide(s, sig("critical", D2), 1.5)
    assert not send                      # hâlâ yakın: tekrar yok
    send, s = decide(s, None, 8.0)       # %7'den uzaklaştı -> yeniden kuruldu
    assert not send and s.armed
    send, s = decide(s, sig("critical", D2), 1.0)
    assert send


def test_cross_once_per_day():
    send, s = decide(State(), sig("cross_up"), 0.2)
    assert send
    send, s = decide(s, sig("cross_up"), 0.2)
    assert not send                      # aynı gün ikinci çalıştırma
    send, s = decide(s, sig("cross_down", D2), -0.3)
    assert send


def test_approaching_never_instant():
    send, _ = decide(State(), sig("approaching", dist=4.0), 4.0)
    assert not send


def test_describe_status():
    from app.portfolio_view import describe
    assert describe(Signal("VOO", 200, "cross_up", 100, 99, 1.0, D1)) == "SMA200'ün üstüne çıktı"
    assert describe(Signal("VOO", 50, "cross_down", 100, 101, -1.0, D1)) == "SMA50'nin altına indi"
    assert describe(Signal("VOO", 50, "critical", 100, 98.6, 1.42, D1)) == "SMA50'ye %1.4 yakın (üstünde)"
    assert describe(Signal("VOO", 200, "approaching", 100, 104, -3.8, D1)) == "SMA200'e %3.8 yakın (altında)"


def test_sections_groups_portfolio_then_watch():
    from app.telegram import sections
    out = sections(["NVDA", "LLY", "AMD"], lambda s: s, lambda s: [s], frozenset({"LLY"}))
    assert out == ["<b>Portföy</b>", "NVDA", "AMD", "", "<b>Takip listesi</b>", "LLY"]
    assert sections(["NVDA"], lambda s: s, lambda s: [s], frozenset()) == ["<b>Portföy</b>", "NVDA"]
    assert sections([], lambda s: s, lambda s: [s], frozenset()) == []


def test_session_only_clear_crosses():
    assert instant_in_session(sig("cross_up", dist=1.4))
    assert instant_in_session(sig("cross_down", dist=-1.0))
    assert not instant_in_session(sig("cross_up", dist=0.4))   # kıl payı: kapanışa kalır
    assert not instant_in_session(sig("critical", dist=0.5))   # yakınlık: kapanışa kalır
    assert not instant_in_session(None)


def test_silent_rules():
    from datetime import datetime, timezone
    from app.telegram import silent
    day = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)    # 18:00 TSİ
    night = datetime(2026, 12, 9, 23, 30, tzinfo=timezone.utc)  # 02:30 TSİ
    assert not silent(True, day)
    assert silent(False, day)
    assert silent(True, night)
