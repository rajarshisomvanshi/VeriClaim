"""POST /verify — accepts JSON or multipart (file upload)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request
from pydantic import ValidationError

from app.api.deps import VerificationServiceDep
from app.core.exceptions import InvalidInputError, UnsupportedMediaTypeError
from app.schemas.system import ErrorResponse
from app.schemas.verification import VerifyRequest, VerifyResponse
from app.services.verification_service import DEFAULT_DOCUMENT_NAME, VerificationInput, VerificationService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["verification"])

# One endpoint serves two content types, so the request body is documented manually.
_OPENAPI_REQUEST_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {"schema": {"$ref": "#/components/schemas/VerifyRequest"}},
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["answer"],
                    "properties": {
                        "answer": {"type": "string", "description": "AI-generated answer."},
                        "file": {"type": "string", "format": "binary", "description": ".txt or .pdf reference document."},
                        "document": {"type": "string", "description": "Reference text (used when no file is sent)."},
                        "document_name": {"type": "string"},
                        "required_facts": {
                            "type": "string",
                            "description": "Optional newline-separated facts the answer should mention.",
                        },
                    },
                }
            },
        },
    }
}


async def _from_multipart(request: Request, service: VerificationService) -> VerificationInput:
    form = await request.form()
    answer = str(form.get("answer") or "")
    facts = str(form.get("required_facts") or "").splitlines()
    upload = form.get("file")
    logger.info("Verify request (multipart): file=%s, answer=%d chars", getattr(upload, "filename", None) or "none", len(answer))
    if upload is not None and not isinstance(upload, str) and upload.filename:
        content = await upload.read(service.settings.max_upload_bytes + 1)
        document = service.document_from_upload(upload.filename, content)
        return VerificationInput(document, answer, upload.filename, facts)
    return VerificationInput(
        str(form.get("document") or ""), answer, str(form.get("document_name") or DEFAULT_DOCUMENT_NAME), facts
    )


async def _from_json(request: Request) -> VerificationInput:
    try:
        payload = VerifyRequest.model_validate_json(await request.body())
    except ValidationError as exc:
        raise InvalidInputError("Invalid request.", detail=exc.errors(include_url=False, include_context=False)) from exc
    name = payload.document_name or DEFAULT_DOCUMENT_NAME
    logger.info("Verify request (json): document=%r %d chars, answer=%d chars", name, len(payload.document), len(payload.answer))
    return VerificationInput(payload.document, payload.answer, name, payload.required_facts)


@router.post(
    "/verify",
    response_model=VerifyResponse,
    openapi_extra=_OPENAPI_REQUEST_BODY,
    responses={code: {"model": ErrorResponse} for code in (400, 413, 415, 422)},
    summary="Verify an AI answer against a reference document (JSON or multipart upload)",
)
async def verify(request: Request, service: VerificationServiceDep) -> VerifyResponse:
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("multipart/form-data"):
        data = await _from_multipart(request, service)
    elif content_type.startswith("application/json"):
        data = await _from_json(request)
    else:
        raise UnsupportedMediaTypeError("Send application/json or multipart/form-data.")
    return service.verify(data)
