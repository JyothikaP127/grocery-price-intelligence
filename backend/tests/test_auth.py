import bcrypt
from sqlalchemy import select

from app.models.refresh_token import RefreshToken
from app.models.user import User

REGISTER_URL = "/auth/register"
LOGIN_URL = "/auth/login"
REFRESH_URL = "/auth/refresh"
LOGOUT_URL = "/auth/logout"
ME_URL = "/auth/me"


def _register(client, email="alice@example.com", password="correct-horse-1", full_name="Alice"):
    return client.post(REGISTER_URL, json={"email": email, "password": password, "full_name": full_name})


def _login(client, email="alice@example.com", password="correct-horse-1"):
    return client.post(LOGIN_URL, json={"email": email, "password": password})


# --- registration -----------------------------------------------------


def test_register_succeeds_and_hides_password(client):
    response = _register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert body["full_name"] == "Alice"
    assert body["role"] == "user"
    assert body["is_active"] is True
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email_returns_409(client):
    first = _register(client, email="dup@example.com")
    assert first.status_code == 201
    second = _register(client, email="dup@example.com")
    assert second.status_code == 409


def test_register_is_case_insensitive_on_email_duplicate(client):
    first = _register(client, email="Case@Example.com")
    assert first.status_code == 201
    second = _register(client, email="case@example.com")
    assert second.status_code == 409


def test_register_invalid_email_returns_422(client):
    response = client.post(REGISTER_URL, json={"email": "not-an-email", "password": "correct-horse-1"})
    assert response.status_code == 422


def test_register_short_password_returns_422(client):
    response = client.post(REGISTER_URL, json={"email": "short@example.com", "password": "short"})
    assert response.status_code == 422


def test_register_missing_fields_returns_422(client):
    response = client.post(REGISTER_URL, json={"email": "missing@example.com"})
    assert response.status_code == 422


def test_password_is_hashed_not_plaintext(client, db):
    _register(client, email="hashcheck@example.com", password="correct-horse-1")
    user = db.execute(select(User).where(User.email == "hashcheck@example.com")).scalar_one()
    assert user.password_hash != "correct-horse-1"
    assert user.password_hash.startswith("$2b$")
    assert bcrypt.checkpw(b"correct-horse-1", user.password_hash.encode("utf-8"))


# --- login --------------------------------------------------------------


def test_login_succeeds_and_sets_httponly_refresh_cookie(client):
    _register(client)
    response = _login(client)
    assert response.status_code == 200

    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert "refresh_token" not in body
    assert "refresh_token" not in str(body.get("user", {}))

    set_cookie = response.headers.get("set-cookie", "")
    assert "refresh_token=" in set_cookie
    assert "HttpOnly" in set_cookie


def test_login_wrong_password_returns_401(client):
    _register(client)
    response = _login(client, password="wrong-password")
    assert response.status_code == 401


def test_login_nonexistent_email_returns_401_generic_message(client):
    response = _login(client, email="ghost@example.com", password="whatever123")
    assert response.status_code == 401
    # same generic message as a wrong-password failure (no user enumeration)
    assert "incorrect" in response.json()["detail"].lower() or "invalid" in response.json()["detail"].lower()


def test_disabled_user_cannot_login(client, db):
    _register(client, email="disabled@example.com")
    user = db.execute(select(User).where(User.email == "disabled@example.com")).scalar_one()
    user.is_active = False
    db.commit()

    response = _login(client, email="disabled@example.com")
    assert response.status_code == 401


# --- /auth/me ------------------------------------------------------------


def test_me_without_token_returns_401(client):
    response = client.get(ME_URL)
    assert response.status_code == 401


def test_me_with_garbage_token_returns_401(client):
    response = client.get(ME_URL, headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_me_with_valid_token_returns_profile(client):
    _register(client, email="me@example.com")
    login_resp = _login(client, email="me@example.com")
    access_token = login_resp.json()["access_token"]

    response = client.get(ME_URL, headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_me_rejects_disabled_user_even_with_valid_token(client, db):
    _register(client, email="revokeme@example.com")
    access_token = _login(client, email="revokeme@example.com").json()["access_token"]

    user = db.execute(select(User).where(User.email == "revokeme@example.com")).scalar_one()
    user.is_active = False
    db.commit()

    response = client.get(ME_URL, headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 401


# --- refresh --------------------------------------------------------------


def test_refresh_with_valid_cookie_issues_new_access_token(client):
    _register(client, email="refresh@example.com")
    login_resp = _login(client, email="refresh@example.com")
    old_access_token = login_resp.json()["access_token"]

    refresh_resp = client.post(REFRESH_URL)
    assert refresh_resp.status_code == 200
    new_access_token = refresh_resp.json()["access_token"]
    assert new_access_token != old_access_token

    me_resp = client.get(ME_URL, headers={"Authorization": f"Bearer {new_access_token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "refresh@example.com"


def test_refresh_without_cookie_returns_401(client):
    response = client.post(REFRESH_URL)
    assert response.status_code == 401


def test_refresh_with_garbage_cookie_returns_401(client):
    client.cookies.set("refresh_token", "not-a-real-refresh-token")
    response = client.post(REFRESH_URL)
    assert response.status_code == 401


def test_refresh_rotation_old_token_cannot_be_reused(client, db):
    _register(client, email="rotate@example.com")
    _login(client, email="rotate@example.com")
    old_cookie = client.cookies.get("refresh_token")

    first_refresh = client.post(REFRESH_URL)
    assert first_refresh.status_code == 200
    new_cookie = client.cookies.get("refresh_token")
    assert new_cookie != old_cookie

    # Replay the old (now-rotated-out) refresh token.
    client.cookies.set("refresh_token", old_cookie)
    reuse_attempt = client.post(REFRESH_URL)
    assert reuse_attempt.status_code == 401

    # Reuse detection must revoke the whole chain — the legitimate new
    # token must ALSO stop working now.
    client.cookies.set("refresh_token", new_cookie)
    second_attempt_with_new = client.post(REFRESH_URL)
    assert second_attempt_with_new.status_code == 401


def test_logout_revokes_refresh_token_and_clears_cookie(client):
    _register(client, email="logout@example.com")
    _login(client, email="logout@example.com")

    logout_resp = client.post(LOGOUT_URL)
    assert logout_resp.status_code == 204

    set_cookie = logout_resp.headers.get("set-cookie", "")
    assert "refresh_token=" in set_cookie

    refresh_after_logout = client.post(REFRESH_URL)
    assert refresh_after_logout.status_code == 401


def test_logout_is_idempotent_without_cookie(client):
    response = client.post(LOGOUT_URL)
    assert response.status_code == 204


def test_revoked_refresh_token_row_exists_and_is_marked(client, db):
    _register(client, email="auditcheck@example.com")
    _login(client, email="auditcheck@example.com")
    cookie = client.cookies.get("refresh_token")

    client.post(LOGOUT_URL)

    from app.core.security import hash_refresh_token

    token_row = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(cookie))
    ).scalar_one()
    assert token_row.revoked_at is not None
