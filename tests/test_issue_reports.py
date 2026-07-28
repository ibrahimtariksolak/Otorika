"""
Kullanıcı arıza bildirimi (crowdsource) uç noktalarının testleri.

Kritik davranış: bildirimler ASLA doğrudan onaylı sayılmaz. Bir kullanıcı
`is_approved=True` göndererek moderasyonu atlayamamalı -- bu, veritabanının
"doğrulanmış veri" iddiasının tek teknik güvencesi.
"""
import pytest

from app.core.rate_limit import issue_report_rate_limiter

VALID_PAYLOAD = {
    "brand": "Peugeot",
    "model": "308",
    "engine_code": "1.2 PureTech",
    "year": 2018,
    "mileage_km": 120000,
    "title": "Zincir gerdirici sesi",
    "description": (
        "Soğukta ilk çalıştırmada motordan birkaç saniye süren tıkırtı geliyor, "
        "ısınınca kayboluyor. Serviste zincir gerdiricinin baskı yapmadığı söylendi."
    ),
}


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Testler arasında rate limit sayacı sızmasın."""
    issue_report_rate_limiter.reset()
    yield
    issue_report_rate_limiter.reset()


def test_create_issue_report_requires_auth(client):
    resp = client.post("/api/v1/issue-reports", json=VALID_PAYLOAD)
    assert resp.status_code == 401, resp.text


def test_create_issue_report_starts_unmoderated(client, register_and_login):
    headers = register_and_login()
    resp = client.post("/api/v1/issue-reports", json=VALID_PAYLOAD, headers=headers)
    assert resp.status_code == 201, resp.text

    body = resp.json()
    assert body["brand"] == "Peugeot"
    assert body["engine_code"] == "1.2 PureTech"
    # Moderasyon güvencesi: yeni kayıt her zaman beklemede ve onaysız.
    assert body["is_moderated"] is False
    assert body["is_approved"] is False


def test_user_cannot_self_approve_report(client, register_and_login):
    """
    Kullanıcı gövdeye is_approved/is_moderated koysa bile bunlar yok sayılmalı.
    IssueReportCreate şemasında bu alanlar hiç yok; sunucu kendi değerini yazar.
    """
    headers = register_and_login()
    payload = {**VALID_PAYLOAD, "is_moderated": True, "is_approved": True}
    resp = client.post("/api/v1/issue-reports", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    assert resp.json()["is_moderated"] is False
    assert resp.json()["is_approved"] is False


def test_short_description_is_rejected(client, register_and_login):
    headers = register_and_login()
    payload = {**VALID_PAYLOAD, "description": "kisa"}
    resp = client.post("/api/v1/issue-reports", json=payload, headers=headers)
    assert resp.status_code == 422, resp.text


def test_list_mine_only_returns_own_reports(client, register_and_login):
    headers_a = register_and_login()
    headers_b = register_and_login()

    resp = client.post("/api/v1/issue-reports", json=VALID_PAYLOAD, headers=headers_a)
    assert resp.status_code == 201, resp.text

    resp = client.get("/api/v1/issue-reports/mine", headers=headers_a)
    assert resp.status_code == 200, resp.text
    assert len(resp.json()) == 1

    # Başka bir kullanıcı, A'nın bildirimini görmemeli.
    resp = client.get("/api/v1/issue-reports/mine", headers=headers_b)
    assert resp.status_code == 200, resp.text
    assert resp.json() == []


def test_issue_report_rate_limit_returns_429(client, register_and_login, monkeypatch):
    monkeypatch.setattr(issue_report_rate_limiter, "max_requests", 2)
    headers = register_and_login()

    for _ in range(2):
        resp = client.post("/api/v1/issue-reports", json=VALID_PAYLOAD, headers=headers)
        assert resp.status_code == 201, resp.text

    resp = client.post("/api/v1/issue-reports", json=VALID_PAYLOAD, headers=headers)
    assert resp.status_code == 429, resp.text
    assert "Retry-After" in resp.headers
