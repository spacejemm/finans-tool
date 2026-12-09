from app.alert_log import log_sent, recent
from app.db import SessionLocal, init_db


def test_log_and_recent():
    init_db()
    with SessionLocal() as s:
        log_sent(s, "dma", [("AAA", "50 günlük ortalamayı YUKARI kesti · %1.4 üstünde (seans içi)")])
        log_sent(s, "result", [("BBB", "Bilanço açıklandı (09.12)")])
        s.commit()
        got = recent(s)
    assert {(a.symbol, a.source) for a in got} >= {("AAA", "DMA"), ("BBB", "Bilanço sonucu")}
    assert all(len(a.when) == 11 for a in got)  # "09.12 18:15"
