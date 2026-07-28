"""
Veritabanı bağlantı havuzu ve FastAPI dependency injection için session üretici.
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    # Havuzdan alinan baglantiyi kullanmadan once canliligini test eder --
    # kopmus baglantilarin "server closed the connection unexpectedly"
    # hatasina donusmesini engeller.
    pool_pre_ping=True,
    # FastAPI'nin senkron route'lari bir threadpool'da calisir; varsayilan
    # 5+10 baglantilik havuz es zamanli istek sayisi artinca darbogaz olur.
    pool_size=10,
    max_overflow=20,
    # Bulut Postgres saglayicilari (ör. Railway) uzun sure bosta kalan
    # baglantilari sessizce dusurur; 30 dk sonra baglantiyi yenileyerek
    # bu durumdaki hatalari onler.
    pool_recycle=1800,
    future=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    """FastAPI route'larında `Depends(get_db)` ile kullanılır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
