import pytest

from app.core.config import get_settings
from app.core.exceptions import InvalidInputError, PayloadTooLargeError
from app.schemas.verification import Verdict
from app.services.verification_service import VerificationInput, VerificationService
from tests.helpers import ANSWER, DOC


@pytest.fixture
def service() -> VerificationService:
    return VerificationService(get_settings())


def test_verify_returns_engine_result(service):
    response = service.verify(VerificationInput(DOC, ANSWER, "policy.txt", ["  ", ""]))
    assert [r.verdict for r in response.results] == [Verdict.SUPPORTED, Verdict.CONTRADICTED]
    assert response.missing_facts == []  # blank facts are ignored


@pytest.mark.parametrize(
    ("document", "answer", "error"),
    [("", ANSWER, InvalidInputError), (DOC, "  ", InvalidInputError), (DOC, "x" * 30_000, PayloadTooLargeError)],
)
def test_invalid_input_rejected(service, document, answer, error):
    with pytest.raises(error):
        service.verify(VerificationInput(document, answer))
