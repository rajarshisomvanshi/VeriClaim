"""System, configuration and error models."""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str


class PublicConfig(BaseModel):
    app_name: str
    version: str
    max_upload_size_mb: int
    max_document_characters: int
    max_answer_characters: int
    accepted_file_types: list[str]


class ErrorResponse(BaseModel):
    error: str
    detail: str | list | dict | None = None
