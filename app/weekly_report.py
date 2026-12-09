"""Cuma haftalık sektör raporu: 11 SPDR sektör ETF'inin haftalık % değişimi (metin ısı haritası), endeks ve portföy kıyası,
haftanın en çok konuşulan makro ve gündem haberleri."""
from datetime import date, timedelta

from app.news_digest import Story
from app.telegram import esc

SECTORS = [("XLK", "Teknoloji"), ("XLC", "İletişim"), ("XLY", "Tüketici (lüks)"), ("XLP", "Temel tüketim"),
           ("XLF", "Finans"), ("XLV", "Sağlık"), ("XLI", "Sanayi"), ("XLE", "Enerji"), ("XLB", "Hammadde"),
           ("XLU", "Kamu hizmetleri"), ("XLRE", "Gayrimenkul")]
INDEXES = [("SPY", "S&P 500"), ("QQQ", "Nasdaq 100")]


def week_bounds(days: list[date]) -> tuple[int, int] | None:
    """(önceki haftanın son işlem günü indeksi, bu haftanın son işlem günü indeksi)."""
    if not days:
        return None
    end = len(days) - 1
    monday = days[end] - timedelta(days=days[end].weekday())
    prev = max((i for i, d in enumerate(days) if d < monday), default=None)
    return (prev, end) if prev is not None else None


def weekly_pct(days: list[date], closes: list[float]) -> float | None:
    b = week_bounds(days)
    return (closes[b[1]] / closes[b[0]] - 1) * 100 if b else None


def heat(p: float) -> str:
    return "🟩" if p >= 3 else "🟢" if p >= 1 else "⚪" if p > -1 else "🔴" if p > -3 else "🟥"


def _story(st: Story) -> str:
    r = st.lead
    more = f" ({st.sources} kaynak)" if st.sources > 1 else ""
    return f"• <a href=\"{esc(r.url)}\">{esc(r.headline)}</a> <i>· {esc(r.source)}{esc(more)}</i>"


def format_report(week_end: date, sectors: list[tuple[str, str, float]], indexes: list[tuple[str, float]],
                  portfolio: tuple[float, list[tuple[str, float]]] | None,
                  macro: list[Story], agenda: list[Story]) -> str:
    lines = [f"<b>🗺 finanstool · Haftalık sektör raporu</b>",
             f"<i>{week_end - timedelta(days=week_end.weekday()):%d.%m}–{week_end:%d.%m.%Y} haftası, kapanışlara göre</i>", ""]
    if sectors:
        rows = [f"{heat(p)} {name:<16}{sym:<5}{p:+6.2f}%" for sym, name, p in sorted(sectors, key=lambda x: -x[2])]
        lines += ["<b>Sektörler</b>", "<pre>" + esc("\n".join(rows)) + "</pre>"]
    if indexes:
        lines.append("Endeksler: " + " · ".join(f"{esc(n)} {p:+.2f}%" for n, p in indexes))
    if portfolio:
        pct, movers = portfolio
        lines.append(f"<b>Portföy</b> bu hafta {pct:+.2f}%")
        up = [m for m in movers if m[1] > 0][:3]
        down = [m for m in reversed(movers) if m[1] < 0][:3]
        if up:
            lines.append("📈 " + " · ".join(f"{esc(s)} {p:+.1f}%" for s, p in up))
        if down:
            lines.append("📉 " + " · ".join(f"{esc(s)} {p:+.1f}%" for s, p in down))
    if macro:
        lines += ["", "<b>🏛 Haftanın makro gündemi</b>"] + [_story(st) for st in macro]
    if agenda:
        lines += ["", "<b>🌐 Haftanın öne çıkanları</b>"] + [f"<i>{esc(st.label)}</i>: " + _story(st)[2:] for st in agenda]
    lines += ["", "<i>Kaynak: Tiingo haftalık kapanışlar (SPDR sektör ETF'leri); haberler Finnhub + Fed RSS, "
                  "sıralama kaç kaynakta çıktığına göre</i>"]
    return "\n".join(lines)
