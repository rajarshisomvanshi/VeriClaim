"""HTTP middleware: request-id correlation and access logging."""

from __future__ import annotations

import logging
import re
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings
from app.core.logging_config import request_id_var

logger = logging.getLogger("vericlaim.http")

REQUEST_ID_HEADER = "X-Request-ID"
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9_.-]{1,64}")
_QUIET_PATH_SUFFIXES = ("/health", "/logs")  # polled endpoints are logged at DEBUG only


def register_middleware(app: FastAPI, settings: Settings) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=[REQUEST_ID_HEADER],
    )

    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        """Assign a request id, log the request, its outcome and how long it took."""
        supplied = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = supplied if _VALID_REQUEST_ID.fullmatch(supplied) else uuid.uuid4().hex[:12]
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        quiet = request.url.path.endswith(_QUIET_PATH_SUFFIXES)
        logger.log(
            logging.DEBUG if quiet else logging.INFO,
            "--> %s %s (client=%s, content-type=%s, content-length=%s)",
            request.method,
            request.url.path,
            request.client.host if request.client else "?",
            request.headers.get("content-type", "-"),
            request.headers.get("content-length", "-"),
        )
        try:
            response = await call_next(request)
            elapsed = (time.perf_counter() - started) * 1000
            level = logging.WARNING if response.status_code >= 400 else (logging.DEBUG if quiet else logging.INFO)
            logger.log(level, "<-- %s %s %d in %.1f ms", request.method, request.url.path, response.status_code, elapsed)
            response.headers[REQUEST_ID_HEADER] = request_id
            return response
        except Exception:
            logger.exception(
                "<-- %s %s crashed after %.1f ms", request.method, request.url.path, (time.perf_counter() - started) * 1000
            )
            raise
        finally:
            request_id_var.reset(token)
