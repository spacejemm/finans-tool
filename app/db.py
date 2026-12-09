import os
from datetime import date, datetime
from dotenv import load_dotenv
from sqlalchemy import Date, DateTime, Float, String, Text, UniqueConstraint, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

load_dotenv()


def normalize_url(url: str) -> str:
    """Neon'un verdiği postgres:// / postgresql:// adresini psycopg (v3) sürücüsüne yönlendirir."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


DATABASE_URL = normalize_url(os.environ.get("DATABASE_URL") or "sqlite:///./finans.db")
# pool_pre_ping: Neon boştayken bağlantıyı kapatır (scale to zero); kopmuş bağlantıyı sessizce yeniler
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


class Price(Base):
    __tablename__ = "prices"
    __table_args__ = (UniqueConstraint("symbol", "day"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(12), index=True)
    day: Mapped[date] = mapped_column(Date)
    close: Mapped[float] = mapped_column(Float)      # ham kapanış
    adj_close: Mapped[float] = mapped_column(Float)  # bölünme/temettü düzeltmeli (DMA bununla)


class News(Base):
    __tablename__ = "news"
    __table_args__ = (UniqueConstraint("symbol", "ext_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(12), index=True)
    ext_id: Mapped[str] = mapped_column(String(64))
    headline: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(80))
    url: Mapped[str] = mapped_column(Text)
    related: Mapped[str] = mapped_column(Text, default="")
    published_at: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(12), default="normal")  # important|normal|duplicate|noise
    reason: Mapped[str] = mapped_column(String(120), default="")


class Company(Base):
    __tablename__ = "companies"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), default="")


class Quote(Base):
    """Son canlı fiyat (Finnhub). ts: fiyatın borsadaki zamanı (UTC, tz'siz saklanır)."""
    __tablename__ = "quotes"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    price: Mapped[float] = mapped_column(Float)
    prev_close: Mapped[float | None] = mapped_column(Float, nullable=True)
    ts: Mapped[datetime] = mapped_column(DateTime)
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # bizim çektiğimiz an (UTC)


class AlertState(Base):
    """Hisse + ortalama başına uyarı durumu (tekrar engelleme)."""
    __tablename__ = "alert_state"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    window: Mapped[int] = mapped_column(primary_key=True)
    armed: Mapped[bool] = mapped_column(default=True)
    last_cross_day: Mapped[date | None] = mapped_column(Date, nullable=True)


class SentAlert(Base):
    """Telegram'a gönderilmiş uyarıların kaydı (panelde 'Son uyarılar'; public loglar maskeli olduğundan teşhis için)."""
    __tablename__ = "sent_alerts"
    id: Mapped[int] = mapped_column(primary_key=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, index=True)  # UTC
    source: Mapped[str] = mapped_column(String(12))   # dma | earnings | result
    symbol: Mapped[str] = mapped_column(String(12))
    text: Mapped[str] = mapped_column(String(200))


class Holding(Base):
    """Portföy pozisyonu (panelden düzenlenir). Maliyet için referans platform esas alınır."""
    __tablename__ = "holdings"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    shares: Mapped[float] = mapped_column(Float)
    avg_cost: Mapped[float] = mapped_column(Float)
    sub_portfolio: Mapped[str] = mapped_column(String(40), default="")


class WatchItem(Base):
    """Takip listesi (yatırım yapılmayan ama izlenen semboller)."""
    __tablename__ = "watchlist"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    added_at: Mapped[datetime] = mapped_column(DateTime)


class Fundamental(Base):
    """Temel metrikler (Finnhub /stock/metric, günde bir güncellenir). ETF'lerde çoğu boştur."""
    __tablename__ = "fundamentals"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    pe: Mapped[float | None] = mapped_column(Float, nullable=True)          # P/E (TTM)
    forward_pe: Mapped[float | None] = mapped_column(Float, nullable=True)
    peg: Mapped[float | None] = mapped_column(Float, nullable=True)         # PEG (TTM)
    rev_growth: Mapped[float | None] = mapped_column(Float, nullable=True)  # son çeyrek gelir büyümesi, yıllık %, YoY
    high52: Mapped[float | None] = mapped_column(Float, nullable=True)
    market_cap: Mapped[float | None] = mapped_column(Float, nullable=True)  # $ milyon
    ps: Mapped[float | None] = mapped_column(Float, nullable=True)          # Fiyat/Satış (TTM)
    eps_growth: Mapped[float | None] = mapped_column(Float, nullable=True)  # EPS büyümesi %, TTM YoY
    gross_margin: Mapped[float | None] = mapped_column(Float, nullable=True)  # brüt marj %, TTM
    net_margin: Mapped[float | None] = mapped_column(Float, nullable=True)    # net kâr marjı %, TTM
    debt_equity: Mapped[float | None] = mapped_column(Float, nullable=True)   # toplam borç / özsermaye (çeyrek)
    beta: Mapped[float | None] = mapped_column(Float, nullable=True)
    ytd_return: Mapped[float | None] = mapped_column(Float, nullable=True)    # yıl başından getiri %
    fetched_at: Mapped[datetime] = mapped_column(DateTime)  # UTC


class Earnings(Base):
    """Hisse başına sıradaki bilanço (Finnhub). day None: yaklaşan bilanço yok (ör. ETF)."""
    __tablename__ = "earnings"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    day: Mapped[date | None] = mapped_column(Date, nullable=True)
    hour: Mapped[str] = mapped_column(String(4), default="")
    quarter: Mapped[int | None] = mapped_column(nullable=True)
    year: Mapped[int | None] = mapped_column(nullable=True)
    eps_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    rev_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime)  # UTC


