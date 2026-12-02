import pytest

from app.core.exceptions import InvalidDocumentError, PayloadTooLargeError, UnsupportedMediaTypeError
from app.services.document_parser import extract_text
from tests.helpers import make_pdf

LIMIT = 1024 * 1024


def test_txt_utf8_and_latin1_fallback():
    assert extract_text("a.txt", "Refunds — 30 days".encode(), LIMIT) == "Refunds — 30 days"
    assert extract_text("a.txt", "café".encode("latin-1"), LIMIT) == "café"


def test_pdf_text_extracted():
    assert "non-refundable" in extract_text("p.pdf", make_pdf("Digital subscriptions are non-refundable."), LIMIT)


@pytest.mark.parametrize(
    ("name", "content", "error"),
    [
        ("a.docx", b"x", UnsupportedMediaTypeError),
        ("a.txt", b"x" * (LIMIT + 1), PayloadTooLargeError),
        ("a.txt", b"", InvalidDocumentError),
        ("a.pdf", b"not a pdf", InvalidDocumentError),
    ],
)
def test_invalid_uploads_rejected(name, content, error):
    with pytest.raises(error):
        extract_text(name, content, LIMIT)
