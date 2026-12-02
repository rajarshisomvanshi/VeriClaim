"""Extract text from uploaded reference documents (TXT / PDF)."""

from __future__ import annotations

import io
import logging
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.exceptions import (
    InvalidDocumentError,
    InvalidInputError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = (".txt", ".pdf")


def extract_text(filename: str, content: bytes, max_bytes: int) -> str:
    extension = Path(filename or "").suffix.lower()
    logger.info(
        "Parsing upload '%s' (%s, %d bytes, limit %d bytes)", filename, extension or "no extension", len(content), max_bytes
    )
    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedMediaTypeError(f"Unsupported file type '{extension or 'unknown'}'. Upload a .txt or .pdf file.")
    if len(content) > max_bytes:
        raise PayloadTooLargeError(
            f"File is too large ({len(content) / 1_048_576:.1f} MB). Limit is {max_bytes / 1_048_576:g} MB."
        )
    if not content:
        raise InvalidDocumentError("The uploaded file is empty.")

    if extension == ".txt":
        try:
            text = content.decode("utf-8-sig")
            encoding = "utf-8"
        except UnicodeDecodeError:
            text = content.decode("latin-1")
            encoding = "latin-1 (fallback, file was not valid UTF-8)"
        logger.info("Decoded TXT '%s' as %s: %d characters", filename, encoding, len(text))
        return text

    if not content.startswith(b"%PDF"):
        raise InvalidDocumentError("The file is not a valid PDF.")
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise InvalidDocumentError("Encrypted PDFs are not supported.")
        pages = [page.extract_text() or "" for page in reader.pages]
    except InvalidDocumentError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError) as exc:
        logger.warning("PDF parse failure: %s", exc)
        raise InvalidDocumentError("The PDF could not be read. It may be corrupted.") from exc
    text = "\n\n".join(p.strip() for p in pages if p.strip())
    empty_pages = sum(1 for p in pages if not p.strip())
    logger.info(
        "Extracted %d characters from PDF '%s' (%d pages, %d without extractable text)",
        len(text),
        filename,
        len(pages),
        empty_pages,
    )
    if not text:
        raise InvalidInputError("No extractable text found in the PDF (scanned PDFs need OCR, which is not supported).")
    return text
