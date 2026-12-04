"""Bilanço takvimi: uyarı kademeleri ve metinler (saf mantık, DB/ağ yok)."""
from dataclasses import dataclass
from datetime import date, datetime, time

from app.market import NY, TR
from app.telegram import sections

TIERS = (14, 7, 5, 3, 1)  # kaç gün kala uyarılır (her kademe bilanço başına bir kez)
# Finnhub kesin saat vermez; şirketlerin tipik açıklama aralıkları (New York saati)
TYPICAL_NY = {"bmo": (time(6, 0), time(9, 30)), "amc": (time(16, 0), time(18, 0))}
CALENDAR_DAYS = 30  # panelde ve özette gösterilen pencere

HOUR_TEXT = {
    "bmo": "ABD açılış öncesi",
    "amc": "ABD kapanış sonrası",
    "dmh": "seans içi",
    "": "saati belli değil",
}


@dataclass
class Upcoming:
    symbol: str
    day: date
    hour: str = ""
    quarter: int | None = None
    year: int | None = None
    eps_est: float | None = None
    rev_est: float | None = None


def tier_to_send(days_left: int, sent: set[int]) -> int | None:
    """Gönderilecek kademe. Birden fazla kademe vadesi geldiyse (ör. ilk çekişte 5 gün kalmış)
    sadece en yakını gönderilir; çağıran taraf vadesi gelen tüm kademeleri gönderildi sayar."""
    if days_left < 0:
        return None
    due = [t for t in TIERS if days_left <= t]
    if not due or min(due) in sent:
        return None
    return min(due)


def due_tiers(days_left: int) -> list[int]:
    return [t for t in TIERS if days_left <= t]


def when_text(days_left: int) -> str:
    return {0: "bugün", 1: "yarın"}.get(days_left, f"{days_left} gün sonra")


def tr_window(day: date, hour: str) -> str:
    """Tipik açıklama aralığı TSİ olarak; TSİ tarihi ABD tarihinden farklıysa tarihi de yazar."""
    if hour not in TYPICAL_NY:
        return ""
    a, b = (datetime.combine(day, x, NY).astimezone(TR) for x in TYPICAL_NY[hour])
    date_part = f" ({a.strftime('%d.%m')})" if a.date() != day else ""
    return f"TSİ ~{a.strftime('%H:%M')}–{b.strftime('%H:%M')}{date_part}"


def money_short(v: float | None) -> str:
    if v is None:
        return "—"
    for div, suf in ((1e9, "B"), (1e6, "M")):
        if abs(v) >= div:
            return f"${v / div:,.2f}{suf}"
    return f"${v:,.0f}"


def format_message(items: list[tuple[Upcoming, int]], changed: list[tuple[str, date, date]],
                   fetched_tr: str, watch: frozenset[str] = frozenset()) -> str:
    """items: (bilanço, kalan gün); changed: (hisse, eski tarih, yeni tarih)."""
    lines = ["<b>📅 finanstool · Bilanço takvimi</b>", ""]
    def render(item) -> list[str]:
        u, left = item
        q = f" · mali Ç{u.quarter} {u.year}" if u.quarter and u.year else ""
        win = tr_window(u.day, u.hour)
        out = [f"🗓 <b>{u.symbol}</b> · {when_text(left)}, {u.day.strftime('%d.%m.%Y')}{q}",
               f"   {HOUR_TEXT.get(u.hour, u.hour)}" + (f" · {win}" if win else "")]
        if u.eps_est is not None or u.rev_est is not None:
            eps = f"${u.eps_est:,.2f}" if u.eps_est is not None else "—"
            out.append(f"   Beklenti: EPS {eps} · Gelir {money_short(u.rev_est)}")
        return out

    def render_changed(c) -> list[str]:
        sym, old, new = c
        return [f"🔁 <b>{sym}</b> · bilanço tarihi değişti: {old.strftime('%d.%m.%Y')} → {new.strftime('%d.%m.%Y')}"]

    lines += sections(sorted(items, key=lambda x: x[1]), lambda x: x[0].symbol, render, watch)
    if changed:
        if items:
            lines.append("")
        lines += sections(changed, lambda c: c[0], render_changed, watch)
    lines += ["", f"<i>Kaynak: Finnhub bilanço takvimi ({fetched_tr} TSİ); tarihler ABD saatine göre, "
                  "TSİ saatleri şirketlerin tipik açıklama aralığıdır</i>"]
    return "\n".join(lines)
