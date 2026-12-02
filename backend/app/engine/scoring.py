"""Heuristic confidence scores.

These numbers summarise how strong the deterministic evidence is. They are NOT calibrated
probabilities and should only be compared with each other.
"""

from __future__ import annotations

from app.schemas.verification import Verdict

# Relevance thresholds on weighted term coverage of the claim by an evidence sentence.
STRONG_COVERAGE = 0.6
PARTIAL_COVERAGE = 0.35
OFF_TOPIC_COVERAGE = 0.2


def _clamp(value: float, low: float = 0.05, high: float = 0.95) -> float:
    return round(max(low, min(high, value)), 2)


def confidence_for(
    verdict: Verdict,
    coverage: float,
    similarity: float,
    *,
    numeric_signal: bool = False,
    antonym_only: bool = False,
) -> float:
    if verdict is Verdict.SUPPORTED:
        return _clamp(0.45 + 0.3 * coverage + 0.1 * similarity + (0.1 if numeric_signal else 0.0))
    if verdict is Verdict.CONTRADICTED:
        score = 0.5 + 0.3 * coverage + 0.05 * similarity + (0.1 if numeric_signal else 0.05)
        return _clamp(score - (0.1 if antonym_only else 0.0))
    if verdict is Verdict.UNSUPPORTED:
        return _clamp(0.55 + 0.35 * (1 - coverage))
    # UNCERTAIN: the checker itself is unsure, so keep the score modest.
    return _clamp(0.3 + 0.2 * coverage, high=0.6)
