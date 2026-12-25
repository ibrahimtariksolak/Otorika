"""
Üretimde JWT_SECRET/CORS_ORIGINS varsayılan (güvensiz) değerle açılma
koruması -- veritabanı gerektirmez.

NEDEN BU DOSYA VAR

`test_llm_provider_guard.py`'daki LLM ucu koruması gibi: geliştirmedeki
zararsız bir varsayılan (`JWT_SECRET=CHANGE_ME_IN_PRODUCTION`,
`CORS_ORIGINS=*`), aynı `.env` üretime kopyalanırsa hiçbir hata vermeden
canlıya çıkar. JWT_SECRET herkesçe bilinen bir değerle imzalanan token
sahtelenebilir demektir; CORS_ORIGINS=* + allow_credentials=True herhangi
bir origin'in kimlik doğrulanmış istek atmasına izin verir.
"""
import pytest
from pydantic import ValidationError

from app.core.config import Settings

_SAFE = {"jwt_secret": "gercek-bir-sir", "cors_origins": "https://example.com"}


@pytest.fixture(autouse=True)
def _isolate_from_os_env(monkeypatch):
    """
    `_env_file=None` yalnizca .env dosyasini devre disi birakir; ISLETIM
    SISTEMI ortam degiskenleri yine okunur. CI `JWT_SECRET=ci-test-secret`
    tanimliyor -- bu yuzden "varsayilan deger" senaryosu CI'da hic
    kurulamiyor ve uc test yalnizca orada kirmiziya donuyordu (yerelde bu
    degisken yok). Korumanin sinadigi degiskenler testten once silinir.
    """
    for name in ("JWT_SECRET", "CORS_ORIGINS", "ENVIRONMENT"):
        monkeypatch.delenv(name, raising=False)


def _settings(**overrides) -> Settings:
    """Ayarları .env'den BAĞIMSIZ kurar -- bkz. test_llm_provider_guard.py."""
    return Settings(_env_file=None, **overrides)


def test_production_refuses_default_jwt_secret():
    with pytest.raises(ValidationError) as exc:
        _settings(environment="production", cors_origins="https://example.com")

    message = str(exc.value)
    assert "JWT_SECRET" in message


def test_production_refuses_wildcard_cors():
    with pytest.raises(ValidationError) as exc:
        _settings(environment="production", jwt_secret="gercek-bir-sir")

    message = str(exc.value)
    assert "CORS_ORIGINS" in message


def test_production_reports_both_problems_at_once():
    """
    İkisi de kötüyse tek hatada ikisi de görünmeli.

    Bir deploy'un fix-yeniden dene-fix döngüsüne girmesi yerine, tüm
    sorunları tek seferde görmesi gerekir.
    """
    with pytest.raises(ValidationError) as exc:
        _settings(environment="production")

    message = str(exc.value)
    assert "JWT_SECRET" in message
    assert "CORS_ORIGINS" in message


def test_production_with_real_values_is_allowed():
    settings = _settings(environment="production", **_SAFE)
    assert settings.is_production
    assert settings.jwt_secret == "gercek-bir-sir"


def test_development_is_not_blocked_by_defaults():
    """
    Geliştirmede varsayılan JWT_SECRET/CORS_ORIGINS ile çalışmak serbest
    olmalı -- korumanın amacı bu değil, bkz. test_llm_provider_guard.py
    içindeki eşdeğer gerekçe.
    """
    settings = _settings(environment="development")
    assert settings.jwt_secret == "CHANGE_ME_IN_PRODUCTION"
    assert settings.cors_origins == "*"
