import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


def make_token():
    from app.core.security import create_access_token
    return create_access_token({"sub": "00000000-0000-0000-0000-000000000001", "role": "school_admin", "org_id": "00000000-0000-0000-0000-000000000002"})


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_auth_no_token(client):
    resp = await client.get("/api/v1/students")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_register_validation(client):
    resp = await client.post("/api/v1/auth/register", json={"phone": "", "password": "x"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_me_no_token(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 403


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


@pytest.mark.asyncio
async def test_db_endpoints_not_404(client):
    token = make_token()
    headers = {"Authorization": f"Bearer {token}"}
    db_endpoints = [
        ("GET", "/api/v1/students", headers),
        ("GET", "/api/v1/buses", headers),
        ("GET", "/api/v1/routes", headers),
        ("GET", "/api/v1/trips", headers),
    ]
    for method, path, req_headers in db_endpoints:
        resp = await client.request(method, path, headers=req_headers)
        # DB may not be available, but endpoint should not be 404
        assert resp.status_code != 404, f"{method} {path} returned 404"
