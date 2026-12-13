import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_logout_revokes_only_current_session():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost") as client:
        credentials = {"email": "admin@example.com", "password": "admin123"}
        first = (await client.post("/auth/login", json=credentials)).json()["access_token"]
        second = (await client.post("/auth/login", json=credentials)).json()["access_token"]
        assert first != second
        headers = {"Authorization": f"Bearer {first}"}
        assert (await client.get("/users/me", headers=headers)).status_code == 200
        assert (await client.post("/auth/logout", headers=headers)).status_code == 200
        assert (await client.get("/users/me", headers=headers)).status_code == 401
        assert (await client.get("/products/", headers=headers)).status_code == 401
        assert (await client.get("/users/me", headers={
            "Authorization": f"Bearer {second}"
        })).status_code == 200


@pytest.mark.asyncio
async def test_logout_requires_valid_token():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost") as client:
        assert (await client.post("/auth/logout")).status_code == 401
        assert (await client.post("/auth/logout", headers={
            "Authorization": "Bearer invalid"
        })).status_code == 401
