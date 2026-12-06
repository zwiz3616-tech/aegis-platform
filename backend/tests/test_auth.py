import pytest

from tests.conftest import unique_email

pytestmark = pytest.mark.asyncio


async def _register(client, email=None):
    email = email or unique_email("admin")
    payload = {
        "organization_name": "Test Org",
        "admin_full_name": "Test Admin",
        "admin_email": email,
        "admin_password": "TestPass123!",
    }
    resp = await client.post("/api/v1/auth/register-organization", json=payload)
    return resp, email


async def test_register_organization_creates_working_login(client):
    resp, email = await _register(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["email"] == email
    assert body["access_token"]

    login_resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass123!"})
    assert login_resp.status_code == 200
    assert login_resp.json()["access_token"]


async def test_login_wrong_password_returns_401(client):
    _, email = await _register(client)
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword!"})
    assert resp.status_code == 401


async def test_duplicate_organization_email_returns_409(client):
    _, email = await _register(client)
    resp2, _ = await _register(client, email=email)
    assert resp2.status_code == 409


async def test_protected_route_without_token_returns_401(client):
    resp = await client.get("/api/v1/executive/overview")
    assert resp.status_code == 401


async def test_protected_route_with_garbage_token_returns_401(client):
    resp = await client.get(
        "/api/v1/executive/overview", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert resp.status_code == 401


async def test_refresh_then_revoked_logout_rejects_further_refresh(client):
    resp, _ = await _register(client)
    refresh_token = resp.json()["refresh_token"]

    refreshed = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refreshed.status_code == 200

    logout_resp = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert logout_resp.status_code == 204

    after_logout = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert after_logout.status_code == 401
