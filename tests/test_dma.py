from app.dma import classify, distance_pct, sma


def test_sma():
    assert sma([1, 2, 3, 4], 2) == 3.5
    assert sma([1], 2) is None


def test_distance():
    assert round(distance_pct(102, 100), 6) == 2.0
    assert round(distance_pct(95, 100), 6) == -5.0


def test_classify_levels():
    assert classify(110, 100) is None
    assert classify(104, 100) == "approaching"
    assert classify(101.5, 100) == "critical"


def test_classify_cross():
    assert classify(101, 100, prev_price=99, prev_average=100) == "cross_up"
    assert classify(99, 100, prev_price=101, prev_average=100) == "cross_down"


def test_no_false_cross_when_average_moves():
    # PANW vakası: dün fiyat dünün ortalamasının ÜSTÜNDEYDİ; bugünün ortalaması dünkü fiyatın üstüne çıktı -> kesişme değil
    assert classify(408.25, 366.91, prev_price=366.76, prev_average=366.01) is None


def test_expected_last_session():
    from datetime import date, datetime
    from app.jobs.update_prices import expected_last_session
    assert expected_last_session(datetime(2026, 11, 30, 18)) == date(2026, 11, 27)  # Pzt gündüz -> Cuma
    assert expected_last_session(datetime(2026, 11, 30, 23, 30)) == date(2026, 11, 30)  # Pzt gece -> Pzt
