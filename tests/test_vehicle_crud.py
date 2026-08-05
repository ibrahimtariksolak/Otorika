"""
Araç düzenleme/silme, bakım düzenleme, teşhis geçmişi temizleme testleri.

Bu uç noktalar VERİ SİLER ve DEĞİŞTİRİR; sahiplik kontrolü sızarsa
kullanıcı başkasının aracını silebilir. Bu yüzden her uç nokta için
"başkasının kaydına erişemez" testi var.
"""
import uuid
from datetime import date

import pytest


def _create_vehicle(client, headers, **overrides) -> str:
    payload = {
        "brand": "Peugeot",
        "model": "308",
        "engine_code": "1.2 PureTech",
        "year": 2018,
        "mileage_km": 90_000,
    }
    payload.update(overrides)
    resp = client.post("/api/v1/vehicles", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _create_maintenance(client, headers, vehicle_id, **overrides) -> str:
    payload = {
        "type": "periodic",
        "title": "Yağ ve filtre değişimi",
        "performed_on": date(2026, 3, 1).isoformat(),
        "mileage_km": 95_000,
        "cost_try": 4500,
        "service_name": "Yetkili servis",
        "notes": "Ankara",
    }
    payload.update(overrides)
    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance", json=payload, headers=headers
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# --------------------------------------------------------------------------
# Model yılı doğrulaması
# --------------------------------------------------------------------------


@pytest.mark.parametrize("bad_year", [2098, 1200, 0, -5])
def test_create_vehicle_rejects_impossible_year(client, register_and_login, bad_year):
    """
    Kullanıcı 2098 girebiliyordu; bu değer sonra rapor sorgusuna gidip
    'kayıt yok' üretiyor ve hatanın kaynağı belirsiz kalıyordu.
    """
    headers = register_and_login()
    resp = client.post(
        "/api/v1/vehicles",
        json={"brand": "Peugeot", "model": "308", "year": bad_year},
        headers=headers,
    )
    assert resp.status_code == 422, resp.text


def test_create_vehicle_accepts_next_model_year(client, register_and_login):
    """
    Otomotivde model yılı takvimin bir yıl önünde gidebilir (2026'da 2027
    model satılır); üst sınır bunu kesmemeli.
    """
    headers = register_and_login()
    resp = client.post(
        "/api/v1/vehicles",
        json={"brand": "Peugeot", "model": "308", "year": date.today().year + 1},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text


def test_update_vehicle_also_validates_year(client, register_and_login):
    """
    Doğrulama yalnızca oluşturmada olsaydı, kullanıcı geçerli bir yılla
    kayıt açıp sonra 2098'e çekebilirdi.
    """
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}", json={"year": 2098}, headers=headers
    )
    assert resp.status_code == 422, resp.text


def test_negative_mileage_rejected(client, register_and_login):
    headers = register_and_login()
    resp = client.post(
        "/api/v1/vehicles",
        json={"brand": "Peugeot", "model": "308", "year": 2018, "mileage_km": -1},
        headers=headers,
    )
    assert resp.status_code == 422, resp.text


# --------------------------------------------------------------------------
# Araç düzenleme
# --------------------------------------------------------------------------


def test_update_vehicle_changes_only_sent_fields(client, register_and_login):
    """
    PATCH kısmi olmalı: kullanıcı yalnızca kilometre güncellerken plakasını
    kaybetmemeli. (exclude_unset olmadan Pydantic varsayılanları yazılır.)
    """
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers, plate="06ABC123")

    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}", json={"mileage_km": 120_000}, headers=headers
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mileage_km"] == 120_000
    assert body["plate"] == "06ABC123", "gönderilmeyen alan değişmemeli"
    assert body["engine_code"] == "1.2 PureTech"


def test_cannot_update_other_users_vehicle(client, register_and_login):
    owner = register_and_login()
    vehicle_id = _create_vehicle(client, owner)

    intruder = register_and_login()
    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}", json={"mileage_km": 1}, headers=intruder
    )
    # 403 değil 404: 403, aracın var olduğunu sızdırırdı.
    assert resp.status_code == 404


