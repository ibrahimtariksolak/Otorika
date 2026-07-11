def test_register_creates_user(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "yeni@example.com", "full_name": "Yeni Kullanıcı", "password": "sifre1234"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == "yeni@example.com"
    assert body["role"] == "owner"
    assert "hashed_password" not in body  # şema parolayı asla dışarı sızdırmamalı


def test_register_duplicate_email_rejected(client):
    payload = {"email": "tekrar@example.com", "full_name": "Kişi", "password": "sifre1234"}
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


def test_login_success_returns_token(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "giris@example.com", "full_name": "Kişi", "password": "sifre1234"},
    )
    resp = client.post(
        "/api/v1/auth/login", json={"email": "giris@example.com", "password": "sifre1234"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) > 20


def test_login_wrong_password_rejected(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "yanlis@example.com", "full_name": "Kişi", "password": "sifre1234"},
    )
    resp = client.post(
        "/api/v1/auth/login", json={"email": "yanlis@example.com", "password": "yanlis-sifre"}
    )
    assert resp.status_code == 401


def test_login_unknown_email_rejected(client):
    resp = client.post(
        "/api/v1/auth/login", json={"email": "yok@example.com", "password": "herhangi"}
    )
    assert resp.status_code == 401
