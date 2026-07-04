"""Health and readiness endpoints.

- ``/health/live``  — liveness: process is up (K8s livenessProbe).
- ``/health/ready`` — readiness: dependencies reachable (K8s readinessProbe).

Liveness must NOT check dependencies: if Postgres blips, we want K8s to
stop routing traffic (readiness fails) — not restart healthy pods.
"""

from typing import Any

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app import __version__
from app.cache.redis import get_redis
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.session import get_db_session

logger = get_logger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


class LivenessResponse(BaseModel):
    status: str
    version: str
    environment: str


class DependencyStatus(BaseModel):
    database: str
    redis: str


class ReadinessResponse(BaseModel):
    status: str
    dependencies: DependencyStatus


@router.get("/live", response_model=LivenessResponse)
async def liveness(
    settings: Settings = Depends(get_settings),
) -> LivenessResponse:
    """Liveness probe: returns 200 if the process is running."""
    return LivenessResponse(
        status="ok",
        version=__version__,
        environment=settings.environment.value,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness(
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> ReadinessResponse:
    """Readiness probe: verifies PostgreSQL and Redis are reachable."""
    checks: dict[str, Any] = {"database": "ok", "redis": "ok"}

    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        logger.exception("readiness_database_check_failed")
        checks["database"] = "unavailable"

    try:
        await get_redis().ping()
    except Exception:
        logger.exception("readiness_redis_check_failed")
        checks["redis"] = "unavailable"

    healthy = all(v == "ok" for v in checks.values())
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ok" if healthy else "degraded",
        dependencies=DependencyStatus(**checks),
    )
