"""Rank reference sentences for a claim using TF-IDF cosine + weighted term coverage."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.engine.extractor import split_sentences
from app.engine.preprocessor import ProcessedText, preprocess, term_weight

logger = logging.getLogger(__name__)


@dataclass
class Candidate:
    index: int
    sentence: ProcessedText
    similarity: float
    coverage: float
    relevance: float


def weighted_coverage(claim: ProcessedText, evidence: ProcessedText) -> float:
    """Weighted fraction of the claim's content terms present in the evidence sentence."""
    claim_terms = claim.term_set
    if not claim_terms:
        return 0.0
    evidence_terms = evidence.term_set
    total = sum(term_weight(t) for t in claim_terms)
    hit = sum(term_weight(t) for t in claim_terms if t in evidence_terms)
    return hit / total


class ReferenceIndex:
    """In-memory index of one reference document (built per request)."""

    def __init__(self, document: str) -> None:
        self.sentences: list[ProcessedText] = [preprocess(s) for s in split_sentences(document)]
        self.sentences = [s for s in self.sentences if s.tokens or s.quantities]
        self.vocabulary: set[str] = set().union(*(s.term_set for s in self.sentences)) if self.sentences else set()
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        corpus = [s.analysis_text() for s in self.sentences]
        if any(corpus):
            self._vectorizer = TfidfVectorizer(token_pattern=r"[^\s]+", ngram_range=(1, 2), sublinear_tf=True)
            self._matrix = self._vectorizer.fit_transform(corpus)
        logger.info(
            "Reference index built: %d usable sentence(s), vocabulary of %d stemmed terms, TF-IDF features=%d",
            len(self.sentences),
            len(self.vocabulary),
            len(self._vectorizer.vocabulary_) if self._vectorizer else 0,
        )

    def retrieve(self, claim: ProcessedText, top_k: int = 3) -> list[Candidate]:
        if not self.sentences or self._vectorizer is None:
            return []
        query = self._vectorizer.transform([claim.analysis_text()])
        similarities = cosine_similarity(query, self._matrix)[0]
        candidates = []
        for index, sentence in enumerate(self.sentences):
            similarity = float(similarities[index])
            coverage = weighted_coverage(claim, sentence)
            relevance = 0.5 * similarity + 0.5 * coverage
            if relevance > 0:
                candidates.append(Candidate(index, sentence, round(similarity, 4), round(coverage, 4), relevance))
        candidates.sort(key=lambda c: c.relevance, reverse=True)
        for rank, c in enumerate(candidates[:top_k], 1):
            logger.debug(
                "  candidate #%d: sentence %d (similarity=%.3f, coverage=%.3f, relevance=%.3f) %r",
                rank,
                c.index,
                c.similarity,
                c.coverage,
                c.relevance,
                c.sentence.original[:120],
            )
        return candidates[:top_k]
