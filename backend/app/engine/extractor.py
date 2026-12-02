"""Deterministic claim extraction: sentence splitting + light compound splitting."""

from __future__ import annotations

import logging
import re

from app.engine.preprocessor import normalize_text

_ABBREVIATIONS = (
    "e.g.",
    "i.e.",
    "etc.",
    "vs.",
    "mr.",
    "mrs.",
    "ms.",
    "dr.",
    "inc.",
    "ltd.",
    "co.",
    "no.",
    "approx.",
    "jan.",
    "feb.",
    "aug.",
    "sept.",
    "oct.",
    "nov.",
    "dec.",
    "u.s.",
)
_PLACEHOLDER = "⁣"  # invisible separator used to protect abbreviation periods

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])")
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
# Split compound sentences only at clause boundaries marked by punctuation + conjunction.
_COMPOUND_BOUNDARY = re.compile(r";\s+|,\s+(?:and|but|while|whereas|however)\s+|\s+but\s+", re.IGNORECASE)

# Conversational filler that carries no verifiable fact.
_NON_FACTUAL = re.compile(
    r"^(?:hi|hello|hey|thanks|thank you|sure|certainly|of course|great question|i hope|hope this|"
    r"let me know|feel free|please (?:let|feel|reach|contact)|happy to help|glad to help|is there anything)\b",
    re.IGNORECASE,
)
_VERB_HINT = re.compile(
    r"\b(?:is|are|was|were|be|been|can|cannot|could|will|would|may|might|must|shall|should|do|does|did|"
    r"has|have|had|\w+(?:ed|es|s))\b",
    re.IGNORECASE,
)
MIN_CLAIM_WORDS = 3
logger = logging.getLogger(__name__)


def split_sentences(text: str) -> list[str]:
    """Split text into sentences, protecting common abbreviations and decimals; one per line for bullets."""
    text = text.replace("\r\n", "\n")
    sentences: list[str] = []
    for block in re.split(r"\n\s*\n|\n(?=\s*(?:[-*•]|\d+[.)])\s)", text):
        block = _BULLET.sub("", block.strip())
        if not block:
            continue
        protected = normalize_text(block)
        for abbr in _ABBREVIATIONS:
            protected = re.sub(re.escape(abbr), abbr.replace(".", _PLACEHOLDER), protected, flags=re.IGNORECASE)
        for piece in _SENTENCE_BOUNDARY.split(protected):
            piece = piece.replace(_PLACEHOLDER, ".").strip()
            if piece:
                sentences.append(piece)
    return sentences


def _looks_factual(sentence: str) -> bool:
    stripped = sentence.strip()
    if stripped.endswith("?") or _NON_FACTUAL.match(stripped):
        return False
    return len(re.findall(r"[A-Za-z0-9]+", stripped)) >= MIN_CLAIM_WORDS


def _split_compound(sentence: str) -> list[str]:
    parts = [p.strip(" ,;") for p in _COMPOUND_BOUNDARY.split(sentence)]
    parts = [p for p in parts if p]
    # Only accept the split if every part can stand alone as a clause.
    if len(parts) > 1 and all(len(p.split()) >= MIN_CLAIM_WORDS and _VERB_HINT.search(p) for p in parts):
        return [p if p.endswith((".", "!")) else p + "." for p in parts]
    return [sentence]


def extract_claims(answer: str) -> list[str]:
    """Return individual factual claims, preserving the original wording."""
    claims: list[str] = []
    sentences = split_sentences(answer)
    for sentence in sentences:
        if not _looks_factual(sentence):
            logger.debug("Skipped non-factual sentence (question, filler or < %d words): %r", MIN_CLAIM_WORDS, sentence[:120])
            continue
        parts = _split_compound(sentence)
        if len(parts) > 1:
            logger.debug("Split compound sentence into %d claims: %r", len(parts), sentence[:120])
        for part in parts:
            if _looks_factual(part):
                claims.append(part[0].upper() + part[1:])
    logger.info(
        "Claim extraction: %d sentence(s) in answer -> %d claim(s), %d skipped as non-factual",
        len(sentences),
        len(claims),
        sum(1 for s in sentences if not _looks_factual(s)),
    )
    return claims
