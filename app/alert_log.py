"""Gönderilen uyarıların kaydı: işler mesajı gönderdikten sonra yazar, panel son günleri gösterir."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from app.db import SentAlert
from app.market import TR

KEEP_DAYS = 180  # daha eski kayıtlar her yazımda silinir (tablo büyümesin)

SOURCE_TEXT = {"dma": "DMA", "earnings": "Bilanço takvimi", "result": "Bilanço sonucu", "summary": "Gün sonu özeti", "weekly": "Haftalık rapor"}


def log_sent(s, source: str, items: list[tuple[str, str]]) -> None:
    """items: (sembol, kısa açıklama). Commit çağırana aittir."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for sym, text in items:
        s.add(SentAlert(sent_at=now, source=source, symbol=sym, text=text[:200]))
    s.execute(delete(SentAlert).where(SentAlert.sent_at < now - timedelta(days=KEEP_DAYS)))


@dataclass
class LoggedAlert:
    when: str       # TSİ, "09.12 18:15"
    source: str
    symbol: str
    text: str


def recent(s, days: int = 7, limit: int = 60) -> list[LoggedAlert]:
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    rows = s.scalars(select(SentAlert).where(SentAlert.sent_at >= since)
                     .order_by(SentAlert.sent_at.desc(), SentAlert.id).limit(limit))
    return [LoggedAlert(r.sent_at.replace(tzinfo=timezone.utc).astimezone(TR).strftime("%d.%m %H:%M"),
                        SOURCE_TEXT.get(r.source, r.source), r.symbol, r.text) for r in rows]
