"""Logs API models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    id: int = Field(..., description="Monotonic id; pass as after_id to fetch only newer entries.")
    timestamp: str
    level: str
    logger: str
    request_id: str = Field(..., description="Matches the X-Request-ID response header of the originating request.")
    message: str
    context: dict | None = None
    exception: str | None = None


class LogsResponse(BaseModel):
    buffer_size: int
    buffered: int
    returned: int
    entries: list[LogEntry]
