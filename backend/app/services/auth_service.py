"""Authentication business logic.

Refresh-token model:
- Access tokens are stateless (15 min): verified by signature only, so
  every API request costs zero DB/Redis lookups.
- Refresh tokens (7 days) are stateful: their ``jti`` lives in Redis
  with a TTL. Rotation on every use — the old jti is deleted, a new
  pair is issued. A stolen-and-replayed refresh token therefore fails,
  and logout/compromise can revoke sessions server-side.

That asymmetry is deliberate: statelessness where volume is high,
revocability where risk is high.
"""

from datetime import timedelta

from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository

logger = get_logger(__name__)

_REFRESH_KEY = "auth:refresh:{jti}"


class AuthError(Exception):
    """Domain-level auth failure; the API layer maps it to 401/409."""

    def __init__(self, message: str, *, conflict: bool = False) -> None:
        super().__init__(message)
        self.conflict = conflict


class AuthService:
    """Register, authenticate, and manage token lifecycles."""

    def __init__(self, users: UserRepository, redis: Redis) -> None:
        self._users = users
        self._redis = redis

    async def register(self, email: str, password: str, full_name: str) -> User:
        existing = await self._users.get_by_email(email)
        if existing is not None:
            raise AuthError("Email already registered", conflict=True)
        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole.USER,
        )
        created = await self._users.create(user)
        logger.info("user_registered", user_id=str(created.id))
        return created

    async def login(self, email: str, password: str) -> tuple[str, str]:
        user = await self._users.get_by_email(email)
        # Same error for unknown email and wrong password: no user enumeration.
        if user is None or not verify_password(password, user.hashed_password):
            logger.warning("login_failed", email_domain=email.split("@")[-1])
            raise AuthError("Invalid email or password")
        if not user.is_active:
            raise AuthError("Account is disabled")
        return await self._issue_token_pair(user)

    async def refresh(self, refresh_token: str) -> tuple[str, str]:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
        except TokenError as exc:
            raise AuthError(str(exc)) from exc

        jti, user_id = payload["jti"], payload["sub"]
        key = _REFRESH_KEY.format(jti=jti)
        stored = await self._redis.get(key)
        if stored is None or stored != user_id:
            # Revoked, already-rotated, or forged. Replay attempt → log it.
            logger.warning("refresh_token_replay_or_revoked", user_id=user_id)
            raise AuthError("Refresh token is no longer valid")

        user = await self._users.get_by_id_str(user_id)
        if user is None or not user.is_active:
            raise AuthError("Account is disabled")

        await self._redis.delete(key)  # rotation: single-use refresh tokens
        return await self._issue_token_pair(user)

    async def logout(self, refresh_token: str) -> None:
        """Revoke a refresh token; access token simply expires (≤15 min)."""
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
        except TokenError:
            return  # already invalid — logout is idempotent
        await self._redis.delete(_REFRESH_KEY.format(jti=payload["jti"]))

    async def _issue_token_pair(self, user: User) -> tuple[str, str]:
        settings = get_settings()
        access = create_access_token(str(user.id), user.role.value)
        refresh = create_refresh_token(str(user.id))
        payload = decode_token(refresh, expected_type="refresh")
        await self._redis.set(
            _REFRESH_KEY.format(jti=payload["jti"]),
            str(user.id),
            ex=timedelta(days=settings.refresh_token_expire_days),
        )
        return access, refresh
