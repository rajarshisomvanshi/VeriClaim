import json
from pathlib import Path

import pytest

from app.engine.verifier import verify_answer
from app.schemas.verification import Verdict

EXAMPLES = json.loads((Path(__file__).resolve().parents[3] / "app" / "data" / "examples.json").read_text())


def verdicts(document: str, answer: str) -> list[Verdict]:
    return [r.verdict for r in verify_answer(document, answer).results]


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_required_example_cases(example):
    assert verdicts(example["document"], example["answer"]) == [Verdict(v) for v in example["expected"]]


def test_supported_claim_with_matching_number():
    assert verdicts(
        "Customers can request refunds within 30 days of purchase.", "Customers can request refunds within 30 days."
    ) == [Verdict.SUPPORTED]


def test_equivalent_time_units_supported():
    assert verdicts("Refunds are available within 30 days.", "Refunds are available within one month.") == [Verdict.SUPPORTED]


def test_negation_contradiction():
    assert verdicts("Digital subscriptions are non-refundable.", "Digital subscriptions are refundable.") == [
        Verdict.CONTRADICTED
    ]


def test_negated_claim_against_positive_reference():
    assert verdicts("Premium members get free shipping on every order.", "Premium members do not get free shipping.") == [
        Verdict.CONTRADICTED
    ]


def test_numeric_mismatch_contradiction():
    assert verdicts("Refunds are available within 30 days.", "Customers can request refunds within 60 days.") == [
        Verdict.CONTRADICTED
    ]


def test_money_mismatch_contradiction():
    assert verdicts("Standard members pay a $5 shipping fee.", "Standard members pay a $10 shipping fee.") == [
        Verdict.CONTRADICTED
    ]


def test_unrelated_claim_is_unsupported_not_contradicted():
    result = verify_answer("Refunds are available within 30 days.", "Our support team is available 24/7 by phone.").results[0]
    assert result.verdict is Verdict.UNSUPPORTED
    assert result.off_topic
    assert result.evidence == []


def test_absence_of_evidence_is_not_contradiction():
    # Reference says nothing about shipping refunds; must not be CONTRADICTED.
    result = verify_answer("Gift cards are not refundable.", "Shipping costs are not refundable.").results[0]
    assert result.verdict in (Verdict.UNSUPPORTED, Verdict.UNCERTAIN)


def test_negation_about_different_subject_does_not_contradict():
    assert verdicts(
        "Refunds are available within 30 days. Gift cards are not refundable.", "Refunds are available within 30 days."
    ) == [Verdict.SUPPORTED]


def test_complementary_limit_is_supported():
    assert verdicts("No refunds are given after 30 days.", "Refunds are available within 30 days.") == [Verdict.SUPPORTED]


def test_omitted_condition_is_uncertain():
    assert verdicts("Shipping is free for orders over $50.", "Shipping is free for all orders.") == [Verdict.UNCERTAIN]


def test_missing_number_in_reference_is_uncertain():
    # Topic matches but the reference never states a time limit: do not assume one.
    assert verdicts(
        "Customers can request refunds for damaged items.", "Customers can request refunds for damaged items within 60 days."
    ) == [Verdict.UNCERTAIN]


def test_high_similarity_alone_does_not_imply_support():
    result = verify_answer(
        "Refunds are processed within 5 business days.", "Refunds are processed within 2 business days."
    ).results[0]
    assert result.similarity is not None and result.similarity > 0.4
    assert result.verdict is Verdict.CONTRADICTED


def test_conflicting_reference_yields_uncertain():
    document = "Refunds are available within 30 days. Refunds are not available."
    assert verdicts(document, "Refunds are available within 30 days.") == [Verdict.UNCERTAIN]


def test_result_contains_evidence_and_explanation():
    result = verify_answer(
        "Refunds are processed within 5 business days.", "Refunds are processed within 5 business days."
    ).results[0]
    assert result.evidence == ["Refunds are processed within 5 business days."]
    assert result.explanation
    assert 0 < result.confidence <= 0.95
    assert any(check.name == "numbers" and check.status == "pass" for check in result.checks)


def test_missing_fact_detection():
    response = verify_answer(
        "Refunds are available within 30 days. Refunds are processed within 5 business days.",
        "Refunds are available within 30 days.",
        required_facts=["Refunds are processed within 5 business days.", "Refunds are available within 30 days."],
    )
    assert [m.covered for m in response.missing_facts] == [False, True]


def test_paraphrased_permission_verb_with_wrong_number_is_contradicted():
    document = "Our company offers refunds within 30 days of purchase."
    assert verdicts(document, "Refunds are allowed within 60 days.") == [Verdict.CONTRADICTED]
