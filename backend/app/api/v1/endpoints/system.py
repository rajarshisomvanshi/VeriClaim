"""Health and public configuration endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import SettingsDep
from app.schemas.system import HealthResponse, PublicConfig
from app.services.document_parser import ALLOWED_EXTENSIONS

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse, summary="Application health and version")
def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(status="ok", app_name=settings.app_name, version=settings.app_version, environment=settings.app_env)


@router.get("/config", response_model=PublicConfig, summary="Safe, non-sensitive frontend configuration")
def public_config(settings: SettingsDep) -> PublicConfig:
    return PublicConfig(
        app_name=settings.app_name,
        version=settings.app_version,
        max_upload_size_mb=settings.max_upload_size_mb,
        max_document_characters=settings.max_document_characters,
        max_answer_characters=settings.max_answer_characters,
        accepted_file_types=list(ALLOWED_EXTENSIONS),
    )
