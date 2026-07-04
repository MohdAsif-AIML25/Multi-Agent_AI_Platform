"""Shared pytest fixtures.

Unit tests never touch real Postgres/Redis: the readiness dependencies
are overridden with fakes. Integration tests (later stage) will use
testcontainers against real services.
"""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.cache import redis as redis_module
from app.db.session import get_db_session
from app.main import create_app


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch):
    """App instance with DB and Redis dependencies faked out."""
    application = create_app()

    async def fake_db_session() -> AsyncGenerator[MagicMock, None]:
        session = MagicMock()
        session.execute = AsyncMock(return_value=None)
        yield session

    application.dependency_overrides[get_db_session] = fake_db_session

    fake_redis = MagicMock()
    fake_redis.ping = AsyncMock(return_value=True)
    monkeypatch.setattr(redis_module, "get_redis", lambda: fake_redis)
    # health.py imported get_redis by name — patch there too.
    from app.api.v1 import health as health_module

    monkeypatch.setattr(health_module, "get_redis", lambda: fake_redis)
    return application


@pytest.fixture
async def client(app) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client bound to the test app (no network, no lifespan)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