# --------------------------------------------------------------------------
# Araç silme
# --------------------------------------------------------------------------


def test_delete_vehicle_removes_it(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    assert client.delete(f"/api/v1/vehicles/{vehicle_id}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/vehicles/{vehicle_id}", headers=headers).status_code == 404


def test_delete_vehicle_cleans_up_related_records(client, register_and_login):
    """
    Bağlı kayıtlar araç olmadan anlamsızdır; yetim kalmaları veritabanında
    erişilemeyen ama yer kaplayan veri bırakırdı.
    """
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    _create_maintenance(client, headers, vehicle_id)

    assert client.delete(f"/api/v1/vehicles/{vehicle_id}", headers=headers).status_code == 204

    # Araç yoksa bakım listesi de erişilemez olmalı.
    resp = client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance", headers=headers)
    assert resp.status_code == 404


def test_cannot_delete_other_users_vehicle(client, register_and_login):
    owner = register_and_login()
    vehicle_id = _create_vehicle(client, owner)

    intruder = register_and_login()
    assert client.delete(f"/api/v1/vehicles/{vehicle_id}", headers=intruder).status_code == 404
    # Araç hâlâ sahibinde durmalı.
    assert client.get(f"/api/v1/vehicles/{vehicle_id}", headers=owner).status_code == 200


# --------------------------------------------------------------------------
# Bakım kaydı düzenleme
# --------------------------------------------------------------------------


def test_update_maintenance_record(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    record_id = _create_maintenance(client, headers, vehicle_id)

    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}/maintenance/{record_id}",
        json={"cost_try": 5200, "title": "Yağ, filtre ve polen filtresi"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["cost_try"] == 5200
    assert body["title"] == "Yağ, filtre ve polen filtresi"
    assert body["notes"] == "Ankara", "gönderilmeyen alan korunmalı"
    assert body["service_name"] == "Yetkili servis"


def test_update_maintenance_validates_bounds(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    record_id = _create_maintenance(client, headers, vehicle_id)

    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}/maintenance/{record_id}",
        json={"cost_try": -100},
        headers=headers,
    )
    assert resp.status_code == 422


def test_cannot_update_other_users_maintenance(client, register_and_login):
    owner = register_and_login()
    vehicle_id = _create_vehicle(client, owner)
    record_id = _create_maintenance(client, owner, vehicle_id)

    intruder = register_and_login()
    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}/maintenance/{record_id}",
        json={"cost_try": 1},
        headers=intruder,
    )
    assert resp.status_code == 404


def test_update_unknown_maintenance_record_is_404(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    resp = client.patch(
        f"/api/v1/vehicles/{vehicle_id}/maintenance/{uuid.uuid4()}",
        json={"cost_try": 1},
        headers=headers,
    )
    assert resp.status_code == 404


# --------------------------------------------------------------------------
# Teşhis geçmişi temizleme
# --------------------------------------------------------------------------


def test_clear_diagnosis_history_requires_ownership(client, register_and_login):
    owner = register_and_login()
    vehicle_id = _create_vehicle(client, owner)

    intruder = register_and_login()
    resp = client.delete(
        "/api/v1/diagnosis", params={"vehicle_id": vehicle_id}, headers=intruder
    )
    assert resp.status_code == 404


def test_clear_diagnosis_history_on_empty_vehicle_is_ok(client, register_and_login):
    """Kayıt yokken temizleme hata vermemeli -- kullanıcı için sonuç aynı."""
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    resp = client.delete(
        "/api/v1/diagnosis", params={"vehicle_id": vehicle_id}, headers=headers
    )
    assert resp.status_code == 204


def test_delete_unknown_diagnosis_is_404(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)
    resp = client.delete(
        f"/api/v1/diagnosis/{uuid.uuid4()}",
        params={"vehicle_id": vehicle_id},
        headers=headers,
    )
    assert resp.status_code == 404
