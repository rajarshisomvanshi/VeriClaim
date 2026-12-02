"""Polarity (negation / antonym) and numeric consistency checks between a claim and evidence."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.engine.preprocessor import ANTONYM_STEMS, NEGATING_PREFIXES, ProcessedText, Quantity

KIND_LABELS = {
    "duration": "time period",
    "business_duration": "business-day period",
    "percent": "percentage",
    "money": "amount",
    "date": "date",
    "year": "year",
    "number": "number",
}


def kind_label(kind: str) -> str:
    if kind.startswith("count:"):
        return f"count of '{kind.split(':', 1)[1]}'"
    return KIND_LABELS.get(kind, kind)


@dataclass
class PolarityResult:
    conflict: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class QuantityResult:
    matched: list[tuple[Quantity, Quantity]] = field(default_factory=list)
    mismatched: list[tuple[Quantity, Quantity]] = field(default_factory=list)
    missing: list[Quantity] = field(default_factory=list)
    complementary: list[tuple[Quantity, Quantity]] = field(default_factory=list)

    @property
    def all_matched(self) -> bool:
        return not (self.mismatched or self.missing)


def _prefix_flips(source: ProcessedText, other: ProcessedText) -> list[str]:
    """Tokens like 'unavailable' whose positive form appears in the other sentence."""
    flips = []
    other_terms = other.term_set
    for token in source.term_set - other_terms:
        for prefix in NEGATING_PREFIXES:
            if token.startswith(prefix) and token[len(prefix) :] in other_terms and len(token) - len(prefix) >= 3:
                flips.append(token)
                break
    return flips


def check_polarity(claim: ProcessedText, evidence: ProcessedText) -> PolarityResult:
    """Detect opposite polarity: explicit negation, negating prefixes or antonym pairs."""
    reasons: list[str] = []
    flips = 0

    if claim.is_negated != evidence.is_negated:
        flips += 1
        negated_side, cues = ("reference", evidence.negation_cues) if evidence.is_negated else ("claim", claim.negation_cues)
        reasons.append(f"negation mismatch: the {negated_side} is negated ({', '.join(cues)})")

    for source, other, label in ((claim, evidence, "claim"), (evidence, claim, "reference")):
        for token in _prefix_flips(source, other):
            flips += 1
            reasons.append(f"the {label} uses the negated form '{token}'")

    claim_terms, evidence_terms = claim.term_set, evidence.term_set
    for left, right in ANTONYM_STEMS:
        if (left in claim_terms and right in evidence_terms and right not in claim_terms) or (
            right in claim_terms and left in evidence_terms and left not in claim_terms
        ):
            flips += 1
            reasons.append(f"opposing terms '{left}' / '{right}'")

    return PolarityResult(conflict=flips % 2 == 1, reasons=reasons)


def compare_quantities(claim: ProcessedText, evidence: ProcessedText) -> QuantityResult:
    """Compare each number in the claim with same-kind numbers in the evidence."""
    result = QuantityResult()
    for claimed in claim.quantities:
        same_kind = [q for q in evidence.quantities if q.kind == claimed.kind]
        if not same_kind:
            result.missing.append(claimed)
            continue
        equal = [q for q in same_kind if abs(q.value - claimed.value) < 1e-6]
        if equal:
            reference = equal[0]
            if claimed.bound and reference.bound and claimed.bound != reference.bound:
                # "within 30 days" vs "after 30 days": opposite sides of the same limit.
                result.complementary.append((claimed, reference))
            else:
                result.matched.append((claimed, reference))
            continue
        result.mismatched.append((claimed, same_kind[0]))
    return result


def unmatched_conditions(claim: ProcessedText, evidence: ProcessedText) -> list[Quantity]:
    """Lower-bound conditions in the evidence ("orders over $50") that the claim leaves out."""
    claim_kinds = {q.kind for q in claim.quantities}
    return [q for q in evidence.quantities if q.bound == "lower" and q.kind not in claim_kinds]
