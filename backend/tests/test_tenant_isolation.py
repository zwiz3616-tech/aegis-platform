"""Cross-tenant data access tests — see SECURITY_DESIGN.md §3."""

import pytest

from tests.conftest import unique_email

pytestmark = pytest.mark.asyncio


async def _register_and_login(client, org_name):
    email = unique_email("admin")
    payload = {
        "organization_name": org_name,
        "admin_full_name": "Admin",
        "admin_email": email,
        "admin_password": "TestPass123!",
    }
    resp = await client.post("/api/v1/auth/register-organization", json=payload)
    body = resp.json()
    return body["access_token"], body["organization_id"]


async def test_cannot_read_another_orgs_financial_record(client):
    token_a, _ = await _register_and_login(client, "Org A")
    token_b, _ = await _register_and_login(client, "Org B")

    create_resp = await client.post(
        "/api/v1/finance/records",
        json={"category": "revenue", "amount": 1000, "record_date": "2026-01-01"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert create_resp.status_code == 201
    record_id = create_resp.json()["id"]

    org_a_list = await client.get("/api/v1/finance/records", headers={"Authorization": f"Bearer {token_a}"})
    assert any(r["id"] == record_id for r in org_a_list.json())

    org_b_list = await client.get("/api/v1/finance/records", headers={"Authorization": f"Bearer {token_b}"})
    assert all(r["id"] != record_id for r in org_b_list.json())


async def test_cannot_read_another_orgs_executive_overview_totals(client):
    token_a, _ = await _register_and_login(client, "Org C")
    token_b, _ = await _register_and_login(client, "Org D")

    await client.post(
        "/api/v1/finance/records",
        json={"category": "revenue", "amount": 99999, "record_date": "2026-01-01"},
        headers={"Authorization": f"Bearer {token_a}"},
    )

    overview_b = await client.get(
        "/api/v1/executive/overview", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert overview_b.json()["total_revenue"] == 0


async def test_cannot_fetch_another_orgs_document_by_id(client):
    token_a, _ = await _register_and_login(client, "Org E")
    token_b, _ = await _register_and_login(client, "Org F")

    collection_resp = await client.post(
        "/api/v1/knowledge/collections",
        json={"name": "General"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert collection_resp.status_code == 201

    files = {"file": ("note.txt", b"hello world", "text/plain")}
    upload_resp = await client.post(
        "/api/v1/knowledge/documents",
        files=files,
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert upload_resp.status_code == 201
    document_id = upload_resp.json()["id"]

    forbidden = await client.get(
        f"/api/v1/knowledge/documents/{document_id}", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert forbidden.status_code == 404
