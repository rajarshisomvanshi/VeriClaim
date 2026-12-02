"""Typed, environment-driven application settings."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Look for a .env next to the backend and at the repository root (local dev).
_BACKEND_DIR = Path(__file__).resolve().parents[2]  # backend/
_ENV_FILES = (_BACKEND_DIR.parent / ".env", _BACKEND_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILES, env_file_encoding="utf-8", extra="ignore", case_sensitive=False)

    app_name: str = "VeriClaim"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_version: str = "1.0.0"

    backend_host: str = "0.0.0.0"
    backend_port: int = Field(default=8000, ge=1, le=65535)

    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173"

    max_upload_size_mb: int = Field(default=10, gt=0, le=100, description="Whole megabytes (also used by nginx).")
    max_document_characters: int = Field(default=100_000, gt=0)
    max_answer_characters: int = Field(default=20_000, gt=0)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_buffer_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "DEBUG"
    log_buffer_size: int = Field(default=2000, ge=100, le=100_000)
    logs_api_enabled: bool = True
    # Optional shared token; when set, GET /logs requires header "X-Logs-Token".
    logs_api_token: str | None = None

    @field_validator("logs_api_token", mode="before")
    @classmethod
    def _empty_token_is_none(cls, value: str | None) -> str | None:
        return value or None

    @field_validator("log_level", "log_buffer_level", mode="before")
    @classmethod
    def _upper_log_level(cls, value: str) -> str:
        return str(value).upper()

    @field_validator("api_prefix")
    @classmethod
    def _validate_prefix(cls, value: str) -> str:
        if not value.startswith("/") or value.endswith("/"):
            raise ValueError("API_PREFIX must start with '/' and must not end with '/' (e.g. /api/v1)")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_size_mb * 1024 * 1024)


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:  # fail fast with a readable message
        lines = [f"  - {'.'.join(map(str, e['loc'])).upper()}: {e['msg']}" for e in exc.errors()]
        sys.stderr.write("Invalid VeriClaim configuration:\n" + "\n".join(lines) + "\n")
        raise SystemExit(1) from exc
