"""
diagnosis_service, gerçek bir LLM'e (Claude API ya da yerel Ollama) HTTP
isteği atar. Testlerde ağ bağımlılığı ve maliyet olmaması için
`anthropic.Anthropic` sınıfı sahte bir istemciyle değiştirilir
(monkeypatch) -- yalnızca API sözleşmesi (tool_use bloğu şekli) test edilir,
gerçek model kalitesi değil.
"""
import pytest

from app.core.config import get_settings
from types import SimpleNamespace

import app.services.diagnosis_service as diagnosis_service
from app.core.rate_limit import diagnosis_rate_limiter

VEHICLE_PAYLOAD = {
    "brand": "Peugeot",
    "model": "308",
    "engine_code": "1.2 PureTech",
    "year": 2019,
    "mileage_km": 85000,
}

FAKE_DIAGNOSIS_RESULT = {
    "diagnosis_summary": "Olası zincir gerginlik sorunu",
    "probable_causes": ["Zincir kayışı gerginlik ayarı bozulmuş"],
    "urgency_level": "medium",
    "estimated_cost_min_try": 2000,
    "estimated_cost_max_try": 5000,
    "confidence": "medium",
    "based_on_known_chronic_issue": False,
}


class _FakeMessages:
    def create(self, **kwargs):
        tool_use_block = SimpleNamespace(type="tool_use", input=FAKE_DIAGNOSIS_RESULT)
        return SimpleNamespace(content=[tool_use_block])


class _FakeAnthropicClient:
    def __init__(self, **kwargs):
        self.messages = _FakeMessages()



@pytest.fixture(autouse=True)
def _llm_enabled(monkeypatch):
    # Bu modul LLM'li teshisin sozlesmesini sinar; ozellik varsayilan olarak
    # kapali (bkz. Settings.llm_enabled, tests/test_llm_disabled.py).
    monkeypatch.setattr(get_settings(), "llm_enabled", True)

def _create_vehicle(client, headers) -> str:
    resp = client.post("/api/v1/vehicles", json=VEHICLE_PAYLOAD, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_diagnosis_requires_auth(client):
    resp = client.post(
        "/api/v1/diagnosis",
        json={
            "vehicle_id": "00000000-0000-0000-0000-000000000000",
            "user_description": "test test test",
        },
    )
    assert resp.status_code == 401


def test_diagnosis_success_with_mocked_llm(client, register_and_login, monkeypatch):
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _FakeAnthropicClient)

    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    resp = client.post(
        "/api/v1/diagnosis",
        json={"vehicle_id": vehicle_id, "user_description": "Soğukken motor sarsıyor"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "completed"
    assert body["llm_diagnosis"] == FAKE_DIAGNOSIS_RESULT["diagnosis_summary"]
    assert body["urgency_level"] == "medium"
    assert body["estimated_cost_min_try"] == 2000


def test_diagnosis_marks_failed_on_llm_connection_error(client, register_and_login, monkeypatch):
    import anthropic

    class _BrokenMessages:
        def create(self, **kwargs):
            raise anthropic.APIConnectionError(request=SimpleNamespace())

    class _BrokenClient:
        def __init__(self, **kwargs):
            self.messages = _BrokenMessages()

    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _BrokenClient)

    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    resp = client.post(
        "/api/v1/diagnosis",
        json={"vehicle_id": vehicle_id, "user_description": "Ses geliyor"},
        headers=headers,
    )
    # Endpoint 500 + stack trace döndürmemeli; teşhis "failed" durumuyla
    # 201 döner (kayıt oluşturuldu ama teşhis üretilemedi).
    assert resp.status_code == 201, resp.text
    assert resp.json()["status"] == "failed"


def test_diagnosis_rate_limit_returns_429_after_limit_exceeded(
    client, register_and_login, monkeypatch
):
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _FakeAnthropicClient)
    # Testin hızlı ve deterministik olması için üretimdeki (saatte 10)
    # limiti geçici olarak düşür; her testte fresh bir kullanıcı olduğu için
    # global sayaç state'i başka testleri etkilemez.
    monkeypatch.setattr(diagnosis_rate_limiter, "max_requests", 2)

    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    for _ in range(2):
        resp = client.post(
            "/api/v1/diagnosis",
            json={"vehicle_id": vehicle_id, "user_description": "Soğukken motor sarsıyor"},
            headers=headers,
        )
        assert resp.status_code == 201, resp.text

    resp = client.post(
        "/api/v1/diagnosis",
        json={"vehicle_id": vehicle_id, "user_description": "Soğukken motor sarsıyor"},
        headers=headers,
    )
    assert resp.status_code == 429, resp.text
    assert "Retry-After" in resp.headers


def test_diagnosis_for_other_users_vehicle_is_not_found(client, register_and_login, monkeypatch):
    monkeypatch.setattr(diagnosis_service.anthropic, "Anthropic", _FakeAnthropicClient)

    headers_a = register_and_login()
    headers_b = register_and_login()
    vehicle_id = _create_vehicle(client, headers_a)

    resp = client.post(
        "/api/v1/diagnosis",
        json={"vehicle_id": vehicle_id, "user_description": "test test test"},
        headers=headers_b,
    )
    assert resp.status_code == 404
