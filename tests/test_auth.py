from app.core.rate_limit import login_rate_limiter, register_rate_limiter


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


# --------------------------------------------------------------------------
# IP bazlı rate limit
# --------------------------------------------------------------------------
#
# Giriş/kayıt uç noktaları kimliği doğrulanmamış istek aldığı için sayaç
# kullanıcıya değil IP'ye bağlıdır. TestClient hep aynı IP'yi kullanır;
# conftest'teki autouse fixture sayaçları testler arasında sıfırlar.


def test_login_rate_limit_returns_429_after_limit_exceeded(client, monkeypatch):
    """Brute-force parola denemesi limite takılmalı."""
    monkeypatch.setattr(login_rate_limiter, "max_requests", 3)

    for _ in range(3):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "yok@example.com", "password": "yanlis"},
        )
        # Kullanıcı yok -> 401. Limit henüz dolmadığı için 429 DEĞİL.
        assert resp.status_code == 401, resp.text

    resp = client.post(
        "/api/v1/auth/login", json={"email": "yok@example.com", "password": "yanlis"}
    )
    assert resp.status_code == 429, resp.text
    assert "Retry-After" in resp.headers


def test_register_rate_limit_returns_429_after_limit_exceeded(client, monkeypatch):
    """Aynı IP'den toplu sahte hesap açma limite takılmalı."""
    monkeypatch.setattr(register_rate_limiter, "max_requests", 2)

    for index in range(2):
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"limit{index}@example.com",
                "full_name": "Kişi",
                "password": "sifre1234",
            },
        )
        assert resp.status_code == 201, resp.text

    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "limit-asildi@example.com",
            "full_name": "Kişi",
            "password": "sifre1234",
        },
    )
    assert resp.status_code == 429, resp.text
    assert "Retry-After" in resp.headers


def test_login_rate_limit_counts_forwarded_ip_separately(client, monkeypatch):
    """
    Ters vekil arkasında sayaç X-Forwarded-For'daki gerçek istemciye
    bağlanmalı -- yoksa tek bir kullanıcı, aynı vekilden gelen HERKESİ
    kilitlerdi.
    """
    monkeypatch.setattr(login_rate_limiter, "max_requests", 2)

    payload = {"email": "yok@example.com", "password": "yanlis"}
    for _ in range(2):
        assert (
            client.post(
                "/api/v1/auth/login", json=payload, headers={"X-Forwarded-For": "1.2.3.4"}
            ).status_code
            == 401
        )

    # Aynı IP -> limit doldu.
    assert (
        client.post(
            "/api/v1/auth/login", json=payload, headers={"X-Forwarded-For": "1.2.3.4"}
        ).status_code
        == 429
    )
    # Farklı IP -> kendi sayacı, hâlâ geçebilmeli.
    assert (
        client.post(
            "/api/v1/auth/login", json=payload, headers={"X-Forwarded-For": "5.6.7.8"}
        ).status_code
        == 401
    )
