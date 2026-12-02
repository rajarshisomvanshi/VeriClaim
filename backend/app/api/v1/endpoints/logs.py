"""Operational logs API (in-memory buffer). Not used by the frontend."""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import require_logs_access
from app.core.logging_config import get_log_buffer
from app.schemas.logs import LogsResponse
from app.schemas.system import ErrorResponse

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/logs", tags=["operations"], dependencies=[Depends(require_logs_access)], responses={401: {"model": ErrorResponse}}
)


@router.get("", response_model=LogsResponse, summary="Read recent backend logs (newest last)")
def read_logs(
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Query("DEBUG", description="Minimum level to return."),
    limit: int = Query(200, ge=1, le=5000, description="Maximum entries (most recent)."),
    request_id: str | None = Query(None, max_length=64, description="Only entries for this request (see X-Request-ID)."),
    logger_name: str | None = Query(
        None, alias="logger", max_length=100, description="Logger name prefix, e.g. app.engine.verifier"
    ),
    after_id: int = Query(0, ge=0, description="Only entries with id greater than this (incremental polling)."),
) -> LogsResponse:
    buffer = get_log_buffer()
    entries = buffer.query(
        min_level=logging.getLevelName(level), request_id=request_id, logger_prefix=logger_name, after_id=after_id, limit=limit
    )
    return LogsResponse(buffer_size=buffer.capacity, buffered=len(buffer), returned=len(entries), entries=entries)


@router.delete("", summary="Clear the in-memory log buffer")
def clear_logs() -> dict[str, int]:
    cleared = get_log_buffer().clear()
    logger.info("Log buffer cleared via API (%d entries removed)", cleared)
    return {"cleared": cleared}
