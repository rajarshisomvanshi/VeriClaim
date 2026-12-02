"""Shared FastAPI dependencies."""

from __future__ import annotations

import logging
import secrets
from typing import Annotated

from fastapi import Depends, Header

from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError, UnauthorizedError
from app.services.verification_service import VerificationService

logger = logging.getLogger(__name__)

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_verification_service(settings: SettingsDep) -> VerificationService:
    return VerificationService(settings)


def require_logs_access(
    settings: SettingsDep,
    x_logs_token: Annotated[str | None, Header(description="Required when LOGS_API_TOKEN is configured.")] = None,
) -> None:
    if not settings.logs_api_enabled:
        raise NotFoundError("Not Found")
    if settings.logs_api_token and not (x_logs_token and secrets.compare_digest(x_logs_token, settings.logs_api_token)):
        logger.warning("Rejected /logs access: missing or invalid X-Logs-Token")
        raise UnauthorizedError("Missing or invalid X-Logs-Token header.")


VerificationServiceDep = Annotated[VerificationService, Depends(get_verification_service)]
