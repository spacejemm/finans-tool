from datetime import date

from app.earnings import Upcoming, due_tiers, format_message, money_short, tier_to_send, tr_window


def test_tiers():
    assert tier_to_send(30, set()) is None
    assert tier_to_send(14, set()) == 14
    assert tier_to_send(10, {14}) is None         # 14 gün uyarısı zaten gitti
    assert tier_to_send(7, {14}) == 7
    assert tier_to_send(6, {14, 7}) is None
    assert tier_to_send(4, {14, 7}) == 5            # 5 gün kalayı kaçırdıysa yine de bir kez uyar
    assert tier_to_send(1, {14, 7, 5, 3}) == 1
    assert tier_to_send(0, {14, 7, 5, 3}) == 1      # gün içinde ilk kez görüldüyse yine de uyar
    assert tier_to_send(0, {14, 7, 5, 3, 1}) is None
    assert tier_to_send(-1, set()) is None         # geçmiş tarih


def test_first_seen_close_sends_only_nearest():
    assert tier_to_send(1, set()) == 1
    assert due_tiers(1) == [14, 7, 5, 3, 1]         # hepsi gönderildi sayılır, eskiler sonradan gelmez


def test_tr_window():
    # Kış saati: NY = UTC-5, TSİ = UTC+3 (8 saat fark)
    assert tr_window(date(2026, 12, 1), "bmo") == "TSİ ~14:00–17:30"
    assert tr_window(date(2026, 12, 1), "amc") == "TSİ ~00:00–02:00 (02.12)"
    # Yaz saati: 7 saat fark
    assert tr_window(date(2026, 7, 1), "bmo") == "TSİ ~13:00–16:30"
    assert tr_window(date(2026, 12, 1), "") == ""


def test_money_short():
    assert money_short(24_868_703_476) == "$24.87B"
    assert money_short(288_061_066) == "$288.06M"
    assert money_short(None) == "—"


def test_message():
    u = Upcoming("LLY", date(2027, 2, 2), "bmo", 4, 2026, 11.3163, 24_868_703_476)
    msg = format_message([(u, 1)], [("RKLB", date(2027, 2, 20), date(2027, 2, 24))], "09:00", frozenset({"LLY"}))
    assert "👁" not in msg
    assert msg.index("<b>Takip listesi</b>") < msg.index("LLY</b>")  # LLY takip başlığı altında
    assert msg.index("<b>Portföy</b>") < msg.index("RKLB</b>")       # RKLB portföy başlığı altında
    assert "yarın" in msg and "açılış öncesi" in msg and "mali Ç4 2026" in msg and "TSİ ~14:00–17:30" in msg
    assert "$11.32" in msg and "$24.87B" in msg
    assert "20.02.2027 → 24.02.2027" in msg
    assert "Kaynak: Finnhub" in msg
