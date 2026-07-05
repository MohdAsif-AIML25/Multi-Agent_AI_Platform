"""API v1 aggregate router.

Every feature router (tasks, agents, auth, ...) registers here so
``main.py`` mounts exactly one router per API version. Versioning at
the router level lets us ship /api/v2 later without breaking clients.
"""

from fastapi import APIRouter

from app.api.v1 import auth, health, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
