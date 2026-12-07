from tests.conftest import PASSWORD


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


def test_register_returns_manager_without_password(client):
    response = client.post("/auth/register", json={"username": "novi", "password": PASSWORD})
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "novi"
    assert body["club"] is None
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_username(client):
    client.post("/auth/register", json={"username": "novi", "password": PASSWORD})
    response = client.post("/auth/register", json={"username": "novi", "password": PASSWORD})
    assert response.status_code == 409


def test_register_too_short(client):
    response = client.post("/auth/register", json={"username": "ab", "password": "123"})
    assert response.status_code == 422


def test_login_wrong_password(client):
    client.post("/auth/register", json={"username": "novi", "password": PASSWORD})
    response = client.post("/auth/login", data={"username": "novi", "password": "pogresna"})
    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_token(client, login):
    response = client.get("/auth/me", headers=login("novi"))
    assert response.status_code == 200
    assert response.json()["username"] == "novi"


def test_invalid_token(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer nije-token"})
    assert response.status_code == 401