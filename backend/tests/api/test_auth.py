import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    username = f"user_{uuid.uuid4().hex[:8]}"

    resp = await client.post("/api/v1/auth/register", json={
        "email": email, "username": username, "password": "password123"
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == email


@pytest.mark.asyncio
async def test_duplicate_email_rejected(client: AsyncClient):
    email = f"dup_{uuid.uuid4().hex[:8]}@example.com"
    payload = {"email": email, "username": f"u_{uuid.uuid4().hex[:6]}", "password": "password123"}
    await client.post("/api/v1/auth/register", json=payload)
    resp = await client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_me_returns_user(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/auth/me")
    assert resp.status_code == 200
    assert "email" in resp.json()


@pytest.mark.asyncio
async def test_create_api_key(auth_client: AsyncClient):
    resp = await auth_client.post("/api/v1/auth/api-keys", json={"name": "test-key", "scopes": ["read"]})
    assert resp.status_code == 201
    data = resp.json()
    assert data["raw_key"].startswith("oae_")
    assert data["key_prefix"] in data["raw_key"]
