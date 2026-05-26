import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.security import create_access_token


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_token_creation():
    token = create_access_token({"sub": "u1", "role": "parent", "org_id": "o1"})
    assert isinstance(token, str)
    assert len(token) > 20


@pytest.mark.asyncio
async def test_invalid_token(client):
    resp = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid token"


@pytest.mark.asyncio
async def test_all_endpoints_exist(client):
    endpoints = [
        ("GET", "/health"),
        ("POST", "/api/v1/auth/register"),
        ("POST", "/api/v1/auth/login"),
        ("GET", "/api/v1/auth/me"),
        ("GET", "/api/v1/students"),
        ("POST", "/api/v1/students"),
        ("GET", "/api/v1/buses"),
        ("POST", "/api/v1/buses"),
        ("GET", "/api/v1/routes"),
        ("POST", "/api/v1/routes"),
        ("GET", "/api/v1/trips"),
        ("POST", "/api/v1/trips/start"),
        ("GET", "/api/v1/ws/connections/test"),
    ]
    for method, path in endpoints:
        resp = await client.request(method, path)
        assert resp.status_code != 404, f"Endpoint {method} {path} returned 404"
