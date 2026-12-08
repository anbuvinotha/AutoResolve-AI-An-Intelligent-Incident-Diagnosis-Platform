"""FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from autoresolve import __version__
from autoresolve.api.container import build_container
from autoresolve.api.errors import register_exception_handlers
from autoresolve.api.middleware import ObservabilityMiddleware
from autoresolve.api.routes import auth, feedback, health, incidents, metrics, mlflow_admin
from autoresolve.core.config import Settings, get_settings
from autoresolve.core.logging import configure_logging, get_logger


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application instance."""

    settings = settings or get_settings()
    configure_logging(settings.log_level)
    logger = get_logger(__name__)
    container = build_container(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.container = container
        await container.startup()
        logger.info(
            "app_started",
            version=__version__,
            env=settings.app_env,
            phase="mlflow",
        )
        try:
            yield
        finally:
            await container.shutdown()
            logger.info("app_stopped")

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs" if settings.app_debug or settings.app_env in {"local", "test"} else None,
        redoc_url="/redoc" if settings.app_debug or settings.app_env in {"local", "test"} else None,
    )
    app.state.container = container

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ObservabilityMiddleware, metrics_enabled=settings.metrics_enabled)
    register_exception_handlers(app)

    # Health + metrics intentionally outside /api/v1 for probe / scrape compatibility.
    app.include_router(health.router)
    if settings.metrics_enabled:
        app.include_router(metrics.router)
    app.include_router(auth.auth_router, prefix=settings.api_prefix)
    app.include_router(auth.admin_router, prefix=settings.api_prefix)
    app.include_router(mlflow_admin.router, prefix=settings.api_prefix)
    app.include_router(incidents.router, prefix=settings.api_prefix)
    app.include_router(feedback.router, prefix=settings.api_prefix)

    return app


app = create_app()


def run() -> None:
    """Console script entry for local process startup."""

    settings = get_settings()
    host = "0.0.0.0"
    uvicorn.run(
        "autoresolve.api.main:app",
        host=host,
        port=8000,
        reload=settings.app_env == "local",
    )


if __name__ == "__main__":
    run()
