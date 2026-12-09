"""Panel için portföy satırlarını hazırlar (DB'deki fiyatlar + canlı fiyat + private/portfolio.md)."""
from dataclasses import dataclass
from datetime import date, datetime, timezone

from app.alert_log import LoggedAlert, recent
from app.alerts import signals_for
from app.db import Earnings, Fundamental, SessionLocal
from app.earnings import CALENDAR_DAYS, HOUR_TEXT
from app.dma import distance_pct, sma
from app.jobs.update_prices import expected_last_session
from app.market import TR, is_regular_session, ny_now, tr_time
from app.portfolio import load_positions, load_watchlist
from app.series import load_all_series

SEVERITY = {"cross_up": 3, "cross_down": 3, "critical": 2, "approaching": 1}
STATUS_TEXT = {"cross_up": "Yukarı kesti", "cross_down": "Aşağı kesti", "critical": "Kritik", "approaching": "Yaklaşıyor"}
# Türkçe ek: SMA50 ("elli") / SMA200 ("iki yüz")
_GEN = {50: "'nin", 200: "'ün"}
_DAT = {50: "'ye", 200: "'e"}


def describe(g) -> str:
    """Rozet metni: 'SMA50'nin üstüne çıktı', 'SMA200'e %1.4 yakın (üstünde)'."""
    w = g.window
    if g.kind == "cross_up":
        return f"SMA{w}{_GEN.get(w, '')} üstüne çıktı"
    if g.kind == "cross_down":
        return f"SMA{w}{_GEN.get(w, '')} altına indi"
    side = "üstünde" if g.distance >= 0 else "altında"
    return f"SMA{w}{_DAT.get(w, '')} %{abs(g.distance):.1f} yakın ({side})"


@dataclass
class Row:
    symbol: str
    sub: str
    shares: float
    avg_cost: float
    price: float | None = None
    day_pct: float | None = None
    value: float | None = None
    pnl: float | None = None
    pnl_pct: float | None = None
    weight: float | None = None
    sma50: float | None = None
    d50: float | None = None
    sma200: float | None = None
    d200: float | None = None
    status: str = ""
    status_text: str = ""
    status_detail: str = ""
    nearest: float = 999.0
    live: bool = False
    earn_day: date | None = None
    earn_left: int | None = None
    earn_hour: str = ""
    watch: bool = False
    pe: float | None = None
    fpe: float | None = None
    peg: float | None = None
    rev_growth: float | None = None
    from_high: float | None = None   # 52 hafta zirvesinden uzaklık % (<= 0)
    mcap: float | None = None        # $ milyon
    ps: float | None = None
    eps_growth: float | None = None
    gross_margin: float | None = None
    net_margin: float | None = None
    debt_equity: float | None = None
    beta: float | None = None
    ytd_return: float | None = None


@dataclass
class View:
    rows: list[Row]
    total_value: float
    total_cost: float
    day_change: float
    last_close_day: date | None
    live_time: str | None     # en güncel canlı fiyatın TSİ saati
    live_count: int
    session_open: bool
    stale: bool
    calendar: list[Row]        # önümüzdeki CALENDAR_DAYS gündeki bilançolar, tarihe göre
    earnings_fetched: str | None  # bilanço verisinin çekildiği TSİ saat/tarih
    watch_rows: list[Row]
    fundamentals_fetched: str | None
    sent_alerts: list[LoggedAlert]  # son 7 günde Telegram'a gidenler, yeniden eskiye


