"""Bilanço sonucu: izleme penceresi ve Telegram mesajı (saf mantık, ağ yok)."""
from datetime import date, datetime, time, timedelta, timezone

from app.db import EarningsResult
from app.earnings import HOUR_TEXT, money_short
from app.market import NY, TR
from app.telegram import esc, sections

# ABD saatiyle izleme pencereleri; bu aralıkta SEC dakikada bir yoklanır
WINDOWS = {"bmo": (time(6, 0), time(9, 45)), "amc": (time(15, 45), time(18, 30))}
TAIL = timedelta(minutes=60)  # pencere bittikten sonra eksik rakamlar için beklenen süre


def mode_for(ny_dt: datetime) -> str:
    """Çalıştığı saate göre hangi pencere (öğleden önce: bmo, sonra: amc)."""
    return "bmo" if ny_dt.hour < 12 else "amc"


def covers(hour: str, mode: str) -> bool:
    """Finnhub saati bu pencereye düşer mi. Saati belli olmayan ('' / dmh) iki pencerede de izlenir."""
    return hour == mode or hour not in ("bmo", "amc")


def window(day: date, mode: str) -> tuple[datetime, datetime]:
    a, b = WINDOWS[mode]
    return (datetime.combine(day, a, NY).astimezone(timezone.utc),
            datetime.combine(day, b, NY).astimezone(timezone.utc))


def compare(act: float | None, est: float | None) -> str:
    """'✅ beklentinin %3.2 üstünde' gibi. Beklenti yoksa boş."""
    if act is None or est is None:
        return ""
    if round(act, 2) == round(est, 2):
        return "🟰 beklentiye eşit"
    pct = abs(act - est) / abs(est) * 100 if est else None
    word = "üstünde" if act > est else "altında"
    icon = "✅" if act > est else "❌"
    return f"{icon} beklentinin {'%' + format(pct, '.1f') + ' ' if pct is not None else ''}{word}"


def _tr(ts_utc: datetime) -> str:
    return ts_utc.replace(tzinfo=timezone.utc).astimezone(TR).strftime("%d.%m %H:%M")


def format_result(r: EarningsResult, watch: frozenset[str]) -> str:
    def render(r: EarningsResult) -> list[str]:
        q = f" · mali Ç{r.quarter} {r.year}" if r.quarter and r.year else ""
        when = "açıkladı" if r.detected_by == "SEC" else "açıklamış (rakamlardan tespit)"
        out = [f"📣 <b>{esc(r.symbol)}</b> bilançosunu {when} · {_tr(r.announced_at)} TSİ",
               f"   {HOUR_TEXT.get(r.hour, r.hour) or 'saat belirtilmemişti'}{q}"]
        if r.eps_act is not None:
            est = f" · beklenti ${r.eps_est:,.2f}" if r.eps_est is not None else ""
            out.append(f"   EPS ${r.eps_act:,.2f}{est} · {compare(r.eps_act, r.eps_est)}".rstrip(" ·"))
        else:
            est = f" (beklenti ${r.eps_est:,.2f})" if r.eps_est is not None else ""
            out.append(f"   EPS ⏳ bekleniyor{est}")
        if r.rev_act is not None:
            est = f" · beklenti {money_short(r.rev_est)}" if r.rev_est is not None else ""
            out.append(f"   Gelir {money_short(r.rev_act)}{est} · {compare(r.rev_act, r.rev_est)}".rstrip(" ·"))
        else:
            est = f" (beklenti {money_short(r.rev_est)})" if r.rev_est is not None else ""
            out.append(f"   Gelir ⏳ bekleniyor{est}")
        if r.url:
            out.append(f"   📄 <a href=\"{esc(r.url)}\">Basın bülteni (SEC)</a>")
        return out

    lines = ["<b>📣 finanstool · Bilanço sonucu</b>", ""]
    lines += sections([r], lambda r: r.symbol, render, watch)
    src = ["SEC EDGAR (açıklanma)"] if r.detected_by == "SEC" else []
    if r.eps_source:
        src.append(f"{r.eps_source} (EPS{', gelir' if r.rev_act is not None and r.eps_source == 'Finnhub' else ''})")
    if r.rev_act is not None and r.eps_source != "Finnhub":
        src.append("Finnhub (gelir)")
    src.append("beklentiler: Finnhub")
    lines += ["", f"<i>Kaynak: {'; '.join(src)}. EPS, analist beklentisiyle kıyaslanan (genelde düzeltilmiş) rakamdır.</i>"]
    return "\n".join(lines)
