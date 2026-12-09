"""Bilanço günü sonuç takibi: açıklanınca Telegram'a hemen mesaj, rakamlar gelince aynı mesajı günceller.

Tetik (hangisi önce): SEC EDGAR 8-K Item 2.02 (dakikada bir) ya da Finnhub/Yahoo'da gerçekleşen EPS'in görünmesi.
Rakamlar: EPS Finnhub ya da Yahoo (hangisi önce), gelir Finnhub. Her rakamın geldiği an kaydedilir (gecikme ölçümü).

Kullanım:
  python -m app.jobs.watch_results                       (Actions: saate göre bmo/amc penceresini izler)
  python -m app.jobs.watch_results --mode amc --date 2026-12-01 --symbols MRVL --once --dry-run
      (geçmiş bir günü tek tur dener; mesaj gönderilmez, DB'ye yazılmaz)
"""
import argparse
import time
from datetime import date, datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from app.db import Earnings, EarningsResult, SessionLocal, init_db
from app.jobs import body, err, sym as _sym
from app.market import NY, ny_now
from app.portfolio import load_watchlist
from app.providers import finnhub, sec, yahoo
from app.results import TAIL, covers, format_result, mode_for, window
from app.alert_log import log_sent
from app.telegram import edit_message, send_message

POLL = 60           # SEC yoklama aralığı (sn)
NUMBERS_EVERY = 2   # Finnhub/Yahoo her kaç turda bir (Finnhub ~60 çağrı/dk)
EARLY = timedelta(minutes=60)  # pencereye bundan uzaksa çık (diğer zamanlanmış tetik devralır)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def naive(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc).replace(tzinfo=None)


