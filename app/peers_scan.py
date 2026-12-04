"""Haftalık bağlantılı şirket taraması: bu hafta bilanço açıklayan, takip etmediğimiz ama hisselerimizin rakibi olan
şirketleri bulur; Telegram mesajı ve onay butonlarını üretir (saf mantık, ağ yok)."""
import re
from dataclasses import dataclass
from datetime import date

from app.db import Suggestion
from app.earnings import HOUR_TEXT, money_short
from app.telegram import esc, sections

DAYS = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
MAX_SUGGESTIONS = 15  # mesaj ve buton sayısı makul kalsın
MAX_INFO_SHOWS = 5  # şirket tanıtımı en fazla kaç mesajda gösterilir
MIN_CAP = 2_000  # $ milyon; altı çok küçük şirket (Finnhub rakip listesi geniş, küçükler çoğunlukla gürültü)


@dataclass
class Link:
    symbol: str
    day: date
    hour: str
    related: list[str]  # bağlı olduğu bizim semboller (portföy önce)


def find_links(calendar: list[dict], tracked: list[str], held: set[str], peers: dict[str, list[str]]) -> list[Link]:
    """calendar: [{symbol, day, hour}]. Takip etmediğimiz ve bizim bir hissemizin rakibi olan şirketler.
    Sıra: portföye bağlı olanlar önce, sonra bağlantı sayısı, sonra tarih."""
    tracked_set = set(tracked)
    seen, out = set(), []
    for e in sorted(calendar, key=lambda x: (x["day"], x["symbol"])):
        sym = e["symbol"]
        if sym in tracked_set or sym in seen:
            continue
        related = [t for t in tracked if sym in peers.get(t, [])]
        if related:
            seen.add(sym)
            related.sort(key=lambda t: (t not in held, tracked.index(t)))
            out.append(Link(sym, e["day"], e["hour"], related))
    out.sort(key=lambda l: (not any(r in held for r in l.related), -len(l.related), l.day, l.symbol))
    return out


def _related_text(related: list[str], held: set[str]) -> str:
    p = [r for r in related if r in held]
    w = [r for r in related if r not in held]
    parts = ([f"{', '.join(p)} (portföy)"] if p else []) + ([f"{', '.join(w)} (takip)"] if w else [])
    return " · ".join(parts)


def format_weekly(sugs: list[Suggestion], held: set[str], week: date) -> tuple[str, list[list[tuple[str, str]]]]:
    """Mesaj metni ve bekleyen öneriler için butonlar. Başlıklar: portföye bağlı / sadece takip listesine bağlı."""
    def render(sg: Suggestion) -> list[str]:
        when = f"{DAYS[sg.day.weekday()]} {sg.day.strftime('%d.%m')}"
        hour = HOUR_TEXT.get(sg.hour, sg.hour)
        cap = f" · piyasa değeri {money_short(sg.market_cap * 1e6)}" if sg.market_cap else ""
        out = [f"🔗 <b>{esc(sg.symbol)}</b> · {when}" + (f", {hour}" if hour else "") + cap]
        out += [f"   {line}" for line in (sg.info or "").split("\n") if line]
        out.append(f"   Rakibi: {esc(_related_text(sg.related.split(','), held))}")
        if sg.status == "added":
            out.append("   ✅ takibe eklendi")
        return out

    def group(sg: Suggestion) -> str:  # sections() takip listesini ayırır; burada "sadece takibe bağlı" anlamında
        return "P" if any(r in held for r in sg.related.split(",")) else "W"

    end = date.fromordinal(week.toordinal() + 4)
    lines = ["<b>🔗 finanstool · Bu haftanın bağlantılı bilançoları</b>",
             f"<i>{week.strftime('%d.%m')}–{end.strftime('%d.%m')} · takip etmediğin ama hisselerinin rakibi olan şirketler</i>",
             ""]
    lines += sections(sugs, group, render, frozenset({"W"}))
    lines += ["", "<i>Kaynak: Finnhub bilanço takvimi ve rakip listesi (aynı sektör; tedarikçi/müşteri ilişkisi dahil değil). "
                  "Eklemek istediğinin butonuna bas (15-20 dk içinde eklenir); basmadıkların için bir şey yapılmaz.</i>"]
    buttons = [[(f"➕ {sg.symbol} takibe ekle", f"s:{sg.id}:a")] for sg in sugs if sg.status == "pending"]
    return "\n".join(lines), buttons


def parse_callback(data: str) -> tuple[int, str] | None:
    """'s:<id>:a' → (id, 'added'); tanınmayan → None."""
    parts = (data or "").split(":")
    if len(parts) != 3 or parts[0] != "s" or not parts[1].isdigit() or parts[2] != "a":
        return None
    return int(parts[1]), "added"


LEAD = re.compile(r"^(?:together with its subsidiaries,\s*|through its subsidiaries,\s*|operates as\s+|engages in\s+)+", re.I)


def short_summary(name: str, summary: str, max_len: int = 140) -> str:
    """Açıklamanın başındaki şirket adını ve kalıp ifadeleri atar: 'THOR Industries, Inc., together with its
    subsidiaries, manufactures RVs.' → 'Manufactures RVs.'"""
    text = summary or ""
    if name and text.startswith(name):
        text = text[len(name):].lstrip(" ,")
    else:  # ad farklı yazılmışsa (ör. 'Synopsys, Inc.' / 'Synopsys Inc') ilk virgüle kadar olan unvanı at
        text = re.sub(r"^[^,.]*?,?\s*\b(?:Inc|Corp|Corporation|Ltd|Co|Company|plc|N\.V|S\.A)\.?,?\s+", "", text)
    text = LEAD.sub("", text)
    text = text[:1].upper() + text[1:]
    if len(text) > max_len:
        text = text[:max_len].rsplit(" ", 1)[0].rstrip(",;") + "…"
    return text


def info_text(name: str, industry: str, summary: str) -> str:
    """Öneri satırının altındaki tek satırlık tanıtım (HTML): sektör · ne iş yaptığı."""
    short = short_summary(name, summary)
    parts = ([esc(industry)] if industry else []) + ([f"<i>{esc(short)}</i>"] if short else [])
    return " · ".join(parts)
