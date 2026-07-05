"""User management endpoints (admin only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_user_repository, require_roles
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
async def list_users(
    _admin: Annotated[User, Depends(require_roles(UserRole.ADMIN))],
    users: Annotated[UserRepository, Depends(get_user_repository)],
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[User]:
    """List registered users. Requires the ``admin`` role."""
    return await users.list_all(limit=limit, offset=offset)
