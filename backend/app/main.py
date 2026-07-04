"""FastAPI application factory.

The factory pattern (``create_app()``) instead of a module-level app:
- Tests can build isolated app instances with overridden dependencies.
- Startup/shutdown of shared resources is explicit via ``lifespan``.
- No import-time side effects (imports never open DB connections).
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.v1.router import api_router
from app.cache.redis import close_redis, get_redis
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import dispose_engine, get_engine
from app.middleware import RequestContextMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Create shared resources at startup, release them at shutdown."""
    logger = get_logger(__name__)
    settings = get_settings()
    logger.info(
        "application_starting",
        version=__version__,
        environment=settings.environment.value,
    )
    get_engine()  # eager init so pool problems surface at boot, not first request
    get_redis()
    yield
    await dispose_engine()
    await close_redis()
    logger.info("application_stopped")


def create_app() -> FastAPI:
    """Build and return a configured FastAPI application."""
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        lifespan=lifespan,
        # Hide interactive docs in production; the OpenAPI spec is an
        # attack-surface map we don't hand to the public internet.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[] if settings.is_production else ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
