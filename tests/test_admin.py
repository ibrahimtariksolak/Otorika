"""
Yönetici paneli testleri.

En kritik davranış: normal bir kullanıcının admin uç noktalarına
erişememesi. Arayüzde bağlantıyı gizlemek yeterli değil — kullanıcı
API'yi doğrudan çağırabilir. Bu testler o sınırın gerçekten var
olduğunu sabitler.
"""
import uuid

import pytest

from app.models.user import User, UserRole

REPORT = {
    "brand": "Peugeot",
    "model": "308",
    "engine_code": "1.2 PureTech",
    "year": 2018,
    "title": "Zincir sesi",
    "description": (
        "Soğukta ilk çalıştırmada motordan birkaç saniye tıkırtı geliyor, "
        "ısınınca kayboluyor."
    ),
}

APPROVE = {
    "title": "Zincir gerdirici sesi",
    "symptom": "Soğuk çalıştırmada motordan kısa süreli tıkırtı duyuluyor.",
    "probable_cause": "Zincir gerdiricisi ilk yağ basıncına kadar baskı yapmıyor.",
    "confidence": "low",
}


@pytest.fixture()
def admin_headers(client, register_and_login, db_session):
    """Bir kullanıcı oluşturup rolünü admin'e yükseltir."""
    headers = register_and_login()
    resp = client.get("/api/v1/auth/me", headers=headers)
    assert resp.status_code == 200, resp.text

    user = db_session.get(User, uuid.UUID(resp.json()["id"]))
    user.role = UserRole.ADMIN
    db_session.add(user)
    db_session.flush()
    return headers


def _create_report(client, headers) -> str:
    resp = client.post("/api/v1/issue-reports", json=REPORT, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# --------------------------------------------------------------------------
# Yetki sınırı
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/v1/admin/issue-reports"),
        ("get", "/api/v1/admin/stats"),
        ("get", "/api/v1/admin/stats/top-vehicles"),
    ],
)
def test_admin_endpoints_require_auth(client, method, path):
    resp = getattr(client, method)(path)
    assert resp.status_code == 401, resp.text


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/v1/admin/issue-reports"),
        ("get", "/api/v1/admin/stats"),
        ("get", "/api/v1/admin/stats/top-vehicles"),
    ],
)
def test_normal_user_gets_403_not_401(client, register_and_login, method, path):
    """
    Normal kullanıcı 403 almalı, 401 değil: kimliği doğrulanmış durumda,
    sorun yetki. Bu ayrım istemcinin doğru davranması için önemli --
    401 alsaydı kullanıcı tekrar giriş yapmaya yönlendirilirdi.
    """
    headers = register_and_login()
    resp = getattr(client, method)(path, headers=headers)
    assert resp.status_code == 403, resp.text


def test_normal_user_cannot_approve_report(client, register_and_login):
    headers = register_and_login()
    report_id = _create_report(client, headers)

    resp = client.post(
        f"/api/v1/admin/issue-reports/{report_id}/approve",
        json=APPROVE,
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


# --------------------------------------------------------------------------
# Moderasyon akışı
# --------------------------------------------------------------------------


def test_pending_queue_lists_unmoderated_reports(client, register_and_login, admin_headers):
    reporter = register_and_login()
    _create_report(client, reporter)

    resp = client.get("/api/v1/admin/issue-reports?status=pending", headers=admin_headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert len(body) == 1
    assert body[0]["brand"] == "Peugeot"
    # Moderatör aynı kişiden gelen seri bildirimleri fark edebilmeli.
    assert body[0]["reporter_email"] is not None


def test_approve_creates_chronic_issue(client, register_and_login, admin_headers):
    reporter = register_and_login()
    report_id = _create_report(client, reporter)

    resp = client.post(
        f"/api/v1/admin/issue-reports/{report_id}/approve",
        json=APPROVE,
        headers=admin_headers,
    )
    assert resp.status_code == 200, resp.text
    issue = resp.json()
    assert issue["title"] == "Zincir gerdirici sesi"
    # Kullanıcı kaynaklı kayıt topluluk kovasına gitmeli.
    assert issue["source_type"] == "community"
    assert issue["verification_count"] == 1

    # Kayıt gerçekten aranabilir olmalı -- onayın anlamı bu.
    resp = client.get(
        "/api/v1/chronic-issues/search",
        params={"brand": "Peugeot", "model": "308"},
    )
    assert resp.status_code == 200, resp.text
    assert any(i["title"] == "Zincir gerdirici sesi" for i in resp.json())


def test_approve_marks_report_and_records_auditor(client, register_and_login, admin_headers):
    reporter = register_and_login()
    report_id = _create_report(client, reporter)

    client.post(
        f"/api/v1/admin/issue-reports/{report_id}/approve",
        json=APPROVE,
        headers=admin_headers,
    )

    resp = client.get("/api/v1/admin/issue-reports?status=approved", headers=admin_headers)
    body = resp.json()
    assert len(body) == 1
    assert body[0]["is_moderated"] is True
    assert body[0]["is_approved"] is True
    # Denetim izi: kararın ne zaman verildiği kayıtlı olmalı.
    assert body[0]["moderated_at"] is not None


def test_reporter_sees_approved_status_in_own_list(client, register_and_login, admin_headers):
    reporter = register_and_login()
    report_id = _create_report(client, reporter)

    client.post(
        f"/api/v1/admin/issue-reports/{report_id}/approve",
        json=APPROVE,
        headers=admin_headers,
    )

    resp = client.get("/api/v1/issue-reports/mine", headers=reporter)
    assert resp.status_code == 200, resp.text
    assert resp.json()[0]["is_approved"] is True


def test_reject_requires_note(client, register_and_login, admin_headers):
    reporter = register_and_login()
    report_id = _create_report(client, reporter)

    resp = client.post(
        f"/api/v1/admin/issue-reports/{report_id}/reject",
        json={"moderator_note": ""},
        headers=admin_headers,
    )
    assert resp.status_code == 422, resp.text


def test_reject_records_reason(client, register_and_login, admin_headers):
    reporter = register_and_login()
    report_id = _create_report(client, reporter)

    resp = client.post(
        f"/api/v1/admin/issue-reports/{report_id}/reject",
        json={"moderator_note": "Yetersiz ayrıntı, tekil kullanıcı hatası."},
        headers=admin_headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_approved"] is False
    assert "Yetersiz ayrıntı" in resp.json()["moderator_note"]


def test_cannot_moderate_twice(client, register_and_login, admin_headers):
    """
    Aynı bildirim iki kez onaylanırsa iki kronik arıza kaydı oluşurdu.
    İkinci istek 409 ile reddedilmeli.
    """
    reporter = register_and_login()
    report_id = _create_report(client, reporter)

    first = client.post(
        f"/api/v1/admin/issue-reports/{report_id}/approve",
        json=APPROVE,
        headers=admin_headers,
    )
    assert first.status_code == 200, first.text

    second = client.post(
        f"/api/v1/admin/issue-reports/{report_id}/approve",
        json=APPROVE,
        headers=admin_headers,
    )
    assert second.status_code == 409, second.text


def test_stats_reflect_pending_count(client, register_and_login, admin_headers):
    reporter = register_and_login()
    _create_report(client, reporter)
    _create_report(client, reporter)

    resp = client.get("/api/v1/admin/stats", headers=admin_headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["pending_report_count"] == 2
    assert body["approved_report_count"] == 0
    assert body["user_count"] >= 2
