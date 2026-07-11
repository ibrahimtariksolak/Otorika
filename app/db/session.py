"""
Veritabanı bağlantı havuzu ve FastAPI dependency injection için session üretici.
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    """FastAPI route'larında `Depends(get_db)` ile kullanılır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
