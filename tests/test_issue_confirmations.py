"""
"Ben de yaşadım" onay akışı testleri.

En kritik davranış: kullanıcı başına tek oy. Bu olmadan verification
sayısı tek kişi tarafından şişirilebilir ve veritabanının güvenilirlik
iddiası çöker.
"""
import uuid

import pytest

from app.models.chronic_issue import (
    ChronicIssue,
    ChronicIssueConfidence,
    ChronicIssueSourceType,
)


@pytest.fixture()
def issue(db_session) -> ChronicIssue:
    record = ChronicIssue(
        brand=f"Marka{uuid.uuid4().hex[:6]}",
        model="308",
        engine_code="1.2 PureTech",
        year_from=2014,
        year_to=2020,
        title="Zincir gerdirici sesi",
        symptom="Soğukta motordan tıkırtı",
        probable_cause="Gerdirici baskı yapmıyor",
        source_type=ChronicIssueSourceType.EDITORIAL,
        confidence=ChronicIssueConfidence.HIGH,
        verification_count=12,
    )
    db_session.add(record)
    db_session.flush()
    return record


def test_get_confirmations_requires_no_auth(client, issue):
    resp = client.get(f"/api/v1/chronic-issues/{issue.id}/confirmations")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["experienced_count"] == 0
    assert body["not_experienced_count"] == 0
    assert body["my_vote"] is None


def test_vote_requires_auth(client, issue):
    resp = client.put(
        f"/api/v1/chronic-issues/{issue.id}/confirmations",
        json={"vote": "experienced"},
    )
    assert resp.status_code == 401, resp.text


def test_vote_is_counted_and_reflected_in_my_vote(client, register_and_login, issue):
    headers = register_and_login()
    resp = client.put(
        f"/api/v1/chronic-issues/{issue.id}/confirmations",
        json={"vote": "experienced"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["experienced_count"] == 1
    assert body["my_vote"] == "experienced"


def test_second_vote_from_same_user_updates_instead_of_adding(
    client, register_and_login, issue
):
    """
    Kullanıcı başına tek oy. İkinci kez oy vermek sayacı 2'ye çıkarmamalı --
    bu olmadan tek kişi verification sayısını şişirebilirdi.
    """
    headers = register_and_login()
    url = f"/api/v1/chronic-issues/{issue.id}/confirmations"

    client.put(url, json={"vote": "experienced"}, headers=headers)
    resp = client.put(url, json={"vote": "experienced"}, headers=headers)

    assert resp.json()["experienced_count"] == 1


def test_changing_vote_moves_the_count(client, register_and_login, issue):
    headers = register_and_login()
    url = f"/api/v1/chronic-issues/{issue.id}/confirmations"

    client.put(url, json={"vote": "experienced"}, headers=headers)
    resp = client.put(url, json={"vote": "not_experienced"}, headers=headers)

    body = resp.json()
    assert body["experienced_count"] == 0
    assert body["not_experienced_count"] == 1
    assert body["my_vote"] == "not_experienced"


def test_votes_from_different_users_accumulate(client, register_and_login, issue):
    url = f"/api/v1/chronic-issues/{issue.id}/confirmations"

    for _ in range(3):
        headers = register_and_login()
        client.put(url, json={"vote": "experienced"}, headers=headers)

    resp = client.get(url)
    assert resp.json()["experienced_count"] == 3


def test_remove_vote(client, register_and_login, issue):
    headers = register_and_login()
    url = f"/api/v1/chronic-issues/{issue.id}/confirmations"

    client.put(url, json={"vote": "experienced"}, headers=headers)
    resp = client.delete(url, headers=headers)
    assert resp.status_code == 204, resp.text

    resp = client.get(url, headers=headers)
    body = resp.json()
    assert body["experienced_count"] == 0
    assert body["my_vote"] is None


def test_remove_vote_is_idempotent(client, register_and_login, issue):
    """Oy yokken silmek de 204 dönmeli -- istemcinin durum tutmasını gerektirmesin."""
    headers = register_and_login()
    resp = client.delete(
        f"/api/v1/chronic-issues/{issue.id}/confirmations", headers=headers
    )
    assert resp.status_code == 204, resp.text


def test_my_vote_is_not_leaked_between_users(client, register_and_login, issue):
    url = f"/api/v1/chronic-issues/{issue.id}/confirmations"
    headers_a = register_and_login()
    headers_b = register_and_login()

    client.put(url, json={"vote": "experienced"}, headers=headers_a)

    assert client.get(url, headers=headers_a).json()["my_vote"] == "experienced"
    # B oy vermedi; sayacı görmeli ama kendi oyu None olmalı.
    body_b = client.get(url, headers=headers_b).json()
    assert body_b["experienced_count"] == 1
    assert body_b["my_vote"] is None


def test_vote_on_unknown_issue_returns_404(client, register_and_login):
    headers = register_and_login()
    resp = client.put(
        f"/api/v1/chronic-issues/{uuid.uuid4()}/confirmations",
        json={"vote": "experienced"},
        headers=headers,
    )
    assert resp.status_code == 404, resp.text


def test_invalid_vote_value_is_rejected(client, register_and_login, issue):
    headers = register_and_login()
    resp = client.put(
        f"/api/v1/chronic-issues/{issue.id}/confirmations",
        json={"vote": "belki"},
        headers=headers,
    )
    assert resp.status_code == 422, resp.text