def _fill(ser, r: Row, earnings: dict, funds: dict, today, close_days: list, live_times: list) -> None:
    f = funds.get(r.symbol)
    if f:
        r.pe, r.fpe, r.peg, r.rev_growth, r.mcap = f.pe, f.forward_pe, f.peg, f.rev_growth, f.market_cap
        for k in ("ps", "eps_growth", "gross_margin", "net_margin", "debt_equity", "beta", "ytd_return"):
            setattr(r, k, getattr(f, k))
    e = earnings.get(r.symbol)
    if e and e.day and e.day >= today:
        r.earn_day, r.earn_left, r.earn_hour = e.day, (e.day - today).days, HOUR_TEXT.get(e.hour, e.hour)
    if not ser.closes:
        return
    closes = ser.closes
    r.live, r.price = ser.live, ser.price
    close_days.append(ser.days[-2] if ser.live else ser.days[-1])
    if ser.live:
        live_times.append(ser.live_ts)
    if ser.prev_close_raw:
        r.day_pct = distance_pct(r.price, ser.prev_close_raw)
    if r.shares:
        r.value = r.price * r.shares
        r.pnl = r.value - r.avg_cost * r.shares
        r.pnl_pct = (r.price / r.avg_cost - 1) * 100 if r.avg_cost else None
    if f and f.high52:
        r.from_high = min(0.0, distance_pct(r.price, f.high52))
    r.sma50, r.sma200 = sma(closes, 50), sma(closes, 200)
    r.d50 = distance_pct(r.price, r.sma50) if r.sma50 else None
    r.d200 = distance_pct(r.price, r.sma200) if r.sma200 else None
    r.nearest = min((abs(d) for d in (r.d50, r.d200) if d is not None), default=999.0)
    sigs = sorted(signals_for(r.symbol, ser.days, closes), key=lambda g: -SEVERITY[g.kind])
    if sigs:
        r.status, r.status_text = sigs[0].kind, describe(sigs[0])
        r.status_detail = " · ".join(f"{STATUS_TEXT[g.kind]}: {describe(g)}" for g in sigs)


def build_view() -> View:
    close_days, live_times = [], []
    today = ny_now().date()
    with SessionLocal() as s:
        earnings = {e.symbol: e for e in s.query(Earnings)}
        funds = {f.symbol: f for f in s.query(Fundamental)}
        rows = [Row(p.symbol, p.sub_portfolio, p.shares, p.avg_cost) for p in load_positions()]
        watch_rows = [Row(sym, "", 0, 0, watch=True) for sym in load_watchlist()]
        all_series = load_all_series(s, [r.symbol for r in rows + watch_rows])
        for r in rows + watch_rows:
            _fill(all_series[r.symbol], r, earnings, funds, today, close_days, live_times)
        sent_alerts = recent(s)
    total_value = sum(r.value or 0 for r in rows)
    for r in rows:
        r.weight = (r.value / total_value * 100) if r.value and total_value else None
    day_change = sum((r.value or 0) - (r.value or 0) / (1 + r.day_pct / 100) for r in rows if r.day_pct is not None)
    now = datetime.now(timezone.utc)
    session_open = is_regular_session(now)
    latest_live = max(live_times) if live_times else None
    if session_open:  # seans açıkken canlı fiyat 5 dakikadan eskiyse veri bayat
        stale = latest_live is None or (now - latest_live).total_seconds() > 300
    else:
        last = max(close_days) if close_days else None
        stale = last is None or (not live_times and last < expected_last_session(now))
    order = lambda r: (-SEVERITY.get(r.status, 0), r.nearest)  # noqa: E731
    rows.sort(key=order)
    watch_rows.sort(key=order)
    calendar = sorted((r for r in rows + watch_rows if r.earn_left is not None and r.earn_left <= CALENDAR_DAYS),
                      key=lambda r: (r.earn_day, r.symbol))
    fetched = max((e.fetched_at for e in earnings.values()), default=None)
    earnings_fetched = (fetched.replace(tzinfo=timezone.utc).astimezone(TR).strftime('%d.%m %H:%M')
                        if fetched else None)
    ffetched = max((f.fetched_at for f in funds.values()), default=None)
    fundamentals_fetched = (ffetched.replace(tzinfo=timezone.utc).astimezone(TR).strftime('%d.%m %H:%M')
                            if ffetched else None)
    return View(rows, total_value, sum(r.avg_cost * r.shares for r in rows), day_change,
                max(close_days) if close_days else None, tr_time(latest_live) if latest_live else None,
                len(live_times), session_open, stale, calendar, earnings_fetched, watch_rows, fundamentals_fetched,
                sent_alerts)
