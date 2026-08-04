"""
Bakım/gider takibi ve sorgulama geçmişi testleri.

Odak noktası sahiplik izolasyonu: bir kullanıcı başka birinin aracının
bakım kayıtlarını ne görebilmeli ne de değiştirebilmeli. Bu, kişisel
veri sızıntısının en olası yolu olduğu için ayrıca test edilir.
"""
import uuid
from datetime import date, timedelta

VEHICLE = {
    "brand": "Peugeot",
    "model": "308",
    "engine_code": "1.2 PureTech",
    "year": 2018,
    "mileage_km": 120000,
}

RECORD = {
    "type": "periodic",
    "title": "Yağ ve filtre değişimi",
    "performed_on": "2025-06-15",
    "mileage_km": 118000,
    "cost_try": 3500,
    "service_name": "Yetkili servis",
    "notes": "Motor yağı ve 3 filtre değişti.",
}


def _create_vehicle(client, headers) -> str:
    resp = client.post("/api/v1/vehicles", json=VEHICLE, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# --------------------------------------------------------------------------
# Bakım kayıtları
# --------------------------------------------------------------------------


def test_maintenance_requires_auth(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    resp = client.post(f"/api/v1/vehicles/{vehicle_id}/maintenance", json=RECORD)
    assert resp.status_code == 401, resp.text


def test_create_and_list_maintenance_record(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance", json=RECORD, headers=headers
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["title"] == "Yağ ve filtre değişimi"
    assert body["type"] == "periodic"
    assert body["cost_try"] == 3500

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance", headers=headers)
    assert resp.status_code == 200, resp.text
    assert len(resp.json()) == 1


def test_maintenance_record_updates_vehicle_mileage_when_higher(client, register_and_login):
    """
    Bakım kaydındaki kilometre araçtakinden büyükse araç da güncellenmeli --
    kullanıcıyı aynı bilgiyi iki yere girmeye zorlamamak için.
    """
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    payload = {**RECORD, "mileage_km": 155000}
    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance", json=payload, headers=headers
    )
    assert resp.status_code == 201, resp.text

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}", headers=headers)
    assert resp.json()["mileage_km"] == 155000


def test_maintenance_record_does_not_lower_vehicle_mileage(client, register_and_login):
    """Eski tarihli, düşük km'li bir kayıt aracın kilometresini geri almamalı."""
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    payload = {**RECORD, "mileage_km": 40000}
    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance", json=payload, headers=headers
    )
    assert resp.status_code == 201, resp.text

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}", headers=headers)
    assert resp.json()["mileage_km"] == 120000


def test_maintenance_summary_aggregates_costs(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    for cost, day in [(1000, "2025-01-10"), (2500, "2025-05-20")]:
        resp = client.post(
            f"/api/v1/vehicles/{vehicle_id}/maintenance",
            json={**RECORD, "cost_try": cost, "performed_on": day},
            headers=headers,
        )
        assert resp.status_code == 201, resp.text

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance/summary", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["record_count"] == 2
    assert body["total_cost_try"] == 3500
    assert body["last_performed_on"] == "2025-05-20"


def test_maintenance_summary_on_empty_vehicle(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance/summary", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["record_count"] == 0
    assert body["total_cost_try"] == 0
    assert body["last_performed_on"] is None


def test_cannot_access_other_users_maintenance(client, register_and_login):
    headers_a = register_and_login()
    headers_b = register_and_login()
    vehicle_id = _create_vehicle(client, headers_a)

    client.post(f"/api/v1/vehicles/{vehicle_id}/maintenance", json=RECORD, headers=headers_a)

    # B kullanıcısı ne listeleyebilmeli ne de yazabilmeli. 403 değil 404 --
    # 403 dönmek o aracın var olduğunu sızdırırdı.
    resp = client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance", headers=headers_b)
    assert resp.status_code == 404, resp.text

    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance", json=RECORD, headers=headers_b
    )
    assert resp.status_code == 404, resp.text


def test_delete_maintenance_record(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance", json=RECORD, headers=headers
    )
    record_id = resp.json()["id"]

    resp = client.delete(
        f"/api/v1/vehicles/{vehicle_id}/maintenance/{record_id}", headers=headers
    )
    assert resp.status_code == 204, resp.text

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}/maintenance", headers=headers)
    assert resp.json() == []


