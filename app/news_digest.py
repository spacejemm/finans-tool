"""Sabah haber özeti için seçim: portföy/takip listesi haberleri, gündem (kişiler/konular) ve makro.
LLM yok: anahtar kelime eşleştirme + tekrar birleştirme + kişi/hisse başına sınır. Liste const.md'deki karardan."""
import re
from dataclasses import dataclass
from datetime import datetime

from app.news_filter import NOISE, _similar, _tokens

ECON = (r"tariff|trade|tax|\bfed\b|federal reserve|rates?\b|inflation|economy|economic|sanction|export|import|"
        r"chip|semiconductor|\bai\b|artificial intelligence|dollar|treasur|debt|deficit|budget|regulat|antitrust|"
        r"energy|\boil\b|tesla|spacex|\bipo\b")
# (etiket, başlıkta aranacak desen, ekonomik kelime şartı)
PEOPLE = [
    ("Trump", r"\btrump\b", True),
    ("Kevin Warsh", r"\bwarsh\b", False),
    ("Jerome Powell", r"\bpowell\b", False),
    ("Dario Amodei", r"\bamodei\b", False),
    ("Anthropic", r"\banthropic\b", False),
    ("Jensen Huang", r"\bjensen\b|\bhuang\b", False),
    ("Elon Musk", r"\bmusk\b", True),
    ("Sam Altman", r"\baltman\b", False),
    ("OpenAI", r"\bopenai\b", False),
    ("Lisa Su", r"\blisa su\b", False),
    ("Mark Zuckerberg", r"\bzuckerberg\b", False),
    ("Satya Nadella", r"\bnadella\b", False),
    ("Sundar Pichai", r"\bpichai\b", False),
]
TOPICS = [
    ("Çip ihracat kısıtları", r"export (control|curb|ban|restriction)s?|chip (ban|curb)s?"),
    ("Yapay zekâ düzenlemesi", r"\bai\b.*\b(regulat\w*|law|bill|executive order|ban)\b|\b(regulat\w*|law|bill)\b.*\bai\b"),
    ("Veri merkezi", r"data cent(er|re)s?"),
]
MACRO = re.compile(
    r"\bfed\b|federal reserve|fomc|rate (cut|hike|decision)s?|interest rates?|inflation|\bcpi\b|\bpce\b|"
    r"payrolls?|jobs report|unemployment|jobless|\bgdp\b|recession|treasury yields?|bond yields?|\byields?\b|"
    r"tariffs?|trade (war|deal|talks)|central bank|\becb\b|bank of japan|\bboj\b|consumer (sentiment|spending)|"
    r"retail sales|housing starts|\bism\b|\bpmi\b|debt ceiling|government shutdown|deficit", re.I)
CLICKBAIT = re.compile(NOISE.pattern + r"|\bthe stock is (down|up)\b|here's (what|why|my|how)\b|how to play|"
                       r"(could|will) (this|these) stocks?|\bpodcast\b|is (it|\w+) (still )?(a buy|too (low|high|late))|"
                       r"stock market today|market (forecast|size|report)|profiling|honest take|\?\s*$", re.I)
# Makroda ABD'yi ilgilendirenler öne
US = re.compile(r"\bfed\b|federal reserve|fomc|powell|warsh|trump|\bu\.?s\.?\b|treasur|wall street|white house|"
                r"congress|senate|payrolls|\bcpi\b|\bpce\b|nasdaq|s&p|\bdow\b", re.I)
DUP = 0.5


@dataclass
class NewsRow:
    symbol: str
    headline: str
    url: str
    source: str
    published_at: datetime
    status: str


def _econ(text: str) -> bool:
    return bool(re.search(ECON, text, re.I))


class Deduper:
    """Aynı haberi (farklı hisselerin akışında ya da farklı ajanslarda) bir kez göstermek için."""
    def __init__(self):
        self.seen: list[set[str]] = []

    def new(self, headline: str) -> bool:
        t = _tokens(headline)
        if any(_similar(t, s) >= DUP for s in self.seen):
            return False
        self.seen.append(t)
        return True


def pick_company(rows: list[NewsRow], symbols: set[str], per_symbol: int, total: int, dd: Deduper) -> list[NewsRow]:
    out, count = [], {}
    for r in sorted(rows, key=lambda r: r.published_at, reverse=True):
        if r.symbol not in symbols or r.status != "important" or CLICKBAIT.search(r.headline):
            continue
        if count.get(r.symbol, 0) >= per_symbol or not dd.new(r.headline):
            continue
        count[r.symbol] = count.get(r.symbol, 0) + 1
        out.append(r)
        if len(out) >= total:
            break
    return out


def pick_agenda(rows: list[NewsRow], per_label: int, total: int, dd: Deduper) -> list[tuple[str, NewsRow]]:
    """Kişi/konu başlıkta geçen haberler (filtrenin 'ilgisiz' dedikleri dahil: onlar tam da bu haberler)."""
    out, count = [], {}
    rules = [(l, re.compile(p, re.I), e) for l, p, e in PEOPLE] + [(l, re.compile(p, re.I), False) for l, p in TOPICS]
    for r in sorted(rows, key=lambda r: r.published_at, reverse=True):
        if CLICKBAIT.search(r.headline):
            continue
        label = next((l for l, rx, need_econ in rules
                      if rx.search(r.headline) and (not need_econ or _econ(r.headline))), None)
        if not label or count.get(label, 0) >= per_label or not dd.new(r.headline):
            continue
        count[label] = count.get(label, 0) + 1
        out.append((label, r))
        if len(out) >= total:
            break
    return out


def pick_macro(rows: list[NewsRow], total: int, dd: Deduper) -> list[NewsRow]:
    """Fed'in kendi duyuru/konuşmaları her zaman; genel akıştan makro kelimesi geçenler."""
    out = []
    # önce Fed'in kendisi, sonra ABD ile ilgili olanlar, sonra diğerleri; her grupta yeniden eskiye
    for r in sorted(rows, key=lambda r: (r.symbol != "@FED", not US.search(r.headline), -r.published_at.timestamp())):
        if r.symbol != "@FED" and (not MACRO.search(r.headline) or CLICKBAIT.search(r.headline)):
            continue
        if not dd.new(r.headline):
            continue
        out.append(r)
        if len(out) >= total:
            break
    return out
