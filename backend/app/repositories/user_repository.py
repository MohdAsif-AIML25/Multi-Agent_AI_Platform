"""User repository.

Repository pattern: services never touch SQLAlchemy directly. Benefits
we actually use — services are unit-testable against an in-memory fake,
and query changes (indexes, soft deletes) stay in one file.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """Persistence operations for ``User``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_id_str(self, user_id: str) -> User | None:
        """Lookup from a JWT ``sub`` claim; None for malformed IDs."""
        try:
            return await self.get_by_id(uuid.UUID(user_id))
        except ValueError:
            return None

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(
            select(User).where(User.email == email.lower())
        )
        return result.scalar_one_or_none()

    async def create(self, user: User) -> User:
        user.email = user.email.lower()  # emails are case-insensitive identifiers
        self._session.add(user)
        await self._session.flush()  # populate server defaults (id, created_at)
        await self._session.refresh(user)
        return user

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[User]:
        result = await self._session.execute(
            select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars())
