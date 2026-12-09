"""Web paneli. Çalıştırma: uvicorn app.web:app --reload"""
import asyncio
import math
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from starlette.middleware.sessions import SessionMiddleware

from app.auth import record_failure, too_many_attempts, verify_password
from app.alerts import LIVE_CROSS_MIN_PCT, REARM_PCT
from app.db import Holding, SessionLocal, WatchItem, init_db
from app.dma import Thresholds
from app.jobs.update_quotes import refresh
from app.market import is_regular_session
from app.portfolio import add_watch, normalize_symbol, tracked_symbols, upsert_holding
from app.portfolio_view import build_view

load_dotenv()


async def _quote_loop():
    """Panel açıkken: başlangıçta bir kez, seans açıkken her 60 sn canlı fiyatları yeniler."""
    first = True
    while True:
        if first or is_regular_session():
            symbols = tracked_symbols()  # panelden yapılan değişiklikler her turda yansısın
            try:
                await asyncio.to_thread(refresh, symbols)
            except Exception as e:  # noqa: BLE001  döngü düşmesin
                print(f"Canlı fiyat yenileme hatası: {e}")
            first = False
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(_app):
    init_db()
    task = None if os.environ.get("DISABLE_BACKGROUND") == "1" else asyncio.create_task(_quote_loop())
    yield
    if task:
        task.cancel()


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=os.environ["SESSION_SECRET"], same_site="lax",
                   https_only=os.environ.get("PRODUCTION") == "1", max_age=7 * 24 * 3600)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def money(v, digits=2):
    return "—" if v is None else f"${v:,.{digits}f}"


def pct(v, sign=True):
    return "—" if v is None else (f"{v:+.1f}%" if sign else f"{v:.1f}%")


def num(v, digits=1):
    return "—" if v is None else f"{v:,.{digits}f}"


def mcap(v):  # $ milyon
    if v is None:
        return "—"
    return f"${v / 1e6:,.2f}T" if v >= 1e6 else (f"${v / 1e3:,.1f}B" if v >= 1e3 else f"${v:,.0f}M")


templates.env.filters.update(money=money, pct=pct, num=num, mcap=mcap)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})


@app.post("/login", response_class=HTMLResponse)
def login(request: Request, password: str = Form(...)):
    client = request.client.host if request.client else "?"
    if too_many_attempts(client):
        return templates.TemplateResponse(request, "login.html", {"error": "Çok fazla deneme. 15 dakika sonra tekrar dene."}, status_code=429)
    stored = os.environ.get("PANEL_PASSWORD_HASH", "")
    if stored and verify_password(password, stored):
        request.session["auth"] = True
        return RedirectResponse("/", status_code=303)
    record_failure(client)
    msg = "Şifre ayarlanmamış (scripts/set_password.py)." if not stored else "Şifre yanlış."
    return templates.TemplateResponse(request, "login.html", {"error": msg}, status_code=401)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    if not request.session.get("auth"):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "dashboard.html",
                                      {"v": build_view(), "th": Thresholds(), "rearm": REARM_PCT,
                                       "live_cross": LIVE_CROSS_MIN_PCT})


# --- Portföy / takip listesi düzenleme ---

def _authed(request: Request) -> bool:
    return bool(request.session.get("auth"))


def _back(request: Request, kind: str, text: str) -> RedirectResponse:
    request.session["flash"] = {"kind": kind, "text": text}
    return RedirectResponse("/manage", status_code=303)


def _number(text: str) -> float | None:
    try:
        v = float(text.strip().replace("$", "").replace(" ", "").replace(",", "."))
    except ValueError:
        return None
    return v if math.isfinite(v) else None


@app.get("/manage", response_class=HTMLResponse)
def manage(request: Request):
    if not _authed(request):
        return RedirectResponse("/login", status_code=303)
    with SessionLocal() as s:
        holdings = list(s.scalars(select(Holding).order_by(Holding.symbol)))
        watch = list(s.scalars(select(WatchItem.symbol).order_by(WatchItem.symbol)))
    return templates.TemplateResponse(request, "manage.html", {
        "holdings": holdings, "watch": watch, "flash": request.session.pop("flash", None)})


@app.post("/manage/holding")
def save_holding(request: Request, symbol: str = Form(...), shares: str = Form(...),
                 avg_cost: str = Form(...), sub: str = Form("")):
    if not _authed(request):
        return RedirectResponse("/login", status_code=303)
    sym = normalize_symbol(symbol)
    n, c = _number(shares), _number(avg_cost)
    if not sym:
        return _back(request, "err", f"Geçersiz sembol: {symbol[:20]}")
    if n is None or n <= 0 or c is None or c < 0:
        return _back(request, "err", f"{sym}: adet pozitif, maliyet sıfır veya pozitif bir sayı olmalı.")
    with SessionLocal() as s:
        existed = s.get(Holding, sym) is not None
        upsert_holding(s, sym, n, c, sub.strip()[:40])
        s.commit()
    return _back(request, "ok", f"{sym} {'güncellendi' if existed else 'portföye eklendi'}.")


@app.post("/manage/holding/{symbol}/delete")
def delete_holding(request: Request, symbol: str):
    if not _authed(request):
        return RedirectResponse("/login", status_code=303)
    with SessionLocal() as s:
        h = s.get(Holding, symbol)
        if h:
            s.delete(h)
            s.commit()
    return _back(request, "ok", f"{symbol} portföyden silindi.")


@app.post("/manage/watch")
def add_watch_symbols(request: Request, symbols: str = Form("")):
    if not _authed(request):
        return RedirectResponse("/login", status_code=303)
    added, skipped, bad = [], [], []
    with SessionLocal() as s:
        for raw in symbols.replace(",", " ").split()[:200]:
            sym = normalize_symbol(raw)
            if not sym:
                bad.append(raw[:12])
            elif add_watch(s, sym):
                added.append(sym)
                s.flush()
            else:
                skipped.append(sym)
        s.commit()
    parts = []
    if added:
        parts.append(f"Eklendi: {', '.join(added)}")
    if skipped:
        parts.append(f"zaten var/portföyde: {', '.join(skipped)}")
    if bad:
        parts.append(f"geçersiz: {', '.join(bad)}")
    return _back(request, "err" if bad and not added else "ok", " · ".join(parts) or "Sembol girilmedi.")


@app.post("/manage/watch/{symbol}/delete")
def delete_watch(request: Request, symbol: str):
    if not _authed(request):
        return RedirectResponse("/login", status_code=303)
    with SessionLocal() as s:
        w = s.get(WatchItem, symbol)
        if w:
            s.delete(w)
            s.commit()
    return _back(request, "ok", f"{symbol} takip listesinden çıkarıldı.")
