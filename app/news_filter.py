"""Haber filtresi: alakayı kontrol eder, tekrarları birleştirir, bariz gürültüyü eler.

İlkeler:
- Hiçbir haber silinmez; her habere durum + gerekçe yazılır:
  important | normal | unrelated | duplicate | noise
- Son FRESH_HOURS saatteki ALAKALI haber gürültü kuralıyla ASLA elenmez (yalnızca tekrarsa birleştirilir).
- 'unrelated': başlıkta/özette şirket adı veya sembolü geçmiyor (Finnhub hisseyi sadece "ilgili" listesine koymuş).
  Bu bir eleme değil, "bu şirketin haberi değil" etiketidir; panelde ayrıca görülebilir.
- 'important' yalnızca alakalı haberlere verilir.
"""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

FRESH_HOURS = 6
DUP_SIMILARITY = 0.6
DUP_WINDOW_HOURS = 48

IMPORTANT = re.compile(
    r"\b(earnings|guidance|outlook|forecast|raises|cuts|downgrad\w*|upgrad\w*|price target|acquir\w*|acquisition|merger|"
    r"buyout|offering|lawsuit|sues?|investigation|probe|sec|recall|fda|bankruptcy|ceo|cfo|resign\w*|layoffs?|buyback|"
    r"dividend|split|contract|partnership|beats?|misses|plunges?|surges?|soars?|tumbles?|deal|agrees? to|"
    r"bad news|good news)\b|\bbuy(s|ing)\b[^.]*\$\d", re.I)
# Sadece saf liste/tavsiye başlıkları. "Here's why" gibi kalıplar gerçek haberlerde de geçtiği için YOK.
NOISE = re.compile(
    r"(stocks? to buy|best stocks?|top \d+|should you buy|better buy|buy now\??|zacks rank|"
    r"is it too late|millionaire|forever stocks?|\d+ reasons|prediction:)", re.I)
STOP = {"the", "a", "an", "of", "to", "in", "on", "for", "and", "is", "are", "as", "at", "by", "with", "from", "its", "it"}
SUFFIXES = {"inc", "corp", "corporation", "co", "company", "holdings", "holding", "ltd", "plc", "group", "class",
            "usa", "technologies", "technology", "the", "nv", "sa", "ag", "lp", "llc"}
GENERIC = {"rocket", "first", "american", "general", "united", "energy", "global", "applied", "advanced",
           "international", "digital", "micro", "national", "solutions", "systems", "electric"}


@dataclass
class Item:
    key: str            # benzersiz kimlik (ör. ext_id)
    symbol: str
    headline: str
    related: str
    published_at: datetime
    summary: str = ""
    status: str = "normal"
    reason: str = ""


def name_aliases(company_name: str) -> set[str]:
    """'Rocket Lab USA, Inc.' -> {'rocket lab'}; 'NVIDIA Corp' -> {'nvidia'}."""
    words = [w for w in re.findall(r"[a-z0-9&]+", company_name.lower()) if w not in SUFFIXES]
    if not words:
        return set()
    aliases = {" ".join(words)}
    if len(words[0]) >= 4 and words[0] not in GENERIC:
        aliases.add(words[0])
    return aliases


def mentions(symbol: str, aliases: set[str], text: str) -> bool:
    low = text.lower()
    if any(re.search(rf"\b{re.escape(a)}\b", low) for a in aliases):
        return True
    if len(symbol) <= 2:  # BE, HL gibi kısa semboller sadece $BE / (BE) / : BE biçiminde sayılır
        return bool(re.search(rf"(\$|\(|:\s?){re.escape(symbol)}\b", text))
    return bool(re.search(rf"\b{re.escape(symbol)}\b", text))


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$%.]+", text.lower()) if w not in STOP and len(w) > 1}


def _similar(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def filter_items(items: list[Item], now: datetime, aliases: dict[str, set[str]] | None = None) -> list[Item]:
    """Haberleri eskiden yeniye işler, durum/gerekçe doldurur ve aynı liste nesnelerini döner."""
    aliases = aliases or {}
    kept: list[tuple[Item, set[str]]] = []
    for it in sorted(items, key=lambda i: i.published_at):
        toks = _tokens(it.headline)
        dup = next((k for k, kt in kept if k.symbol == it.symbol
                    and abs((it.published_at - k.published_at).total_seconds()) <= DUP_WINDOW_HOURS * 3600
                    and _similar(toks, kt) >= DUP_SIMILARITY), None)
        if dup:
            it.status, it.reason = "duplicate", f"tekrar: {dup.key}"
            continue
        kept.append((it, toks))
        if not mentions(it.symbol, aliases.get(it.symbol, set()), f"{it.headline}\n{it.summary}"):
            it.status, it.reason = "unrelated", "başlık/özette şirket adı veya sembolü yok"
            continue
        fresh = now - it.published_at <= timedelta(hours=FRESH_HOURS)
        in_headline = mentions(it.symbol, aliases.get(it.symbol, set()), it.headline)
        if in_headline and IMPORTANT.search(it.headline):
            it.status, it.reason = "important", "başlıkta şirket + önemli anahtar kelime"
        elif not fresh and NOISE.search(it.headline):
            it.status, it.reason = "noise", "liste/tavsiye tipi başlık"
        elif not fresh and len([r for r in it.related.split(",") if r]) > 4 and not in_headline:
            it.status, it.reason = "noise", "çok hisseli derleme, başlıkta hisse yok"
    return items
