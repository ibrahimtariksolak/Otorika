"""
Kayitsiz hizli teshis (/diagnosis/quick) testleri.

Bu uc uc sozun ustune kurulu ve her biri ayri test ediliyor:
  1. Giris gerektirmez.
  2. HICBIR SEY kaydetmez -- kullanicinin metni dahil.
  3. Anonim LLM maliyeti sinirlidir: IP basina VE toplamda. Yalnizca IP
     siniri olsaydi, X-Forwarded-For uydurarak sinirsiz cagri yapilabilirdi.
"""
import pytest

from app.core.config import get_settings
from types import SimpleNamespace

import app.services.diagnosis_service as diagnosis_service
from app.core.rate_limit import quick_diagnosis_global_limiter
from app.models.diagnosis import DiagnosisRequest

URL = "/api/v1/diagnosis/quick"
PAYLOAD = {
    "brand": "Renault",
    "model": "Clio",
    "engine_code": "1.5 dCi",
    "year": 2017,
    "user_description": "Soğuk çalıştırmada motor tekliyor ve titriyor",
}
FAKE_RESULT = {
    "diagnosis_summary": "Olası enjektör sorunu",
    "probable_causes": ["Enjektör sızdırması", "Kızdırma bujisi"],
    "urgency_level": "medium",
    "estimated_cost_min_try": 3000,
    "estimated_cost_max_try": 9000,
    "confidence": "low",
    "based_on_known_chronic_issue": False,
}



@pytest.fixture(autouse=True)
def _llm_enabled(monkeypatch):
    # Bu modul LLM'li teshisin sozlesmesini sinar; ozellik varsayilan olarak
    # kapali (bkz. Settings.llm_enabled, tests/test_llm_disabled.py).
    monkeypatch.setattr(get_settings(), "llm_enabled", True)

def _fake_client(captured: list | None = None, result: dict = FAKE_RESULT):
    class _Messages:
        def create(self, **kwargs):
            if captured is not None:
                captured.append(kwargs)
            return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=result)])

    class _Client:
        def __init__(self, **kwargs):
            self.messages = _Messages()

    return _Client


def test_quick_diagnosis_works_without_login(client, monkeypatch):
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _fake_client())

    resp = client.post(URL, json=PAYLOAD)

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "completed"
    assert body["llm_diagnosis"] == FAKE_RESULT["diagnosis_summary"]
    assert body["probable_causes"] == FAKE_RESULT["probable_causes"]
    assert body["urgency_level"] == "medium"
    assert "id" not in body, "kaydedilmeyen bir sonucun kimligi olamaz"


def test_quick_diagnosis_persists_nothing(client, db_session, monkeypatch):
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _fake_client())
    before = db_session.query(DiagnosisRequest).count()

    client.post(URL, json=PAYLOAD)

    assert db_session.query(DiagnosisRequest).count() == before


def test_quick_diagnosis_masks_personal_data_before_llm(client, monkeypatch):
    captured: list = []
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _fake_client(captured))

    client.post(
        URL,
        json={**PAYLOAD, "user_description": "Motor tekliyor, beni 0532 123 45 67'den arayın"},
    )

    prompt = captured[0]["messages"][0]["content"]
    assert "0532 123 45 67" not in prompt


def test_quick_diagnosis_handles_missing_year_and_mileage(client, monkeypatch):
    captured: list = []
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _fake_client(captured))

    resp = client.post(URL, json={"brand": "Fiat", "model": "Egea",
                                  "user_description": "Vites geçişlerinde vuruntu var"})

    assert resp.status_code == 200, resp.text
    prompt = captured[0]["messages"][0]["content"]
    assert "None" not in prompt, "eksik alan modele 'None' diye gitmemeli"


def test_quick_diagnosis_reports_llm_failure_as_failed(client, monkeypatch):
    import anthropic

    class _Broken:
        def __init__(self, **kwargs):
            self.messages = SimpleNamespace(
                create=lambda **k: (_ for _ in ()).throw(
                    anthropic.APIConnectionError(request=SimpleNamespace())
                )
            )

    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _Broken)

    body = client.post(URL, json=PAYLOAD).json()

    assert body["status"] == "failed"
    assert body["llm_diagnosis"] is None


def test_quick_diagnosis_rejects_too_short_description(client):
    resp = client.post(URL, json={**PAYLOAD, "user_description": "kısa"})
    assert resp.status_code == 422


def test_quick_diagnosis_ip_limit(client, monkeypatch):
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _fake_client())

    statuses = [client.post(URL, json=PAYLOAD).status_code for _ in range(4)]

    assert statuses[:3] == [200, 200, 200]
    assert statuses[3] == 429


def test_quick_diagnosis_global_cap_survives_spoofed_ips(client, monkeypatch):
    """
    Her istek farkli bir X-Forwarded-For yazsa da toplam tavan tutmali.

    Mutasyon kontrolu: enforce_quick_diagnosis_rate_limit icindeki toplam
    kontrol kaldirilirsa bu test kirmiziya doner.
    """
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _fake_client())
    monkeypatch.setattr(quick_diagnosis_global_limiter, "max_requests", 2)

    statuses = [
        client.post(URL, json=PAYLOAD, headers={"X-Forwarded-For": f"10.0.0.{i}"}).status_code
        for i in range(3)
    ]

    assert statuses == [200, 200, 429]