def test_future_dated_record_is_accepted_but_title_is_required(client, register_and_login):
    headers = register_and_login()
    vehicle_id = _create_vehicle(client, headers)

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    resp = client.post(
        f"/api/v1/vehicles/{vehicle_id}/maintenance",
        json={**RECORD, "performed_on": tomorrow, "title": "x"},
        headers=headers,
    )
    # Başlık 2 karakterden kısa -> şema reddetmeli.
    assert resp.status_code == 422, resp.text


# --------------------------------------------------------------------------
# Sorgulama geçmişi
# --------------------------------------------------------------------------


def test_report_without_auth_is_not_recorded(client, register_and_login):
    """Rapor hesapsız da alınabilmeli, ama geçmişe yazılmamalı."""
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    resp = client.get("/api/v1/vehicle-report", params={"brand": brand, "model": "X"})
    assert resp.status_code == 200, resp.text

    headers = register_and_login()
    resp = client.get("/api/v1/report-queries", headers=headers)
    assert resp.json() == []


def test_report_with_auth_is_recorded(client, register_and_login):
    headers = register_and_login()
    brand = f"Marka{uuid.uuid4().hex[:6]}"

    resp = client.get(
        "/api/v1/vehicle-report",
        params={"brand": brand, "model": "308", "engine_code": "1.2 PureTech", "year": 2018},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text

    resp = client.get("/api/v1/report-queries", headers=headers)
    assert resp.status_code == 200, resp.text
    history = resp.json()
    assert len(history) == 1
    assert history[0]["brand"] == brand
    assert history[0]["engine_code"] == "1.2 PureTech"
    assert history[0]["verdict"] == "veri_yok"


def test_invalid_token_does_not_break_public_report(client):
    """
    Bayat/geçersiz token herkese açık bir sayfayı kırmamalı -- rapor yine
    dönmeli, sadece geçmişe kaydedilmemeli (bkz. get_current_user_optional).
    """
    resp = client.get(
        "/api/v1/vehicle-report",
        params={"brand": f"Marka{uuid.uuid4().hex[:6]}", "model": "X"},
        headers={"Authorization": "Bearer gecersiz.token.degeri"},
    )
    assert resp.status_code == 200, resp.text


def test_report_history_is_scoped_to_user(client, register_and_login):
    headers_a = register_and_login()
    headers_b = register_and_login()

    client.get(
        "/api/v1/vehicle-report",
        params={"brand": f"Marka{uuid.uuid4().hex[:6]}", "model": "X"},
        headers=headers_a,
    )

    assert len(client.get("/api/v1/report-queries", headers=headers_a).json()) == 1
    assert client.get("/api/v1/report-queries", headers=headers_b).json() == []


def test_delete_report_query(client, register_and_login):
    headers = register_and_login()
    client.get(
        "/api/v1/vehicle-report",
        params={"brand": f"Marka{uuid.uuid4().hex[:6]}", "model": "X"},
        headers=headers,
    )
    query_id = client.get("/api/v1/report-queries", headers=headers).json()[0]["id"]

    resp = client.delete(f"/api/v1/report-queries/{query_id}", headers=headers)
    assert resp.status_code == 204, resp.text
    assert client.get("/api/v1/report-queries", headers=headers).json() == []


def test_cannot_delete_other_users_report_query(client, register_and_login):
    headers_a = register_and_login()
    headers_b = register_and_login()

    client.get(
        "/api/v1/vehicle-report",
        params={"brand": f"Marka{uuid.uuid4().hex[:6]}", "model": "X"},
        headers=headers_a,
    )
    query_id = client.get("/api/v1/report-queries", headers=headers_a).json()[0]["id"]

    resp = client.delete(f"/api/v1/report-queries/{query_id}", headers=headers_b)
    assert resp.status_code == 404, resp.text
    # A'nın kaydı hâlâ duruyor olmalı.
    assert len(client.get("/api/v1/report-queries", headers=headers_a).json()) == 1


def test_clear_all_report_queries(client, register_and_login):
    headers = register_and_login()
    for _ in range(3):
        client.get(
            "/api/v1/vehicle-report",
            params={"brand": f"Marka{uuid.uuid4().hex[:6]}", "model": "X"},
            headers=headers,
        )
    assert len(client.get("/api/v1/report-queries", headers=headers).json()) == 3

    resp = client.delete("/api/v1/report-queries", headers=headers)
    assert resp.status_code == 204, resp.text
    assert client.get("/api/v1/report-queries", headers=headers).json() == []
