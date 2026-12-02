"""Logging configuration: console output plus an in-memory ring buffer readable via the API."""

from __future__ import annotations

import contextvars
import logging
import threading
from collections import deque
from datetime import UTC, datetime
from itertools import count

# Correlates every log line with the HTTP request that produced it.
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class RingBufferHandler(logging.Handler):
    """Keeps the most recent N log records in memory (lost on restart; not persisted)."""

    def __init__(self, capacity: int) -> None:
        super().__init__()
        self._records: deque[dict] = deque(maxlen=capacity)
        self._lock_buffer = threading.Lock()
        self._ids = count(1)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            entry = {
                "id": next(self._ids),
                "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "request_id": getattr(record, "request_id", "-"),
                "message": record.getMessage(),
                "context": getattr(record, "context", None),
            }
            if record.exc_info:
                entry["exception"] = logging.Formatter().formatException(record.exc_info)
            with self._lock_buffer:
                self._records.append(entry)
        except Exception:  # never let logging break a request
            self.handleError(record)

    def query(
        self,
        *,
        min_level: int = 0,
        request_id: str | None = None,
        logger_prefix: str | None = None,
        after_id: int = 0,
        limit: int = 200,
    ) -> list[dict]:
        with self._lock_buffer:
            records = list(self._records)
        selected = [
            r
            for r in records
            if logging.getLevelName(r["level"]) >= min_level
            and r["id"] > after_id
            and (request_id is None or r["request_id"] == request_id)
            and (logger_prefix is None or r["logger"].startswith(logger_prefix))
        ]
        return selected[-limit:]

    def clear(self) -> int:
        with self._lock_buffer:
            size = len(self._records)
            self._records.clear()
        return size

    @property
    def capacity(self) -> int:
        return self._records.maxlen or 0

    def __len__(self) -> int:
        return len(self._records)


_buffer: RingBufferHandler | None = None


class OwnDebugFilter(logging.Filter):
    """DEBUG records only from VeriClaim's own loggers; third-party libraries need INFO or higher."""

    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno >= logging.INFO or record.name.startswith(("app.", "vericlaim"))


def configure_logging(level: str, buffer_size: int, buffer_level: str = "DEBUG") -> RingBufferHandler:
    """Console logs at `level`; the API buffer keeps `buffer_level` and above. Idempotent."""
    global _buffer
    root = logging.getLogger()
    root.setLevel(min(logging.getLevelName(level), logging.getLevelName(buffer_level)))
    if _buffer is None:
        console = logging.StreamHandler()
        console.setLevel(level)
        console.addFilter(OwnDebugFilter())
        console.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s [%(request_id)s] %(name)s: %(message)s"))
        console.addFilter(RequestIdFilter())
        _buffer = RingBufferHandler(buffer_size)
        _buffer.setLevel(buffer_level)
        _buffer.addFilter(RequestIdFilter())
        _buffer.addFilter(OwnDebugFilter())
        root.addHandler(console)
        root.addHandler(_buffer)
    return _buffer


def get_log_buffer() -> RingBufferHandler:
    if _buffer is None:
        raise RuntimeError("Logging has not been configured")
    return _buffer
