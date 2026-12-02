"""Application factory and ASGI entrypoint."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging
from app.core.middleware import register_middleware

logger = logging.getLogger("vericlaim")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.log_buffer_size, settings.log_buffer_level)
    logger.info(
        "Starting %s v%s (env=%s, api_prefix=%s, log_level=%s, log_buffer=%d, logs_api=%s%s)",
        settings.app_name,
        settings.app_version,
        settings.app_env,
        settings.api_prefix,
        settings.log_level,
        settings.log_buffer_size,
        "enabled" if settings.logs_api_enabled else "disabled",
        ", token-protected" if settings.logs_api_token else "",
    )

    app = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description="Deterministic, explainable verification of AI answers against a reference document.",
        docs_url=f"{settings.api_prefix}/docs",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        redoc_url=None,
    )
    register_middleware(app, settings)
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()


def run() -> None:
    """Console entrypoint: `python -m app.main` (host/port/log level from the environment)."""
    import uvicorn

    settings = get_settings()
    uvicorn.run("app.main:app", host=settings.backend_host, port=settings.backend_port, log_level=settings.log_level.lower())


if __name__ == "__main__":
    run()
