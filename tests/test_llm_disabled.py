"""
LLM kapaliyken (varsayilan) teshis uclari 503 doner ve LLM istemcisi HIC
kurulmaz.

Neden ayri bir test: kapali ozellik icin en kotu sonuc "anahtar bos, istek
yine de gonderildi, FAILED kaydi yazildi" ya da "bos bir teshis basariyla
dondu" olurdu. Iki ucun da istemci kurmadan durdugunu sahte bir sinifla
olcuyoruz -- sinif kurulursa test kirmiziya doner.
"""
import pytest

import app.services.diagnosis_service as diagnosis_service
from app.core.config import get_settings
from app.models.diagnosis import DiagnosisRequest


class _MustNotBeBuilt:
    def __init__(self, **kwargs):
        raise AssertionError("LLM kapaliyken Anthropic istemcisi kuruldu")


@pytest.fixture(autouse=True)
def _llm_disabled(monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_enabled", False)
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _MustNotBeBuilt)


def test_llm_is_disabled_by_default():
    from app.core.config import Settings

    assert Settings.model_fields["llm_enabled"].default is False


def test_quick_diagnosis_returns_503_when_llm_disabled(client, db_session):
    response = client.post(
        "/api/v1/diagnosis/quick",
        json={
            "brand": "Renault",
            "model": "Clio",
            "year": 2017,
            "user_description": "Soğuk çalıştırmada motor tekliyor ve titriyor",
        },
    )
    assert response.status_code == 503
    assert "LLM_ENABLED" in response.json()["detail"]
    assert db_session.query(DiagnosisRequest).count() == 0


def test_vehicle_diagnosis_returns_503_before_auth_when_llm_disabled(client):
    # Giris yapilmamis istek bile 401 degil 503 almali: kapali bir ozellik
    # icin "once giris yap" demek kullaniciyi yanlis yonlendirir.
    response = client.post(
        "/api/v1/diagnosis",
        json={
            "vehicle_id": "00000000-0000-0000-0000-000000000000",
            "user_description": "Soğuk çalıştırmada motor tekliyor ve titriyor",
        },
    )
    assert response.status_code == 503
