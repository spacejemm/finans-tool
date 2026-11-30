from fastapi.testclient import TestClient
import pytest

from app import auth
from app.db import Holding, SessionLocal, WatchItem, init_db
from app.web import app

PW = "dogru-sifre-123"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("PANEL_PASSWORD_HASH", auth.hash_password(PW))
    auth._fails.clear()
    init_db()
    with SessionLocal() as s:
        s.query(Holding).delete()
        s.query(WatchItem).delete()
        s.add(Holding(symbol="RKLB", shares=10, avg_cost=50.0, sub_portfolio="P1"))
        s.commit()
    with TestClient(app) as c:  # 'with' -> lifespan çalışır
        yield c


def login(c):
    assert c.post("/login", data={"password": PW}, follow_redirects=False).status_code == 303


def test_hash_roundtrip():
    h = auth.hash_password(PW)
    assert auth.verify_password(PW, h)
    assert not auth.verify_password("yanlis", h)


def test_login_flow(client):
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    assert client.post("/login", data={"password": "yanlis"}).status_code == 401
    login(client)
    page = client.get("/")
    assert page.status_code == 200 and "RKLB" in page.text and "Takip listesi" in page.text


def test_rate_limit(client):
    for _ in range(5):
        client.post("/login", data={"password": "yanlis"})
    assert client.post("/login", data={"password": PW}).status_code == 429


def test_manage_requires_login(client):
    assert client.get("/manage", follow_redirects=False).headers["location"] == "/login"
    r = client.post("/manage/watch", data={"symbols": "AAPL"}, follow_redirects=False)
    assert r.headers["location"] == "/login"
    with SessionLocal() as s:
        assert s.get(WatchItem, "AAPL") is None


def test_manage_flow(client):
    login(client)
    # takip listesine toplu ekleme: geçersiz ve portföydekiler ayıklanır
    page = client.post("/manage/watch", data={"symbols": "aapl, brk-b RKLB <x>"}).text
    assert "Eklendi: AAPL, BRK.B" in page and "zaten var/portföyde: RKLB" in page and "geçersiz" in page
    # portföye ekleme (virgüllü ondalık) takip listesinden çıkarır
    page = client.post("/manage/holding", data={"symbol": "AAPL", "shares": "2,5", "avg_cost": "$190,10", "sub": "P1"}).text
    assert "AAPL portföye eklendi" in page
    with SessionLocal() as s:
        assert s.get(Holding, "AAPL").shares == 2.5 and s.get(Holding, "AAPL").avg_cost == 190.10
        assert s.get(WatchItem, "AAPL") is None
    # hatalı değer
    assert "pozitif" in client.post("/manage/holding", data={"symbol": "AAPL", "shares": "-1", "avg_cost": "1"}).text
    assert "pozitif" in client.post("/manage/holding", data={"symbol": "AAPL", "shares": "nan", "avg_cost": "1"}).text
    # silme
    client.post("/manage/holding/AAPL/delete")
    client.post("/manage/watch/BRK.B/delete")
    with SessionLocal() as s:
        assert s.get(Holding, "AAPL") is None and s.get(WatchItem, "BRK.B") is None
    assert "RKLB" in client.get("/").text
