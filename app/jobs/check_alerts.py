"""Fiyatları günceller (geçmiş: Tiingo, canlı: Finnhub), DMA uyarılarını değerlendirir,
gerekenleri tek Telegram mesajında gönderir.

Kullanım:  python -m app.jobs.check_alerts            (gönderir)
           python -m app.jobs.check_alerts --dry-run  (sadece yazdırır, durumu değiştirmez)
           python -m app.jobs.check_alerts --daily-summary
               (kapanış sonrası: veri tamamsa günde bir kez gün sonu portföy özeti, DMA uyarılarıyla aynı mesajda)
           python -m app.jobs.check_alerts --hold-if-incomplete
               (kapanış sonrası ara turlar: verisi çekilemeyen hisse varsa sadece fiyatları kaydeder, uyarıyı
                değerlendirmez; son tur hepsini tek mesajda gönderir)
"""
import sys

from sqlalchemy import select

from app.jobs import body, syms
from app.alert_log import log_sent
from app.daily_summary import KEY, already_sent, format_summary, index_changes, key_text
from app.portfolio_view import build_view
from app.alerts import State, decide, instant_in_session, signals_for, WINDOWS
from app.db import AlertState, SessionLocal, init_db
from app.dma import distance_pct, sma
from app.jobs.update_prices import update as update_prices
from app.jobs.update_quotes import refresh as refresh_quotes
from app.market import is_regular_session, tr_time
from app.portfolio import load_watchlist, tracked_symbols
from app.series import load_all_series
from app.telegram import esc, sections, send_message

LABEL = {
    "critical": "ortalamaya çok yakın",
    "cross_up": "ortalamayı YUKARI kesti",
    "cross_down": "ortalamayı AŞAĞI kesti",
}
ICON = {"critical": "🟠", "cross_up": "🟢", "cross_down": "🔴"}


def build_summary(s, all_series) -> tuple[str | None, object]:
    """Gün sonu özeti (bugün gönderilmediyse). Paneldeki hesapla aynı (build_view)."""
    v = build_view()
    day = v.last_close_day
    if not day or already_sent(s, day):
        return None, day
    return format_summary(day, v.rows, index_changes(all_series)), day


def describe(s, live: bool) -> str:
    side = "üstünde" if s.distance >= 0 else "altında"
    return (f"{s.window} günlük {LABEL[s.kind]} · %{abs(s.distance):.1f} {side}"
            + (" (seans içi)" if live else " (kapanış)"))


def format_message(sigs, live_time: str | None, watch: frozenset[str] = frozenset()) -> str:
    day = sigs[0].day.strftime("%d.%m.%Y")
    when = f"Seans içi · {live_time} TSİ (kapanışta kesinleşir)" if live_time else f"{day} ABD kapanışı"
    lines = ["<b>📊 finanstool · DMA uyarıları</b>", f"<i>{when}</i>", ""]
    def render(s) -> list[str]:
        side = "üstünde" if s.distance >= 0 else "altında"
        return [f"{ICON[s.kind]} <b>{esc(s.symbol)}</b> · {s.window} günlük {LABEL[s.kind]}",
                f"   Fiyat ${s.price:,.2f} · SMA{s.window} ${s.average:,.2f} · %{abs(s.distance):.1f} {side}"]

    lines += sections(sorted(sigs, key=lambda x: abs(x.distance)), lambda s: s.symbol, render, watch)
    src = (f"Finnhub canlı fiyat ({live_time} TSİ) + Tiingo günlük kapanışlar" if live_time
           else f"Tiingo günlük kapanış ({day})")
    lines += ["", f"<i>Kaynak: {src}; ortalamalar düzeltilmiş fiyatla</i>"]
    return "\n".join(lines)


def run(dry_run: bool = False, hold_if_incomplete: bool = False, daily_summary: bool = False) -> None:
    init_db()
    symbols = tracked_symbols()
    watch = frozenset(load_watchlist())
    failed = update_prices(symbols)
    in_session = is_regular_session()
    if in_session:
        failed += refresh_quotes(symbols)
    if hold_if_incomplete and failed:
        print(f"Bekletildi: {syms(failed)} eksik; uyarılar son turda tek mesajla gönderilecek.")
        return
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
                sig = sigs.get(w)
                if in_session and not instant_in_session(sig):
                    sig = None  # kapanış sonrası mesaja kalır
                send, new = decide(State(row.armed, row.last_cross_day), sig, distance_pct(ser.price, avg))
                if send:
                    to_send.append(sig)
                    if in_session and ser.live:
                        live_times.append(ser.live_ts)
                if not dry_run:
                    row.armed, row.last_cross_day = new.armed, new.last_cross_day
                    s.add(row)
        summary, day = None, None
        if daily_summary and not in_session:
            summary, day = build_summary(s, all_series)
        parts = [p for p in (summary, format_message(to_send, tr_time(max(live_times)) if live_times else None, watch)
                             if to_send else None) if p]
        if parts:
            msg = "\n\n".join(parts)
            print(body(msg))
            if not dry_run:
                # sesli: seans içinde portföyden net kesişme; kapanış özeti ve takip listesi sessiz
                loud = in_session and any(g.symbol not in watch for g in to_send)
                send_message(msg, loud=loud)  # gönderim başarısızsa durum kaydedilmez, sonraki çalıştırmada tekrar denenir
                log_sent(s, "dma", [(g.symbol, describe(g, bool(live_times))) for g in to_send])
                if summary:
                    log_sent(s, "summary", [(KEY, key_text(day))])
        else:
            print("Gönderilecek uyarı yok.")
        if not dry_run:
            s.commit()
    if failed:
        print(f"Uyarı: verisi çekilemeyen hisseler: {syms(failed)}")


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv, hold_if_incomplete="--hold-if-incomplete" in sys.argv,
        daily_summary="--daily-summary" in sys.argv)
