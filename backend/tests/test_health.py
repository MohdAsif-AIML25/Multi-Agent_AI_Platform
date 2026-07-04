"""Health endpoint tests."""

from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app import __version__


class TestLiveness:
    async def test_returns_200_with_version(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/health/live")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["version"] == __version__

    async def test_includes_request_id_header(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/health/live")
        assert response.headers.get("x-request-id")

    async def test_propagates_upstream_request_id(self, client: AsyncClient) -> None:
        response = await client.get(
            "/api/v1/health/live", headers={"X-Request-ID": "trace-123"}
        )
        assert response.headers["x-request-id"] == "trace-123"


class TestReadiness:
    async def test_ready_when_dependencies_ok(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/health/ready")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["dependencies"] == {"database": "ok", "redis": "ok"}

    async def test_503_when_redis_down(
        self, app, client: AsyncClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.api.v1 import health as health_module

        broken = health_module.get_redis()
        broken.ping = AsyncMock(side_effect=ConnectionError("redis down"))
        response = await client.get("/api/v1/health/ready")
        assert response.status_code == 503
        assert response.json()["dependencies"]["redis"] == "unavailable"
