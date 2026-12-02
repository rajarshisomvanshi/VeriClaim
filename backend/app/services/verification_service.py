"""Use-case layer for verification: input validation and orchestration of the engine."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.core.config import Settings
from app.core.exceptions import InvalidInputError, PayloadTooLargeError
from app.engine.verifier import verify_answer
from app.schemas.verification import VerifyResponse
from app.services.document_parser import extract_text

logger = logging.getLogger(__name__)
DEFAULT_DOCUMENT_NAME = "pasted-text"


@dataclass
class VerificationInput:
    document: str
    answer: str
    document_name: str = DEFAULT_DOCUMENT_NAME
    required_facts: list[str] = field(default_factory=list)


class VerificationService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def document_from_upload(self, filename: str, content: bytes) -> str:
        return extract_text(filename, content, self.settings.max_upload_bytes)

    def validate(self, data: VerificationInput) -> None:
        if not data.document.strip():
            raise InvalidInputError("The reference document is empty.")
        if not data.answer.strip():
            raise InvalidInputError("The AI answer is empty.")
        if len(data.document) > self.settings.max_document_characters:
            raise PayloadTooLargeError(f"The reference document exceeds {self.settings.max_document_characters:,} characters.")
        if len(data.answer) > self.settings.max_answer_characters:
            raise PayloadTooLargeError(f"The answer exceeds {self.settings.max_answer_characters:,} characters.")

    def verify(self, data: VerificationInput) -> VerifyResponse:
        self.validate(data)
        facts = [f.strip() for f in data.required_facts if f.strip()]
        return verify_answer(data.document, data.answer, document_name=data.document_name, required_facts=facts)
