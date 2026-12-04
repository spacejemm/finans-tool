"""Fiyatları günceller (geçmiş: Tiingo, canlı: Finnhub), DMA uyarılarını değerlendirir,
gerekenleri tek Telegram mesajında gönderir.

Kullanım:  python -m app.jobs.check_alerts            (gönderir)
           python -m app.jobs.check_alerts --dry-run  (sadece yazdırır, durumu değiştirmez)
"""
import sys

from sqlalchemy import select

from app.jobs import body, syms
from app.alerts import State, decide, signals_for, WINDOWS
from app.db import AlertState, SessionLocal, init_db
from app.dma import distance_pct, sma
from app.jobs.update_prices import update as update_prices
from app.jobs.update_quotes import refresh as refresh_quotes
from app.market import is_regular_session, tr_time
from app.portfolio import load_watchlist, tracked_symbols
from app.series import load_all_series
from app.telegram import esc, send_message

LABEL = {
    "critical": "ortalamaya çok yakın",
    "cross_up": "ortalamayı YUKARI kesti",
    "cross_down": "ortalamayı AŞAĞI kesti",
}
ICON = {"critical": "🟠", "cross_up": "🟢", "cross_down": "🔴"}


def format_message(sigs, live_time: str | None, watch: frozenset[str] = frozenset()) -> str:
    day = sigs[0].day.strftime("%d.%m.%Y")
    when = f"Seans içi · {live_time} TSİ (kapanışta kesinleşir)" if live_time else f"{day} ABD kapanışı"
    lines = ["<b>📊 finanstool · DMA uyarıları</b>", f"<i>{when}</i>", ""]
    for s in sorted(sigs, key=lambda x: abs(x.distance)):
        side = "üstünde" if s.distance >= 0 else "altında"
        tag = " 👁" if s.symbol in watch else ""
        lines.append(f"{ICON[s.kind]} <b>{esc(s.symbol)}</b>{tag} · {s.window} günlük {LABEL[s.kind]}")
        lines.append(f"   Fiyat ${s.price:,.2f} · SMA{s.window} ${s.average:,.2f} · %{abs(s.distance):.1f} {side}")
    src = (f"Finnhub canlı fiyat ({live_time} TSİ) + Tiingo günlük kapanışlar" if live_time
           else f"Tiingo günlük kapanış ({day})")
    if any(s.symbol in watch for s in sigs):
        lines += ["", "👁 = takip listesi"]
    lines += ["", f"<i>Kaynak: {src}; ortalamalar düzeltilmiş fiyatla</i>"]
    return "\n".join(lines)


def run(dry_run: bool = False) -> None:
    init_db()
    symbols = tracked_symbols()
    watch = frozenset(load_watchlist())
    failed = update_prices(symbols)
    if is_regular_session():
        failed += refresh_quotes(symbols)
    to_send, live_times = [], []
    with SessionLocal() as s:
        all_series = load_all_series(s, symbols)
        states = {(a.symbol, a.window): a for a in s.scalars(select(AlertState))}
        for sym in symbols:
            ser = all_series[sym]
            if not ser.closes:
                continue
            sigs = {g.window: g for g in signals_for(sym, ser.days, ser.closes)}
            for w in WINDOWS:
                avg = sma(ser.closes, w)
                if avg is None:
                    continue
                row = states.get((sym, w)) or AlertState(symbol=sym, window=w, armed=True)
                send, new = decide(State(row.armed, row.last_cross_day), sigs.get(w), distance_pct(ser.price, avg))
                if send:
                    to_send.append(sigs[w])
                    if ser.live:
                        live_times.append(ser.live_ts)
                if not dry_run:
                    row.armed, row.last_cross_day = new.armed, new.last_cross_day
                    s.add(row)
        if to_send:
            msg = format_message(to_send, tr_time(max(live_times)) if live_times else None, watch)
            print(body(msg))
            if not dry_run:
                send_message(msg)  # gönderim başarısızsa durum kaydedilmez, sonraki çalıştırmada tekrar denenir
        else:
            print("Gönderilecek uyarı yok.")
        if not dry_run:
            s.commit()
    if failed:
        print(f"Uyarı: verisi çekilemeyen hisseler: {syms(failed)}")


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv)
