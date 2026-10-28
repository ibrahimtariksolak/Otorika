"""
Arac haberleri: editoryal akis ve herkese acik sinir.

Sabitlenen sozler:
  * Yazma yalnizca yonetici. Normal kullanici API'yi dogrudan cagirsa da
    haber olusturamaz.
  * Taslak herkese GORUNMEZ -- kimligi bilinse bile 404.
  * Kaynak + tarih zorunlu; gelecek tarih ve http(s) disi baglanti red.
  * Yayindaki metin dogrudan degistirilemez: onay kaydi baska bir metni
    gostermesin.
"""
import uuid
from datetime import date, timedelta

import pytest

from app.models.user import User, UserRole

ITEM = {
    "kind": "recall",
    "title": "Örnek marka X modelinde fren hortumu geri çağırması",
    "summary": "Üretici, belirli şasi aralığındaki araçlarda fren hortumunun "
               "değiştirileceğini duyurdu. İşlem ücretsiz.",
    "brand": "Renault",
    "model": "Clio",
    "source_name": "Üreticinin Türkiye basın duyurusu",
    "source_url": "https://example.com/duyuru",
    "source_date": str(date.today() - timedelta(days=3)),
}


@pytest.fixture()
def admin_headers(client, register_and_login, db_session):
    headers = register_and_login()
    user_id = client.get("/api/v1/auth/me", headers=headers).json()["id"]
    user = db_session.get(User, uuid.UUID(user_id))
    user.role = UserRole.ADMIN
    db_session.flush()
    return headers


def _create(client, headers, **overrides) -> dict:
    resp = client.post("/api/v1/admin/news", json={**ITEM, **overrides}, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_regular_user_cannot_create_news(client, register_and_login):
    resp = client.post("/api/v1/admin/news", json=ITEM, headers=register_and_login())
    assert resp.status_code == 403


def test_draft_is_invisible_to_public_even_by_id(client, admin_headers):
    item = _create(client, admin_headers)
    assert item["status"] == "draft"

    assert client.get("/api/v1/news").json() == []
    assert client.get(f"/api/v1/news/{item['id']}").status_code == 404


def test_publish_records_who_and_when_and_becomes_public(client, admin_headers):
    item = _create(client, admin_headers)
    published = client.post(f"/api/v1/admin/news/{item['id']}/publish", headers=admin_headers)
    assert published.status_code == 200
    assert published.json()["published_at"] is not None

    public = client.get("/api/v1/news").json()
    assert [n["id"] for n in public] == [item["id"]]
    assert public[0]["source_name"] == ITEM["source_name"]


def test_published_item_cannot_be_edited_or_deleted(client, admin_headers):
    item = _create(client, admin_headers)
    client.post(f"/api/v1/admin/news/{item['id']}/publish", headers=admin_headers)

    edit = client.put(
        f"/api/v1/admin/news/{item['id']}", json={**ITEM, "title": "Değişmiş başlık metni"},
        headers=admin_headers,
    )
    assert edit.status_code == 409
    assert client.delete(f"/api/v1/admin/news/{item['id']}", headers=admin_headers).status_code == 409

    client.post(f"/api/v1/admin/news/{item['id']}/unpublish", headers=admin_headers)
    assert client.get(f"/api/v1/news/{item['id']}").status_code == 404
    assert client.put(
        f"/api/v1/admin/news/{item['id']}", json={**ITEM, "title": "Değişmiş başlık metni"},
        headers=admin_headers,
    ).status_code == 200


@pytest.mark.parametrize(
    "override",
    [
        {"source_url": "javascript:alert(1)"},
        {"source_date": str(date.today() + timedelta(days=1))},
        {"source_name": ""},
        {"summary": "kısa"},
    ],
)
def test_source_rules_are_enforced(client, admin_headers, override):
    resp = client.post("/api/v1/admin/news", json={**ITEM, **override}, headers=admin_headers)
    assert resp.status_code == 422, override


def test_public_list_filters_by_kind_and_vehicle(client, admin_headers):
    recall = _create(client, admin_headers)
    launch = _create(client, admin_headers, kind="launch", brand="Fiat", model="Egea")
    for item in (recall, launch):
        client.post(f"/api/v1/admin/news/{item['id']}/publish", headers=admin_headers)

    assert [n["id"] for n in client.get("/api/v1/news?kind=launch").json()] == [launch["id"]]
    assert [n["id"] for n in client.get("/api/v1/news?brand=renault&model=clio").json()] == [
        recall["id"]
    ]
