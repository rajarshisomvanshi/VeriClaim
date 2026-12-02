"""Verification request/response models."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Verdict(StrEnum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNSUPPORTED = "UNSUPPORTED"
    UNCERTAIN = "UNCERTAIN"


class VerifyRequest(BaseModel):
    document: str = Field(..., description="Reference document text.")
    answer: str = Field(..., description="AI-generated answer to verify.")
    document_name: str | None = Field(default=None, description="Optional display name for the document.")
    required_facts: list[str] = Field(
        default_factory=list,
        description="Optional facts the answer is expected to mention (missing-fact detection).",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "document": "Customers can request refunds within 30 days. Refunds are processed within 5 business days.",
                    "answer": "Customers can request refunds within 30 days. Refunds are processed within 2 business days.",
                    "document_name": "refund-policy.txt",
                }
            ]
        }
    }


class EvidenceItem(BaseModel):
    text: str
    similarity: float = Field(..., description="TF-IDF cosine similarity to the claim (0-1). Relevance only, not proof.")
    term_coverage: float = Field(..., description="Weighted share of the claim's content terms found in this sentence (0-1).")


class Check(BaseModel):
    name: str
    status: str = Field(..., description="pass | fail | warn | info")
    detail: str


class ClaimResult(BaseModel):
    claim: str
    verdict: Verdict
    confidence: float = Field(..., description="Heuristic strength-of-evidence score (0-1). Not a calibrated probability.")
    evidence: list[str]
    evidence_details: list[EvidenceItem]
    explanation: str
    similarity: float | None = Field(default=None, description="Similarity of the best evidence sentence.")
    off_topic: bool = False
    checks: list[Check] = Field(default_factory=list)


class Summary(BaseModel):
    supported: int = 0
    contradicted: int = 0
    unsupported: int = 0
    uncertain: int = 0


class MissingFact(BaseModel):
    fact: str
    covered: bool
    matched_claim: str | None = None


class VerifyResponse(BaseModel):
    document_name: str
    total_claims: int
    summary: Summary
    results: list[ClaimResult]
    missing_facts: list[MissingFact] = Field(default_factory=list)
    disclaimer: str = (
        "Verdicts come from deterministic lexical, negation and numeric rules. "
        "Confidence values are heuristic, not calibrated probabilities."
    )


class ExampleCase(BaseModel):
    id: str
    name: str
    description: str
    document: str
    answer: str
    expected: list[Verdict]
    expected_outcome: str
