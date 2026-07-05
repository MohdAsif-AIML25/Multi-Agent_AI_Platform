"""In-memory fakes for unit tests (no Postgres/Redis required)."""

import uuid
from datetime import datetime, timezone
from typing import Any

from app.models.user import User


class FakeUserRepository:
    """Dict-backed stand-in for UserRepository."""

    def __init__(self) -> None:
        self._by_id: dict[uuid.UUID, User] = {}

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self._by_id.get(user_id)

    async def get_by_id_str(self, user_id: str) -> User | None:
        try:
            return await self.get_by_id(uuid.UUID(user_id))
        except ValueError:
            return None

    async def get_by_email(self, email: str) -> User | None:
        for user in self._by_id.values():
            if user.email == email.lower():
                return user
        return None

    async def create(self, user: User) -> User:
        # Simulate server defaults that Postgres would fill in.
        user.id = uuid.uuid4()
        user.email = user.email.lower()
        user.created_at = datetime.now(timezone.utc)
        user.updated_at = user.created_at
        if user.is_active is None:
            user.is_active = True
        self._by_id[user.id] = user
        return user

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[User]:
        return list(self._by_id.values())[offset : offset + limit]


class FakeRedis:
    """Minimal async Redis fake covering get/set/delete/ping."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self._store.get(key)

    async def set(self, key: str, value: str, ex: Any = None) -> None:
        self._store[key] = value

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def ping(self) -> bool:
        return True
