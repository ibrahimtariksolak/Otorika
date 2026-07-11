VEHICLE_PAYLOAD = {
    "brand": "Peugeot",
    "model": "308",
    "engine_code": "1.2 PureTech",
    "year": 2019,
    "mileage_km": 85000,
}


def test_create_vehicle_requires_auth(client):
    resp = client.post("/api/v1/vehicles", json=VEHICLE_PAYLOAD)
    assert resp.status_code == 401


def test_create_and_get_vehicle(client, register_and_login):
    headers = register_and_login()

    create_resp = client.post("/api/v1/vehicles", json=VEHICLE_PAYLOAD, headers=headers)
    assert create_resp.status_code == 201, create_resp.text
    vehicle = create_resp.json()
    assert vehicle["brand"] == "Peugeot"

    get_resp = client.get(f"/api/v1/vehicles/{vehicle['id']}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == vehicle["id"]


def test_list_vehicles_scoped_to_owner(client, register_and_login):
    headers_a = register_and_login()
    headers_b = register_and_login()

    client.post("/api/v1/vehicles", json=VEHICLE_PAYLOAD, headers=headers_a)

    resp_a = client.get("/api/v1/vehicles", headers=headers_a)
    resp_b = client.get("/api/v1/vehicles", headers=headers_b)
    assert len(resp_a.json()) == 1
    assert len(resp_b.json()) == 0


def test_cannot_read_other_users_vehicle(client, register_and_login):
    headers_a = register_and_login()
    headers_b = register_and_login()

    create_resp = client.post("/api/v1/vehicles", json=VEHICLE_PAYLOAD, headers=headers_a)
    vehicle_id = create_resp.json()["id"]

    resp = client.get(f"/api/v1/vehicles/{vehicle_id}", headers=headers_b)
    assert resp.status_code == 404
