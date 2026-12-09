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
    ("Jensen Huang", r"\bjensen\b|nvidia ceo|(?<!alice )\bhuang\b.*\bnvidia\b|\bnvidia\b.*(?<!alice )\bhuang\b", False),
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
                       r"stock market today|market (forecast|size|report)|profiling|honest take|\?\s*$|"
                       r"\band more\b|stocks that|week in review|quick spark|\(\w{3} \d+\s*-\s*\w{3} \d+\)", re.I)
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


_RULES = [(l, re.compile(p, re.I), e) for l, p, e in PEOPLE] + [(l, re.compile(p, re.I), False) for l, p in TOPICS]


def agenda_label(headline: str) -> str | None:
    """Başlıkta geçen kişi/konu etiketi (Trump/Musk için ekonomik kelime şartıyla); tıklama tuzağıysa None."""
    if CLICKBAIT.search(headline):
        return None
    return next((l for l, rx, need_econ in _RULES if rx.search(headline) and (not need_econ or _econ(headline))), None)


# Fed duyurularından sadece para politikası (banka başvuru onayları, yaptırım kararları vb. değil)
FED_POLICY = re.compile(r"fomc|monetary policy|federal funds|policy (statement|rate)|minutes|beige book|discount rate|"
                        r"economic projections|interest rate|balance sheet|chair", re.I)


def is_macro(r: NewsRow) -> bool:
    if r.symbol == "@FED":
        return r.source != "Fed duyuru" or bool(FED_POLICY.search(r.headline))
    return r.symbol == "@MACRO" and bool(MACRO.search(r.headline)) and not CLICKBAIT.search(r.headline)


@dataclass
class Story:
    """Aynı haberin kümesi: kaç farklı kaynak/hisse akışında çıktığı 'ne kadar konuşuldu' ölçüsü."""
    label: str
    rows: list[NewsRow]

    @property
    def sources(self) -> int:
        """Kaç farklı yayın kuruluşu (aynı yazının farklı hisse akışlarında görünmesi sayılmaz)."""
        return len({r.source for r in self.rows})

    @property
    def score(self) -> tuple[int, int]:
        return self.sources, len({r.symbol for r in self.rows})

    @property
    def lead(self) -> NewsRow:
        """Gösterilecek başlık: varsa Fed/Reuters/CNBC, yoksa en erken çıkan."""
        rank = {"Fed duyuru": 0, "Fed konuşma": 0, "Reuters": 1, "CNBC": 2}
        return min(self.rows, key=lambda r: (rank.get(r.source, 9), r.published_at))


def top_stories(rows: list[NewsRow], label_of, total: int, per_label: int) -> list[Story]:
    """Haberleri benzerliğe göre kümeler, en çok konuşulanları döner (etiket başına sınırla)."""
    clusters: list[tuple[set[str], Story]] = []
    for r in sorted(rows, key=lambda r: r.published_at):
        label = label_of(r)
        if not label:
            continue
        toks = _tokens(r.headline)
        hit = next((st for t, st in clusters if _similar(toks, t) >= DUP), None)
        if hit:
            hit.rows.append(r)
        else:
            clusters.append((toks, Story(label, [r])))
    out, count = [], {}
    def key(st: Story):
        s, n = st.score
        return -s, not US.search(st.lead.headline), -n, -st.lead.published_at.timestamp()
    for st in sorted((st for _, st in clusters), key=key):
        if count.get(st.label, 0) >= per_label:
            continue
        count[st.label] = count.get(st.label, 0) + 1
        out.append(st)
        if len(out) >= total:
            break
    return out


def pick_agenda(rows: list[NewsRow], per_label: int, total: int, dd: Deduper) -> list[tuple[str, NewsRow]]:
    """Kişi/konu başlıkta geçen haberler (filtrenin 'ilgisiz' dedikleri dahil: onlar tam da bu haberler)."""
    out, count = [], {}
    for r in sorted(rows, key=lambda r: r.published_at, reverse=True):
        label = agenda_label(r.headline)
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
        if not is_macro(r):
            continue
        if not dd.new(r.headline):
            continue
        out.append(r)
        if len(out) >= total:
            break
    return out
