from app.core.security import hash_password, verify_password


def signup(client, email="alice@example.com", password="Password123"):
    return client.post(
        "/auth/signup",
        json={"name": "Alice", "email": email, "password": password},
    )


def login(client, email="alice@example.com", password="Password123"):
    return client.post("/auth/login", data={"username": email, "password": password})


def test_password_hashing():
    hashed = hash_password("Password123")
    assert hashed != "Password123"
    assert verify_password("Password123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_signup_success_hides_password(client):
    response = signup(client)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert "password" not in data
    assert "password_hash" not in data


def test_signup_duplicate_email_is_rejected(client):
    assert signup(client, email="Mixed@Example.com").status_code == 201
    assert signup(client, email="mixed@example.com").status_code == 409


def test_signup_rejects_short_password(client):
    assert signup(client, password="123").status_code == 422


def test_signup_rejects_invalid_email(client):
    assert signup(client, email="not-an-email").status_code == 422


def test_login_success_returns_token(client):
    signup(client)
    response = login(client)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_is_rejected(client):
    signup(client)
    assert login(client, password="WrongPassword1").status_code == 401


def test_login_unknown_user_is_rejected(client):
    assert login(client, email="nobody@example.com").status_code == 401


def test_me_returns_profile_with_token(client, create_user):
    headers = create_user("alice@example.com")
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_rejects_invalid_token(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not.a.real.token"})
    assert response.status_code == 401