class Watcher:
    def __init__(self, day: date, mode: str, symbols: list[str] | None, dry_run: bool):
        self.day, self.mode, self.dry_run = day, mode, dry_run
        self.watch = frozenset(load_watchlist())
        with SessionLocal() as s:
            q = select(Earnings).where(Earnings.day == day)
            self.cands = {e.symbol: e for e in s.scalars(q) if covers(e.hour, mode)}
            if symbols:  # elle deneme: takvimde olmasa da verilen semboller
                self.cands = {sym: self.cands.get(sym) or Earnings(symbol=sym, day=day, hour=mode) for sym in symbols}
            self.results = {r.symbol: r for r in s.scalars(select(EarningsResult).where(EarningsResult.day == day))}
        self.ciks: dict[str, int] = {}
        self.sec = sec.client()
        self.fh = httpx.Client(timeout=20)
        self.since = datetime.combine(day, datetime.min.time(), NY).astimezone(timezone.utc)

    # --- kaynaklar ---------------------------------------------------------------------------
    def numbers(self, sym: str) -> dict:
        """{eps_est, eps_act, eps_source, rev_est, rev_act, quarter, year}; çekilemeyen alanlar None."""
        out = {"eps_source": ""}
        try:
            f = finnhub.earnings_actual(self.fh, sym, self.day) or {}
            out.update(f)
            if f.get("eps_act") is not None:
                out["eps_source"] = "Finnhub"
        except httpx.HTTPError as e:
            print(f"HATA Finnhub {_sym(sym)}: {err(e)}")
        if out.get("eps_act") is None:
            y = yahoo.reported_eps(sym, self.day)
            if y and y[1] is not None:
                out["eps_act"], out["eps_source"] = y[1], "Yahoo"
                if out.get("eps_est") is None:
                    out["eps_est"] = y[0]
        return out

    def filing(self, sym: str) -> sec.Filing | None:
        if not self.ciks:
            self.ciks = sec.cik_map(self.sec)
        cik = self.ciks.get(sym)
        if cik is None:
            return None
        try:
            return sec.earnings_filing(self.sec, cik, self.since)
        except httpx.HTTPError as e:
            print(f"HATA SEC {_sym(sym)}: {err(e)}")
            return None

    # --- durum -------------------------------------------------------------------------------
    def save_and_notify(self, r: EarningsResult, new: bool) -> None:
        msg = format_result(r, self.watch)
        print(body(msg))
        if self.dry_run:
            return
        if new:
            r.message_id = send_message(msg, loud=r.symbol not in self.watch)
        elif r.message_id:
            edit_message(r.message_id, msg)
        with SessionLocal() as s:
            s.merge(r)
            if new:
                log_sent(s, "result", [(r.symbol, f"Bilanço açıklandı ({r.day:%d.%m})")])
            s.commit()

    def apply_numbers(self, r: EarningsResult, n: dict, now: datetime) -> bool:
        """Yeni gelen rakamları işler; değişiklik olduysa True."""
        changed = False
        for k in ("eps_est", "rev_est", "quarter", "year"):
            if getattr(r, k) is None and n.get(k) is not None:
                setattr(r, k, n[k])
        if r.eps_act is None and n.get("eps_act") is not None:
            r.eps_act, r.eps_source, r.eps_at, changed = n["eps_act"], n["eps_source"], naive(now), True
        if r.rev_act is None and n.get("rev_act") is not None:
            r.rev_act, r.rev_at, changed = n["rev_act"], naive(now), True
        return changed

    def tick(self, check_numbers: bool) -> None:
        now = utcnow()
        for sym, e in self.cands.items():
            r = self.results.get(sym)
            if r is None:
                f = self.filing(sym)
                n = self.numbers(sym) if (f or check_numbers) else {}
                if not f and n.get("eps_act") is None:
                    continue
                r = EarningsResult(symbol=sym, day=self.day, hour=e.hour or "", quarter=e.quarter, year=e.year,
                                   detected_by="SEC" if f else n["eps_source"],
                                   announced_at=naive(f.accepted_at if f else now), url=f.url if f else "",
                                   eps_est=e.eps_est, rev_est=e.rev_est)
                self.apply_numbers(r, n, now)
                self.results[sym] = r
                print(f"Açıklandı: {_sym(sym)} ({r.detected_by})")
                self.save_and_notify(r, new=True)
            elif check_numbers and (r.eps_act is None or r.rev_act is None):
                if self.apply_numbers(r, self.numbers(sym), now):
                    print(f"Rakam geldi: {_sym(sym)}")
                    self.save_and_notify(r, new=False)

    def pending(self) -> bool:
        """Henüz açıklanmamış ya da rakamı eksik olan var mı."""
        return any(sym not in self.results or self.results[sym].eps_act is None or self.results[sym].rev_act is None
                   for sym in self.cands)

    def run(self, once: bool) -> None:
        print(f"{self.day} {self.mode}: {len(self.cands)} şirket izlenecek")
        if not self.cands:
            return
        if once:
            self.tick(check_numbers=True)
            return
        start, end = window(self.day, self.mode)
        if utcnow() < start - EARLY:
            print("Pencereye çok erken; sonraki zamanlanmış tetik devralacak.")
            return
        while utcnow() < start:
            time.sleep(30)
        i = 0
        while self.pending():
            if utcnow() > end + TAIL:
                break
            self.tick(check_numbers=i % NUMBERS_EVERY == 0)
            i += 1
            time.sleep(POLL)
        missing = [s for s in self.cands if s not in self.results]
        print(f"Bitti. Açıklanan: {len(self.results)}, tespit edilemeyen: {len(missing)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["bmo", "amc"])
    ap.add_argument("--date", type=date.fromisoformat)
    ap.add_argument("--symbols", type=lambda s: [x.strip().upper() for x in s.split(",") if x.strip()])
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    init_db()
    now_ny = ny_now()
    if now_ny.weekday() >= 5 and not a.date:
        print("Hafta sonu.")
        return
    Watcher(a.date or now_ny.date(), a.mode or mode_for(now_ny), a.symbols, a.dry_run).run(a.once)


if __name__ == "__main__":
    main()
