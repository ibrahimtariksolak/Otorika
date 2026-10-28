"""
Ortak pytest fixture'ları.

Testler gerçek bir Postgres+pgvector veritabanına karşı çalışır (UUID,
JSONB ve Vector kolon tipleri SQLite'ta desteklenmediği için sahte/in-memory
bir DB kullanılamaz). Varsayılan olarak docker-compose'daki db servisinin
host'a açık portu (5433) ve ayrı bir "otorika_test" veritabanı kullanılır.

Çalıştırmadan önce (bir kere):
    docker compose up -d db
    docker compose exec db psql -U otorika -c "CREATE DATABASE otorika_test;"

Farklı bir bağlantı kullanmak için TEST_DATABASE_URL ortam değişkenini
ayarlayabilirsiniz.
"""
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://otorika:otorika@localhost:5433/otorika_test"
)

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://otorika:otorika@localhost:5433/otorika_test"
)

# app.* modülleri import edilmeden önce ortam değişkeni set edilmiş olmalı
# (Settings, .env + ortam değişkenlerinden bir kere okunup cache'lenir).
#
# ÖNEMLİ: `import app.models` üst seviyedeki `app` adını da bağlar (Python'da
# `import a.b` şeklindeki importlar `a` adını mevcut kapsama ekler). Bu yüzden
# bu satır `from app.main import app` satırından ÖNCE gelmeli -- aksi halde
# `app` adı FastAPI instance'ı yerine `app` paketinin kendisiyle ezilir ve
# `app.dependency_overrides` gibi FastAPI'ye özgü attribute'lar kaybolur.
from app.core.rate_limit import (  # noqa: E402
    login_rate_limiter,
    quick_diagnosis_global_limiter,
    quick_diagnosis_ip_limiter,
    register_rate_limiter,
)
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
import app.models  # noqa: E402,F401  (tüm modelleri Base.metadata'ya kaydeder)
from app.main import app  # noqa: E402


def _drop_everything(eng) -> None:
    """
    Test veritabanını VERİTABANINDA OLANA göre temizler, metadata'ya göre değil.

    Önceden `Base.metadata.drop_all` kullanılıyordu ve bu, bir model
    KALDIRILDIĞINDA test paketini tümüyle çalışmaz hâle getiriyordu:

        cannot drop table vehicles because other objects depend on it
        DETAIL: constraint listings_vehicle_id_fkey on table listings
                depends on table vehicles

    Sebep şu: `listings` modeli silindiği için metadata artık o tabloyu
    tanımıyor, dolayısıyla düşüremiyor -- ama tablo veritabanında hâlâ
    duruyor ve `vehicles`'a bir yabancı anahtarla bağlı olduğu için onun da
    düşürülmesini engelliyor. Sonuç: veritabanına dokunan HER test setup'ta
    hata veriyor. Değerleme modülü kaldırılınca (alembic 0009) tam olarak bu
    yaşandı; 151 test birden hata verdi.

    Yansıtma (reflect) bu bağı kalıcı olarak koparıyor: ne varsa o
    düşürülür, bağımlılık sırası SQLAlchemy tarafından çözülür. Test
    veritabanının zaten tek işi her oturumda sıfırdan kurulmak.
    """
    stale = MetaData()
    stale.reflect(bind=eng)
    stale.drop_all(bind=eng)


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(TEST_DATABASE_URL, future=True)
    with eng.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    _drop_everything(eng)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def db_session(engine) -> Session:
    """Her test kendi transaction'ında çalışır, test sonunda rollback edilir."""
    connection = engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(bind=connection, future=True)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(autouse=True)
def _reset_auth_rate_limiters():
    """
    Giriş/kayıt limitleri IP bazlıdır ve TestClient her istekte aynı IP'yi
    ("testclient") kullanır -- yani TÜM testler tek bir sayacı paylaşır.

    Sıfırlanmazsa üretim limitleri (kayıt: 5/saat) test paketinin
    beşinci kullanıcısında dolar ve alakasız testler 429 ile patlar.
    Sıfırlama testler arasında yapılır; limit davranışının kendisi
    test_auth.py içinde ayrıca test edilir.
    """
    limiters = (
        login_rate_limiter,
        register_rate_limiter,
        quick_diagnosis_ip_limiter,
        quick_diagnosis_global_limiter,
    )
    for limiter in limiters:
        limiter.reset()
    yield
    for limiter in limiters:
        limiter.reset()


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def register_and_login(client):
    """Yeni bir kullanıcı oluşturup Authorization header'ı hazır döner."""

    def _make(email: str | None = None, password: str = "sifre1234") -> dict:
        email = email or f"{uuid.uuid4().hex[:12]}@example.com"
        resp = client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": "Test Kullanıcı", "password": password},
        )
        assert resp.status_code == 201, resp.text

        resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert resp.status_code == 200, resp.text
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make
