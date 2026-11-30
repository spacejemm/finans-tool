"""Portföy ve takip listesi. Kaynak: veritabanı (panelden düzenlenir).
private/portfolio.md yalnızca ilk yükleme için okunur (scripts/import_portfolio.py)."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re

from sqlalchemy import select

from app.db import Holding, SessionLocal, WatchItem

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "private" / "portfolio.md"
SYMBOL_RE = re.compile(r"[A-Z][A-Z0-9]{0,6}(\.[A-Z])?")


@dataclass(frozen=True)
class Position:
    symbol: str
    shares: float
    avg_cost: float
    sub_portfolio: str


def normalize_symbol(text: str) -> str | None:
    """'brk-b' -> 'BRK.B'; geçersizse None."""
    sym = text.strip().upper().replace("-", ".")
    return sym if SYMBOL_RE.fullmatch(sym) else None


def _money(text: str) -> float:
    return float(re.sub(r"[^\d.]", "", text))


def parse_portfolio_md(path: Path = DEFAULT_PATH) -> list[Position]:
    positions = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or not re.fullmatch(r"[A-Z.]{1,6}", cells[0]):
            continue
        positions.append(Position(cells[0], float(cells[1]), _money(cells[2]), cells[3]))
    return positions


def load_positions() -> list[Position]:
    with SessionLocal() as s:
        return [Position(h.symbol, h.shares, h.avg_cost, h.sub_portfolio)
                for h in s.scalars(select(Holding).order_by(Holding.symbol))]


def load_watchlist() -> list[str]:
    with SessionLocal() as s:
        return list(s.scalars(select(WatchItem.symbol).order_by(WatchItem.symbol)))


def tracked_symbols() -> list[str]:
    """Önce portföy, sonra takip listesi (limitli API'lerde portföy öncelikli çekilsin)."""
    held = [p.symbol for p in load_positions()]
    return held + [w for w in load_watchlist() if w not in set(held)]


def upsert_holding(s, symbol: str, shares: float, avg_cost: float, sub: str) -> None:
    s.merge(Holding(symbol=symbol, shares=shares, avg_cost=avg_cost, sub_portfolio=sub))
    w = s.get(WatchItem, symbol)  # portföye giren sembol takip listesinden çıkar
    if w:
        s.delete(w)


def add_watch(s, symbol: str, note: str = "") -> bool:
    """Eklendiyse True; zaten portföyde/listede ise False."""
    if s.get(Holding, symbol) or s.get(WatchItem, symbol):
        return False
    s.add(WatchItem(symbol=symbol, note=note, added_at=datetime.now(timezone.utc).replace(tzinfo=None)))
    return True
