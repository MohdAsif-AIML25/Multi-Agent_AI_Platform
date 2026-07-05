"""Password hashing and JWT creation/verification.

Decisions:
- ``bcrypt`` directly (not passlib): passlib is unmaintained and breaks
  with bcrypt>=4.1. bcrypt's work factor makes offline cracking of a
  leaked DB expensive.
- ``PyJWT`` (not python-jose): smaller surface, actively maintained,
  jose has had CVEs in its crypto backends.
- Access tokens are stateless (verified by signature only — no DB/Redis
  hit per request). Refresh tokens carry a ``jti`` that must exist in
  Redis, making them individually revocable and rotatable.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import bcrypt
import jwt

from app.core.config import get_settings

ALGORITHM = "HS256"

TokenType = Literal["access", "refresh"]


class TokenError(Exception):
    """Raised when a JWT is invalid, expired, or of the wrong type."""


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt (salt embedded in hash)."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Constant-time comparison of a plaintext password against a hash."""
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False  # malformed hash in DB — treat as auth failure, don't 500


def _create_token(
    subject: str,
    token_type: TokenType,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta,
        **(extra_claims or {}),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def create_access_token(user_id: str, role: str) -> str:
    """Short-lived stateless token; carries the role claim for RBAC."""
    settings = get_settings()
    return _create_token(
        subject=user_id,
        token_type="access",
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        extra_claims={"role": role},
    )


def create_refresh_token(user_id: str) -> str:
    """Long-lived token; its jti is stored server-side so it can be revoked."""
    settings = get_settings()
    return _create_token(
        subject=user_id,
        token_type="refresh",
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
    )


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    """Decode and validate a JWT; enforce the token-type claim.

    Raises:
        TokenError: signature invalid, expired, or wrong token type.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError("Invalid token") from exc

    if payload.get("type") != expected_type:
        # Prevents a refresh token being replayed as an access token.
        raise TokenError(f"Expected {expected_type} token")
    return payload
