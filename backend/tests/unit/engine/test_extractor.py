from app.engine.extractor import extract_claims, split_sentences
from app.engine.preprocessor import extract_quantities, preprocess


def test_splits_answer_into_individual_claims():
    claims = extract_claims("Customers can request refunds within 30 days. The refund process takes 5 business days.")
    assert claims == ["Customers can request refunds within 30 days.", "The refund process takes 5 business days."]


def test_ignores_filler_questions_and_empty_text():
    assert extract_claims("") == []
    assert extract_claims("Hi there! Hope this helps. Do you need anything else?") == []


def test_preserves_abbreviations_and_decimals():
    sentences = split_sentences("Fees are 2.5 percent, e.g. on card payments. Refunds take 5 days.")
    assert sentences == ["Fees are 2.5 percent, e.g. on card payments.", "Refunds take 5 days."]


def test_splits_compound_sentence_at_clause_boundary():
    claims = extract_claims("Refunds are available within 30 days, but shipping fees are not refundable.")
    assert claims == ["Refunds are available within 30 days.", "Shipping fees are not refundable."]


def test_does_not_split_simple_conjunction_inside_clause():
    claims = extract_claims("Refunds and exchanges are available within 30 days.")
    assert claims == ["Refunds and exchanges are available within 30 days."]


def test_bullet_lists_become_separate_claims():
    claims = extract_claims("- Refunds are available within 30 days.\n- Shipping is free for members.")
    assert len(claims) == 2


def test_quantities_are_normalised():
    month = extract_quantities("within one month")[0]
    days = extract_quantities("within 30 days")[0]
    assert (month.kind, month.value, month.bound) == (days.kind, days.value, days.bound) == ("duration", 30, "upper")
    assert extract_quantities("48 hours")[0].value == 2
    assert extract_quantities("5 business days")[0].kind == "business_duration"
    assert extract_quantities("a $25 fee")[0].kind == "money"


def test_negation_markers_detected():
    assert preprocess("Digital subscriptions are non-refundable.").is_negated
    assert preprocess("Refunds aren't available.").is_negated
    assert preprocess("Gift cards are unavailable.").is_negated
    assert not preprocess("Refunds are available.").is_negated


def test_claims_with_bare_verbs_are_kept():
    assert extract_claims("We offer 24/7 phone support. Free shipping on all orders.") == [
        "We offer 24/7 phone support.",
        "Free shipping on all orders.",
    ]
