"""Signing in with email and password, against the real session check."""
import pytest

from app import auth
from app.main import app

from .test_api import client  # noqa: F401  (a fixture)


@pytest.fixture()
def real(client, monkeypatch):  # noqa: F811
    """The test client without the stand-in sign-in."""
    monkeypatch.delitem(app.dependency_overrides, auth.current_user)
    monkeypatch.setattr(auth, "_failures", {})
    return client


def _sign_in(c, email="maker1@firststeps.biz", password=auth.SAMPLE_PASSWORD):
    return c.post("/api/login", json={"email": email, "password": password})


def test_sign_in_and_out(real):
    assert real.get("/api/me").status_code == 401  # naming a user in a header is no longer enough
    r = _sign_in(real, " Maker1@FirstSteps.biz ")
    assert r.status_code == 200 and r.json()["username"] == "maker1"
    assert "password" not in " ".join(k for k in r.json() if k != "has_password")
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert real.get("/api/me").json()["email"] == "maker1@firststeps.biz"
    token = real.cookies["fs_session"]
    assert real.post("/api/logout").status_code == 204
    assert real.get("/api/me", headers={"Cookie": f"fs_session={token}"}).status_code == 401  # ended on the server too
    assert _sign_in(real, "maker1").status_code == 200  # the username works as well


def test_wrong_passwords_are_refused_and_slowed_down(real):
    unknown = _sign_in(real, "nobody@firststeps.biz")
    wrong = _sign_in(real, password="not-the-password")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()  # does not tell which emails exist
    for _ in range(auth.MAX_FAILURES - 1):
        _sign_in(real, password="not-the-password")
    assert _sign_in(real).status_code == 429
    assert _sign_in(real, "checker1@firststeps.biz").status_code == 200  # other people are not affected


def test_admin_sets_emails_and_passwords(real):
    _sign_in(real, "admin@firststeps.biz")
    body = {"username": "asha", "name": "Asha", "role": "maker", "customer_ids": [], "email": "asha@example.com"}
    user = real.post("/api/users", json=body).json()
    assert (user["email"], user["has_password"]) == ("asha@example.com", False)
    assert real.post("/api/users", json={**body, "username": "asha2"}).status_code == 409
    assert real.put(f"/api/users/{user['id']}", json={**body, "password": "short"}).status_code == 422
    assert real.put(f"/api/users/{user['id']}", json={**body, "password": "a longer one"}).json()["has_password"]
    assert _sign_in(real, "asha@example.com", "a longer one").status_code == 200
    _sign_in(real, "admin@firststeps.biz")
    real.put(f"/api/users/{user['id']}", json=body)  # no password sent: the current one stays
    assert _sign_in(real, "asha@example.com", "a longer one").status_code == 200
    _sign_in(real, "admin@firststeps.biz")
    real.put(f"/api/users/{user['id']}", json={**body, "active": False})
    assert _sign_in(real, "asha@example.com", "a longer one").status_code == 401
