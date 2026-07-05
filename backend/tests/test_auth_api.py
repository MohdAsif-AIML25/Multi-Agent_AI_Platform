"""Auth API tests: full register → login → me → refresh → logout flow."""

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.deps import get_auth_service, get_user_repository
from app.main import create_app
from app.models.user import UserRole
from app.services.auth_service import AuthService
from tests.fakes import FakeRedis, FakeUserRepository

REGISTER = {"email": "asif@example.com", "password": "str0ng-pass", "full_name": "Asif"}


@pytest.fixture
def repo() -> FakeUserRepository:
    return FakeUserRepository()


@pytest.fixture
def auth_app(repo: FakeUserRepository):
    application = create_app()
    fake_redis = FakeRedis()
    application.dependency_overrides[get_user_repository] = lambda: repo
    application.dependency_overrides[get_auth_service] = lambda: AuthService(
        users=repo, redis=fake_redis
    )
    return application


@pytest.fixture
async def client(auth_app) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=auth_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestRegister:
    async def test_register_creates_user(self, client: AsyncClient) -> None:
        r = await client.post("/api/v1/auth/register", json=REGISTER)
        assert r.status_code == 201
        body = r.json()
        assert body["email"] == "asif@example.com"
        assert body["role"] == "user"
        assert "hashed_password" not in body  # contract: never leak hashes

    async def test_duplicate_email_conflict(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        r = await client.post("/api/v1/auth/register", json=REGISTER)
        assert r.status_code == 409

    async def test_short_password_rejected(self, client: AsyncClient) -> None:
        r = await client.post(
            "/api/v1/auth/register", json={**REGISTER, "password": "short"}
        )
        assert r.status_code == 422


class TestLoginAndMe:
    async def test_login_returns_token_pair(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        r = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["access_token"] and body["refresh_token"]

    async def test_wrong_password_401(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        r = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": "wrong-password"},
        )
        assert r.status_code == 401

    async def test_me_with_token(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        token = login.json()["access_token"]
        r = await client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 200
        assert r.json()["email"] == REGISTER["email"]

    async def test_me_without_token_401(self, client: AsyncClient) -> None:
        r = await client.get("/api/v1/auth/me")
        assert r.status_code == 401


class TestRefreshRotation:
    async def test_refresh_rotates_and_old_token_dies(
        self, client: AsyncClient
    ) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        old_refresh = login.json()["refresh_token"]

        first = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
        )
        assert first.status_code == 200
        assert first.json()["refresh_token"] != old_refresh

        # Replaying the consumed token must fail — rotation is single-use.
        replay = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
        )
        assert replay.status_code == 401

    async def test_access_token_rejected_as_refresh(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        access = login.json()["access_token"]
        r = await client.post("/api/v1/auth/refresh", json={"refresh_token": access})
        assert r.status_code == 401

    async def test_logout_revokes_refresh(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        refresh = login.json()["refresh_token"]
        r = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh})
        assert r.status_code == 204
        r = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
        assert r.status_code == 401


class TestRBAC:
    async def test_plain_user_forbidden_from_admin_route(
        self, client: AsyncClient
    ) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        token = login.json()["access_token"]
        r = await client.get(
            "/api/v1/users", headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 403

    async def test_admin_can_list_users(
        self, client: AsyncClient, repo: FakeUserRepository
    ) -> None:
        await client.post("/api/v1/auth/register", json=REGISTER)
        user = await repo.get_by_email(REGISTER["email"])
        user.role = UserRole.ADMIN  # promote directly in the fake store

        login = await client.post(
            "/api/v1/auth/login",
            json={"email": REGISTER["email"], "password": REGISTER["password"]},
        )
        token = login.json()["access_token"]
        r = await client.get(
            "/api/v1/users", headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 200
        assert len(r.json()) == 1
