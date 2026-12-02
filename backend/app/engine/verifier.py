"""Verification engine: combines retrieval, polarity and numeric checks into explainable verdicts."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from app.engine.contradiction_detector import (
    PolarityResult,
    QuantityResult,
    check_polarity,
    compare_quantities,
    kind_label,
    unmatched_conditions,
)
from app.engine.evidence_retriever import Candidate, ReferenceIndex, weighted_coverage
from app.engine.extractor import extract_claims
from app.engine.preprocessor import ProcessedText, preprocess, term_weight
from app.engine.scoring import OFF_TOPIC_COVERAGE, PARTIAL_COVERAGE, STRONG_COVERAGE, confidence_for
from app.schemas.verification import (
    Check,
    ClaimResult,
    EvidenceItem,
    MissingFact,
    Summary,
    Verdict,
    VerifyResponse,
)

logger = logging.getLogger(__name__)
TOP_K = 3


@dataclass
class CandidateAssessment:
    candidate: Candidate
    verdict: Verdict
    reason: str
    polarity: PolarityResult
    quantities: QuantityResult
    checks: list[Check] = field(default_factory=list)


def _has_key_term_match(claim: ProcessedText, evidence: ProcessedText) -> bool:
    """At least one high-weight (topical) term must be shared, unless the claim has none."""
    key_terms = {t for t in claim.term_set if term_weight(t) == 1.0}
    return not key_terms or bool(key_terms & evidence.term_set)


def _fmt_pairs(pairs) -> str:
    return "; ".join(f"claim says '{c.text}', reference says '{r.text}'" for c, r in pairs)


def _assess(claim: ProcessedText, candidate: Candidate) -> CandidateAssessment:
    evidence = candidate.sentence
    coverage = candidate.coverage
    polarity = check_polarity(claim, evidence)
    quantities = compare_quantities(claim, evidence)
    checks: list[Check] = [
        Check(
            name="relevance",
            status="pass" if coverage >= STRONG_COVERAGE else "warn" if coverage >= PARTIAL_COVERAGE else "fail",
            detail=(
                f"{coverage:.0%} of the claim's weighted terms appear in this sentence "
                f"(TF-IDF similarity {candidate.similarity:.2f})."
            ),
        )
    ]
    strong = coverage >= STRONG_COVERAGE and _has_key_term_match(claim, evidence)
    partial = coverage >= PARTIAL_COVERAGE and _has_key_term_match(claim, evidence)
    # Short evidence sentences ("Digital subscriptions are non-refundable.") are fully about the claim's topic
    # even when the claim adds extra words, so measure coverage in the other direction too.
    reverse_coverage = weighted_coverage(evidence, claim)

    # Opposite polarity on the same limit ("no refunds after 30 days" vs "refunds within 30 days") agrees.
    polarity_conflict = polarity.conflict and not quantities.complementary
    if quantities.complementary:
        checks.append(
            Check(
                name="numbers",
                status="pass",
                detail="The claim and reference describe opposite sides of the same limit: "
                + _fmt_pairs(quantities.complementary)
                + ".",
            )
        )
        quantities.matched.extend(quantities.complementary)
    if polarity.conflict:
        checks.append(
            Check(name="negation", status="fail" if polarity_conflict else "info", detail="; ".join(polarity.reasons) + ".")
        )
    else:
        checks.append(
            Check(
                name="negation",
                status="pass",
                detail="Claim and reference have the same polarity."
                if not polarity.reasons
                else "Polarity markers cancel out: " + "; ".join(polarity.reasons) + ".",
            )
        )

    if quantities.matched and not quantities.complementary:
        checks.append(Check(name="numbers", status="pass", detail="Matching values: " + _fmt_pairs(quantities.matched) + "."))
    if quantities.mismatched:
        checks.append(
            Check(name="numbers", status="fail", detail="Conflicting values: " + _fmt_pairs(quantities.mismatched) + ".")
        )
    conditions = unmatched_conditions(claim, evidence)
    if conditions:
        checks.append(
            Check(
                name="conditions",
                status="warn",
                detail="The reference attaches a condition the claim omits: "
                + ", ".join(f"'{q.text}'" for q in conditions)
                + ".",
            )
        )
    if quantities.missing:
        checks.append(
            Check(
                name="numbers",
                status="warn",
                detail="Not stated in this sentence: "
                + ", ".join(f"{q.text} ({kind_label(q.kind)})" for q in quantities.missing)
                + ".",
            )
        )

    def result(verdict: Verdict, reason: str) -> CandidateAssessment:
        return CandidateAssessment(candidate, verdict, reason, polarity, quantities, checks)

    # A contradiction needs both sentences to be about the same thing: the evidence must be largely
    # covered by the claim too, otherwise "Gift cards are not refundable" would contradict "Refunds are available".
    same_subject = reverse_coverage >= 0.5
    topic_match = (strong or (partial and reverse_coverage >= 0.75)) and same_subject
    if polarity_conflict:
        if topic_match:
            return result(Verdict.CONTRADICTED, f"The reference states the opposite ({'; '.join(polarity.reasons)}).")
        if partial:
            return result(
                Verdict.UNCERTAIN, "A related reference sentence has opposite polarity, but it only partially matches the claim."
            )
    # For numbers, the same kind of limit ("within N days" in both) is itself a strong sign both
    # sentences describe the same rule, so a looser subject overlap is accepted.
    same_limit = any(c.bound is not None and c.bound == r.bound for c, r in quantities.mismatched)
    if quantities.mismatched:
        if strong and (same_subject or (same_limit and reverse_coverage >= 0.3)):
            return result(
                Verdict.CONTRADICTED,
                f"The reference gives a different {kind_label(quantities.mismatched[0][0].kind)}: "
                f"{_fmt_pairs(quantities.mismatched)}.",
            )
        if partial:
            return result(
                Verdict.UNCERTAIN,
                f"A related reference sentence gives a different value ({_fmt_pairs(quantities.mismatched)}), "
                "but the topic only partially matches.",
            )
    if strong:
        if conditions:
            return result(
                Verdict.UNCERTAIN,
                "The reference supports this only under a condition the claim omits "
                f"({', '.join(repr(q.text) for q in conditions)}).",
            )
        if quantities.missing:
            missing = ", ".join(f"'{q.text}'" for q in quantities.missing)
            return result(Verdict.UNCERTAIN, f"The topic matches, but the reference sentence does not state {missing}.")
        detail = " with matching values" if quantities.matched else ""
        return result(Verdict.SUPPORTED, f"The reference explicitly supports the claim{detail}.")
    if partial:
        return result(Verdict.UNCERTAIN, "The reference only partially covers the claim's content.")
    return result(Verdict.UNSUPPORTED, "No reference sentence covers the claim's content.")


def _missing_quantities_supported_elsewhere(
    claim: ProcessedText, index: ReferenceIndex, best: CandidateAssessment
) -> Candidate | None:
    """When the best sentence matches the topic but lacks a number, look for a related sentence stating it."""
    for candidate in index.retrieve(claim, top_k=len(index.sentences)):
        if candidate.index == best.candidate.index or candidate.coverage < PARTIAL_COVERAGE:
            continue
        other = compare_quantities(claim, candidate.sentence)
        if (
            not other.mismatched
            and not other.missing
            and other.matched
            and not check_polarity(claim, candidate.sentence).conflict
        ):
            return candidate
    return None


def _short(text: str, limit: int = 120) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def verify_claim(claim_text: str, index: ReferenceIndex) -> ClaimResult:
    result = _verify_claim(claim_text, index)
    checks = ", ".join(f"{c.name}={c.status}" for c in result.checks)
    logger.info(
        "Claim %r -> %s (confidence=%.2f, similarity=%s, evidence=%d, off_topic=%s) [%s] %s",
        _short(claim_text),
        result.verdict.value,
        result.confidence,
        f"{result.similarity:.2f}" if result.similarity is not None else "n/a",
        len(result.evidence),
        result.off_topic,
        checks,
        result.explanation,
    )
    return result


def _verify_claim(claim_text: str, index: ReferenceIndex) -> ClaimResult:
    claim = preprocess(claim_text)
    logger.debug(
        "Claim analysis %r: terms=%s, negation_cues=%s, quantities=%s",
        _short(claim_text),
        claim.tokens,
        claim.negation_cues,
        [f"{q.text}->{q.kind}:{q.value:g}{'/' + q.bound if q.bound else ''}" for q in claim.quantities],
    )
    candidates = index.retrieve(claim, top_k=TOP_K)

    document_coverage = weighted_coverage(claim, ProcessedText(original="", tokens=sorted(index.vocabulary)))
    if not candidates or document_coverage < OFF_TOPIC_COVERAGE:
        best_cov = candidates[0].coverage if candidates else 0.0
        return ClaimResult(
            claim=claim_text,
            verdict=Verdict.UNSUPPORTED,
            confidence=confidence_for(Verdict.UNSUPPORTED, best_cov, 0.0),
            evidence=[],
            evidence_details=[],
            explanation="The claim appears unrelated to the reference document; no relevant evidence was found.",
            similarity=candidates[0].similarity if candidates else 0.0,
            off_topic=True,
            checks=[
                Check(
                    name="relevance",
                    status="fail",
                    detail=f"Only {document_coverage:.0%} of the claim's terms appear anywhere in the reference.",
                )
            ],
        )

    assessments = [_assess(claim, c) for c in candidates]
    for a in assessments:
        logger.debug("  sentence %d assessed as %s: %s", a.candidate.index, a.verdict.value, a.reason)
    by_verdict = {v: [a for a in assessments if a.verdict is v] for v in Verdict}

    chosen: CandidateAssessment
    evidence_candidates: list[Candidate]
    verdict: Verdict
    explanation: str
    if by_verdict[Verdict.SUPPORTED] and by_verdict[Verdict.CONTRADICTED]:
        support, contra = by_verdict[Verdict.SUPPORTED][0], by_verdict[Verdict.CONTRADICTED][0]
        chosen, verdict = contra, Verdict.UNCERTAIN
        evidence_candidates = [support.candidate, contra.candidate]
        logger.warning(
            "Reference is internally inconsistent for claim %r: sentence %d supports, sentence %d contradicts",
            _short(claim_text),
            support.candidate.index,
            contra.candidate.index,
        )
        explanation = (
            f"The reference is inconsistent: one sentence supports the claim while another contradicts it. {contra.reason}"
        )
    elif by_verdict[Verdict.CONTRADICTED]:
        chosen = by_verdict[Verdict.CONTRADICTED][0]
        verdict, explanation, evidence_candidates = Verdict.CONTRADICTED, chosen.reason, [chosen.candidate]
    elif by_verdict[Verdict.SUPPORTED]:
        chosen = by_verdict[Verdict.SUPPORTED][0]
        verdict, explanation, evidence_candidates = Verdict.SUPPORTED, chosen.reason, [chosen.candidate]
    elif by_verdict[Verdict.UNCERTAIN]:
        chosen = by_verdict[Verdict.UNCERTAIN][0]
        verdict, explanation, evidence_candidates = Verdict.UNCERTAIN, chosen.reason, [chosen.candidate]
        if (
            chosen.quantities.missing
            and not chosen.quantities.mismatched
            and not chosen.polarity.conflict
            and chosen.candidate.coverage >= STRONG_COVERAGE
        ):
            extra = _missing_quantities_supported_elsewhere(claim, index, chosen)
            if extra is not None:
                verdict = Verdict.SUPPORTED
                evidence_candidates = [chosen.candidate, extra]
                explanation = (
                    "The reference supports the claim across two sentences: "
                    "one establishes the topic and another states the value."
                )
    else:
        chosen = assessments[0]
        verdict, explanation, evidence_candidates = Verdict.UNSUPPORTED, chosen.reason, []

    # Evidence shown to the user: decisive sentence(s) first, other close candidates only if relevant.
    shown = list(evidence_candidates)
    if verdict in (Verdict.UNSUPPORTED,):
        shown = [c for c in candidates if c.coverage >= 0.2][:1]  # closest related text, clearly labelled
        if shown:
            explanation += " The closest reference sentence is shown for context only; it does not support the claim."

    numeric_signal = bool(chosen.quantities.matched or chosen.quantities.mismatched)
    antonym_only = (
        verdict is Verdict.CONTRADICTED
        and all(r.startswith("opposing terms") for r in chosen.polarity.reasons)
        and not chosen.quantities.mismatched
    )
    if verdict is Verdict.CONTRADICTED and chosen.quantities.mismatched and not chosen.polarity.conflict:
        numeric_signal = True

    best = chosen.candidate
    return ClaimResult(
        claim=claim_text,
        verdict=verdict,
        confidence=confidence_for(
            verdict, best.coverage, best.similarity, numeric_signal=numeric_signal, antonym_only=antonym_only
        ),
        evidence=[c.sentence.original for c in shown],
        evidence_details=[
            EvidenceItem(text=c.sentence.original, similarity=c.similarity, term_coverage=c.coverage) for c in shown
        ],
        explanation=explanation,
        similarity=best.similarity,
        off_topic=False,
        checks=chosen.checks,
    )


def _check_required_facts(facts: list[str], claim_results: list[ClaimResult]) -> list[MissingFact]:
    """A required fact is covered if some answer claim states it (fact verified against the answer)."""
    facts = [f for f in facts if f.strip()]
    if not facts:
        return []
    logger.debug("Checking %d required fact(s) against the answer's claims", len(facts))
    claims = [r.claim for r in claim_results]
    if not claims:
        return [MissingFact(fact=f, covered=False) for f in facts if f.strip()]
    answer_index = ReferenceIndex(" ".join(c if c.endswith((".", "!")) else c + "." for c in claims))
    output = []
    for fact in (f.strip() for f in facts):
        if not fact:
            continue
        result = _verify_claim(fact, answer_index)
        covered = result.verdict is Verdict.SUPPORTED
        output.append(
            MissingFact(fact=fact, covered=covered, matched_claim=result.evidence[0] if covered and result.evidence else None)
        )
    return output


def verify_answer(
    document: str, answer: str, document_name: str = "reference", required_facts: list[str] | None = None
) -> VerifyResponse:
    started = time.perf_counter()
    logger.info(
        "Verification started: document=%r (%d chars), answer=%d chars, required_facts=%d",
        document_name,
        len(document),
        len(answer),
        len(required_facts or []),
    )
    index = ReferenceIndex(document)
    claims = extract_claims(answer)
    if not claims:
        logger.warning("No factual claims found in the answer; nothing to verify")
    results = [verify_claim(claim, index) for claim in claims]
    summary = Summary(
        supported=sum(r.verdict is Verdict.SUPPORTED for r in results),
        contradicted=sum(r.verdict is Verdict.CONTRADICTED for r in results),
        unsupported=sum(r.verdict is Verdict.UNSUPPORTED for r in results),
        uncertain=sum(r.verdict is Verdict.UNCERTAIN for r in results),
    )
    missing = _check_required_facts(required_facts or [], results)
    if missing:
        logger.info(
            "Required facts: %d covered, %d omitted %s",
            sum(m.covered for m in missing),
            sum(not m.covered for m in missing),
            [_short(m.fact, 60) for m in missing if not m.covered],
        )
    logger.info(
        "Verification finished in %.1f ms: %d claim(s) -> supported=%d contradicted=%d unsupported=%d uncertain=%d",
        (time.perf_counter() - started) * 1000,
        len(results),
        summary.supported,
        summary.contradicted,
        summary.unsupported,
        summary.uncertain,
    )
    return VerifyResponse(
        document_name=document_name,
        total_claims=len(results),
        summary=summary,
        results=results,
        missing_facts=missing,
    )