class EarningsAlert(Base):
    """Gönderilmiş bilanço uyarıları (tekrar engelleme). tier: kaç gün kala gönderildiği kademe."""
    __tablename__ = "earnings_alerts"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    tier: Mapped[int] = mapped_column(primary_key=True)


class EarningsResult(Base):
    """Açıklanmış bilanço sonucu ve gönderilen Telegram mesajı (rakamlar gelince aynı mesaj düzenlenir).
    detected_by: ilk sinyal (SEC | Finnhub | Yahoo); announced_at: SEC kabul zamanı ya da tespit anı (UTC)."""
    __tablename__ = "earnings_results"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    hour: Mapped[str] = mapped_column(String(4), default="")
    quarter: Mapped[int | None] = mapped_column(nullable=True)
    year: Mapped[int | None] = mapped_column(nullable=True)
    detected_by: Mapped[str] = mapped_column(String(12))
    announced_at: Mapped[datetime] = mapped_column(DateTime)
    url: Mapped[str] = mapped_column(Text, default="")
    eps_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    eps_act: Mapped[float | None] = mapped_column(Float, nullable=True)
    eps_source: Mapped[str] = mapped_column(String(12), default="")
    eps_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # gerçekleşen EPS'in geldiği an (UTC)
    rev_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    rev_act: Mapped[float | None] = mapped_column(Float, nullable=True)
    rev_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    message_id: Mapped[int | None] = mapped_column(nullable=True)


class Peer(Base):
    """Şirketin rakipleri (Finnhub /stock/peers, sadece ABD sembolleri, kendisi hariç). Ayda bir yenilenir."""
    __tablename__ = "peers"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    peers: Mapped[str] = mapped_column(Text, default="")  # virgülle ayrılmış
    fetched_at: Mapped[datetime] = mapped_column(DateTime)  # UTC


class Suggestion(Base):
    """Haftalık taramanın takip listesi önerisi; Telegram butonuyla eklenir ya da geçilir."""
    __tablename__ = "suggestions"
    __table_args__ = (UniqueConstraint("week", "symbol"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    week: Mapped[date] = mapped_column(Date)            # haftanın Pazartesi'si
    symbol: Mapped[str] = mapped_column(String(12))
    day: Mapped[date] = mapped_column(Date)             # bilanço günü
    hour: Mapped[str] = mapped_column(String(4), default="")
    related: Mapped[str] = mapped_column(Text, default="")  # bağlı olduğu bizim semboller, virgülle
    market_cap: Mapped[float | None] = mapped_column(Float, nullable=True)  # $ milyon (Finnhub)
    info: Mapped[str] = mapped_column(Text, default="")  # gönderildiği andaki şirket tanıtımı (boş: artık gösterilmiyor)
    status: Mapped[str] = mapped_column(String(8), default="pending")  # pending | added | skipped
    message_id: Mapped[int | None] = mapped_column(nullable=True)


class CompanyInfo(Base):
    """Öneri mesajlarındaki kısa şirket tanıtımı (Yahoo). shown: kaç mesajda gösterildi (en fazla 5 kez gösterilir)."""
    __tablename__ = "company_info"
    symbol: Mapped[str] = mapped_column(String(12), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    industry: Mapped[str] = mapped_column(String(120), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    shown: Mapped[int] = mapped_column(default=0)
    fetched_at: Mapped[datetime] = mapped_column(DateTime)  # UTC

class BotState(Base):
    """Bot için küçük anahtar-değer kayıtları (ör. Telegram getUpdates offset'i)."""
    __tablename__ = "bot_state"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")


def init_db() -> None:
    Base.metadata.create_all(engine)
    _add_missing_columns()


def _add_missing_columns() -> None:
    """create_all var olan tabloya sütun eklemez: modelde olup DB'de olmayan (nullable) sütunları ekler."""
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in have and col.nullable:
                    conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {col.name} '
                                      f'{col.type.compile(engine.dialect)}'))
