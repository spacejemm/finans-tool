"""Bekçi: işlerin gerçekten çalıştığını verinin tazeliğinden kontrol eder; sorun varsa Telegram'a yazar, yoksa susar.
Sabah işinin sonunda çalışır (her durumda). İşin hata vermesi ayrıca workflow'lardaki 'Hata bildirimi' adımıyla gelir;
bu kontrol hatasız ama hiç çalışmamış ya da veri getirmemiş işleri yakalar.
Not: ABD resmi tatillerini bilmez; tatil ertesi sabah fiyat/canlı fiyat uyarısı yanlış alarm olabilir.

Kullanım:  python -m app.jobs.watchdog            (sorun varsa gönderir)
           python -m app.jobs.watchdog --dry-run  (sadece yazdırır)
"""
import sys
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select

from app.db import Earnings, News, Price, Quote, SessionLocal, init_db
from app.jobs import body
from app.jobs.update_prices import expected_last_session
from app.market import ny_date
from app.portfolio import tracked_symbols
from app.telegram import esc, send_message


def find_problems(now: datetime, symbols: list[str], last_days: dict[str, date], last_quote: datetime | None,
                  last_news: datetime | None, last_earn: datetime | None) -> list[str]:
    """now ve zamanlar UTC (tz'siz). Sorunları okunur cümleler olarak döner."""
    out = []
    target = expected_last_session(now.replace(tzinfo=timezone.utc))
    late = sorted(s for s in symbols if s in last_days and last_days[s] < target)
    if late:
        out.append(f"Kapanış fiyatı eksik ({target:%d.%m}): {len(late)} hisse ({', '.join(late[:8])}"
                   f"{'…' if len(late) > 8 else ''}). Kapanış sonrası turları çalışmamış olabilir.")
    if last_quote is None or ny_date(last_quote.replace(tzinfo=timezone.utc)) < target:
        when = f"{last_quote:%d.%m %H:%M} UTC" if last_quote else "hiç"
        out.append(f"Son seansta canlı fiyat çekilmemiş (son: {when}). Seans içi DMA kontrolü çalışmamış olabilir.")
    if last_news is None or now - last_news > timedelta(hours=36):
        out.append("Son 36 saatte yeni haber kaydedilmemiş. Haber işi çalışmamış olabilir.")
    if last_earn is None or now - last_earn > timedelta(hours=30):
        out.append("Bilanço takvimi son 30 saatte yenilenmemiş. Sabah işi (bilanço kısmı) çalışmamış olabilir.")
    return out


def run(dry_run: bool = False) -> None:
    init_db()
    symbols = tracked_symbols()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        last_days = dict(s.execute(select(Price.symbol, func.max(Price.day))
                                   .where(Price.symbol.in_(symbols)).group_by(Price.symbol)).all())
        last_quote = s.scalar(select(func.max(Quote.fetched_at)))
        last_news = s.scalar(select(func.max(News.published_at)))
        last_earn = s.scalar(select(func.max(Earnings.fetched_at)))
    problems = find_problems(now, symbols, last_days, last_quote, last_news, last_earn)
    if not problems:
        print("Bekçi: her şey yolunda.")
        return
    msg = "\n".join(["<b>🩺 finanstool · bekçi</b>", "<i>Bazı işler çalışmamış görünüyor</i>", ""]
                    + [f"• {esc(p)}" for p in problems])
    print(body(msg))
    if not dry_run:
        send_message(msg, loud=True)


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv)
