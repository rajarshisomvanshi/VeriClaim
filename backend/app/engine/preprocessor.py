"""Text normalisation, tokenisation, light stemming and quantity extraction.

Everything here is deterministic and dependency-free so that each verdict can be
traced back to concrete tokens and numbers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

STOPWORDS: frozenset[str] = frozenset(
    """
    a an the and or but if then than so of to in on at by for with from as into onto over under
    is are was were be been being am do does did done have has had having will would shall should
    can could may might must this that these those it its it's they them their there here we our us
    you your yours he she his her i me my what which who whom whose when where why how all any both
    each few more most other some such own same too very just also about up out per via within
    after before since during until while
    """.split()
)

# Words that carry little meaning in policy-style text. They count, but with low weight,
# so "Customers can request refunds" still matches "We offer refunds".
_LOW_WEIGHT_WORDS = (
    "customer",
    "customers",
    "user",
    "users",
    "client",
    "clients",
    "buyer",
    "buyers",
    "request",
    "requests",
    "receive",
    "get",
    "obtain",
    "offer",
    "offers",
    "provide",
    "provides",
    "available",
    "company",
    "eligible",
    "able",
    "take",
    "takes",
    "make",
    "give",
    "process",
    "processing",
    "issued",
    "policy",
    "allowed",
    "allow",
    "permitted",
    "permit",
    "entitled",
)
LOW_WEIGHT = 0.3

# Light verbs / fillers ignored entirely when measuring coverage.
_IGNORED_WORDS = ("please", "note", "generally", "typically", "usually", "currently", "also", "only")

NEGATION_WORDS: frozenset[str] = frozenset(
    {"not", "no", "never", "cannot", "none", "nor", "neither", "without", "nothing", "nobody", "nowhere"}
)
_NEG_CONTRACTION = re.compile(r"\b(\w+)n't\b", re.IGNORECASE)
_CONTRACTION_FIXES = {"can't": "can not", "won't": "will not", "shan't": "shall not", "cannot": "can not"}

# (stemmed sets are built at the bottom of this module, once stem() is defined)

# Words which flip the meaning of a statement when swapped for each other (stemmed forms).
ANTONYM_PAIRS: tuple[tuple[str, str], ...] = (
    ("allowed", "prohibited"),
    ("allowed", "forbidden"),
    ("permitted", "prohibited"),
    ("permitted", "forbidden"),
    ("included", "excluded"),
    ("accepted", "rejected"),
    ("accepted", "declined"),
    ("approved", "rejected"),
    ("approved", "denied"),
    ("free", "paid"),
    ("free", "charged"),
    ("mandatory", "optional"),
    ("required", "optional"),
    ("increase", "decrease"),
    ("enabled", "disabled"),
    ("public", "private"),
    ("full", "partial"),
    ("refundable", "forfeited"),
)

# Adjectives whose un-/in-/dis- forms are negations ("unavailable" == "not available").
_NEGATABLE_WORDS = (
    "available",
    "eligible",
    "able",
    "acceptable",
    "limited",
    "authorized",
    "authorised",
    "paid",
    "restricted",
    "supported",
    "covered",
    "refundable",
    "valid",
    "allowed",
    "permitted",
    "transferable",
    "returnable",
    "applicable",
    "active",
    "complete",
    "correct",
    "approved",
    "qualified",
    "enabled",
    "continued",
    "insured",
    "guaranteed",
    "changeable",
    "cancellable",
    "cancelable",
    "necessary",
    "possible",
    "secure",
    "safe",
)
NEGATING_PREFIXES = ("un", "in", "im", "il", "ir", "dis")

# Phrases that put an upper bound on a quantity ("within 30 days").
UPPER_BOUND_CUES = (
    "within",
    "up to",
    "at most",
    "no more than",
    "no later than",
    "maximum",
    "max",
    "less than",
    "under",
    "before",
)
LOWER_BOUND_CUES = ("after", "beyond", "more than", "over", "at least", "minimum", "later than", "exceeding")

NUMBER_WORDS: dict[str, float] = {
    "zero": 0,
    "one": 1,
    "a": 1,
    "an": 1,
    "single": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "forty-five": 45,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "hundred": 100,
    "half": 0.5,
    "couple": 2,
}

# Calendar duration units normalised to days.
DURATION_UNITS: dict[str, float] = {
    "hour": 1 / 24,
    "hours": 1 / 24,
    "hr": 1 / 24,
    "hrs": 1 / 24,
    "day": 1,
    "days": 1,
    "calendar day": 1,
    "calendar days": 1,
    "week": 7,
    "weeks": 7,
    "fortnight": 14,
    "fortnights": 14,
    "month": 30,
    "months": 30,
    "year": 365,
    "years": 365,
}
BUSINESS_UNITS: dict[str, float] = {
    "business day": 1,
    "business days": 1,
    "working day": 1,
    "working days": 1,
    "business week": 5,
    "business weeks": 5,
}
MONTHS = (
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)

_WORD_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_NUMBER_TOKEN = (
    r"(?:\d+(?:,\d{3})*(?:\.\d+)?|" + "|".join(sorted((re.escape(w) for w in NUMBER_WORDS), key=len, reverse=True)) + r")"
)


def normalize_text(text: str) -> str:
    """Collapse whitespace and unify quotes/dashes; keeps the original wording otherwise."""
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = text.replace("–", "-").replace("—", " - ").replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def _expand_contractions(text: str) -> str:
    lowered = text.lower()
    for contraction, expansion in _CONTRACTION_FIXES.items():
        lowered = lowered.replace(contraction, expansion)
    return _NEG_CONTRACTION.sub(lambda m: f"{m.group(1)} not", lowered)


def stem(word: str) -> str:
    """Very small suffix stripper; consistent on both sides is all that matters."""
    word = word.lower().strip("'")
    if word.endswith("'s"):
        word = word[:-2]
    if len(word) <= 3 or word.isdigit():
        return word
    for suffix in (
        "ability",
        "ations",
        "ation",
        "ments",
        "ment",
        "ables",
        "able",
        "ibles",
        "ible",
        "ings",
        "ing",
        "ies",
        "ied",
        "ed",
        "es",
        "ly",
    ):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)] + ("i" if suffix in ("ies", "ied") else "")
            break
    else:
        if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
            word = word[:-1]
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    if word.endswith("y") and len(word) > 4:
        word = word[:-1] + "i"
    return word


@dataclass
class Quantity:
    """A number with a comparable kind, e.g. 30 'duration' (days)."""

    value: float
    kind: str
    text: str
    bound: str | None = None  # "upper", "lower" or None

    def describe(self) -> str:
        return self.text


@dataclass
class ProcessedText:
    original: str
    tokens: list[str] = field(default_factory=list)  # stemmed content tokens (no stopwords, no numbers)
    negated_terms: set[str] = field(default_factory=set)  # terms negated with a prefix, e.g. non-refundable -> refund
    negation_cues: list[str] = field(default_factory=list)
    quantities: list[Quantity] = field(default_factory=list)

    @property
    def term_set(self) -> set[str]:
        return set(self.tokens)

    @property
    def is_negated(self) -> bool:
        """Odd number of negation markers -> overall negative polarity."""
        return (len(self.negation_cues) % 2) == 1

    def analysis_text(self) -> str:
        """Text fed to TF-IDF: stemmed tokens plus quantity tags."""
        quantity_tags = [f"q_{q.kind}_{q.value:g}".replace(".", "_") for q in self.quantities]
        return " ".join(self.tokens + quantity_tags)


LOW_WEIGHT_TERMS: frozenset[str] = frozenset(stem(w) for w in _LOW_WEIGHT_WORDS)
IGNORED_TERMS: frozenset[str] = frozenset(stem(w) for w in _IGNORED_WORDS)
NEGATABLE_STEMS: frozenset[str] = frozenset(stem(w) for w in _NEGATABLE_WORDS)
ANTONYM_STEMS: tuple[tuple[str, str], ...] = tuple((stem(a), stem(b)) for a, b in ANTONYM_PAIRS)


def term_weight(term: str) -> float:
    return LOW_WEIGHT if term in LOW_WEIGHT_TERMS else 1.0


def _parse_number(raw: str) -> float | None:
    raw = raw.lower().replace(",", "")
    if raw in NUMBER_WORDS:
        return float(NUMBER_WORDS[raw])
    try:
        return float(raw)
    except ValueError:
        return None


def _bound_before(text: str, start: int) -> str | None:
    window = text[max(0, start - 22) : start].lower()
    if any(re.search(rf"\b{re.escape(cue)}\s*$", window) for cue in UPPER_BOUND_CUES):
        return "upper"
    if any(re.search(rf"\b{re.escape(cue)}\s*$", window) for cue in LOWER_BOUND_CUES):
        return "lower"
    return None


def extract_quantities(text: str) -> list[Quantity]:
    """Find durations, business durations, percentages, money, dates, years and counted nouns."""
    lowered = normalize_text(text).lower()
    quantities: list[Quantity] = []
    consumed: list[tuple[int, int]] = []

    def free(start: int, end: int) -> bool:
        return all(end <= s or start >= e for s, e in consumed)

    def add(match: re.Match, value: float, kind: str) -> None:
        if not free(match.start(), match.end()):
            return
        consumed.append((match.start(), match.end()))
        quantities.append(Quantity(value, kind, match.group(0).strip(), _bound_before(lowered, match.start())))

    # Money: $25, 25 dollars, USD 25
    for m in re.finditer(
        r"(?:\$|usd\s?|€|£)\s?(\d+(?:,\d{3})*(?:\.\d+)?)|(\d+(?:,\d{3})*(?:\.\d+)?)\s?(?:dollars|usd|euros|eur)\b", lowered
    ):
        add(m, float((m.group(1) or m.group(2)).replace(",", "")), "money")
    # Percentages
    for m in re.finditer(rf"({_NUMBER_TOKEN})\s?(?:%|percent\b|per cent\b)", lowered):
        value = _parse_number(m.group(1))
        if value is not None:
            add(m, value, "percent")
    # Business durations (must run before calendar durations)
    business_units = "|".join(sorted((re.escape(u) for u in BUSINESS_UNITS), key=len, reverse=True))
    for m in re.finditer(rf"\b({_NUMBER_TOKEN})[\s-]+({business_units})\b", lowered):
        value = _parse_number(m.group(1))
        if value is not None:
            add(m, value * BUSINESS_UNITS[m.group(2)], "business_duration")
    # Calendar durations
    duration_units = "|".join(sorted((re.escape(u) for u in DURATION_UNITS), key=len, reverse=True))
    for m in re.finditer(rf"\b({_NUMBER_TOKEN})[\s-]+({duration_units})\b", lowered):
        value = _parse_number(m.group(1))
        if value is not None:
            add(m, round(value * DURATION_UNITS[m.group(2)], 4), "duration")
    # Dates such as "january 5" / "5 january"
    month_alt = "|".join(MONTHS)
    for m in re.finditer(
        rf"\b({month_alt})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b|\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({month_alt})\b", lowered
    ):
        month = m.group(1) or m.group(4)
        day = int(m.group(2) or m.group(3))
        add(m, MONTHS.index(month) * 100 + day, "date")
    # Years
    for m in re.finditer(r"\b(19\d{2}|20\d{2})\b", lowered):
        add(m, float(m.group(1)), "year")
    # Remaining digits followed by a noun -> counted noun ("3 devices")
    for m in re.finditer(r"\b(\d+(?:,\d{3})*(?:\.\d+)?)\s+([a-z]+)", lowered):
        noun = stem(m.group(2))
        if noun in STOPWORDS:
            add(m, float(m.group(1).replace(",", "")), "number")
        else:
            add(m, float(m.group(1).replace(",", "")), f"count:{noun}")
    for m in re.finditer(r"\b(\d+(?:,\d{3})*(?:\.\d+)?)\b", lowered):
        add(m, float(m.group(1).replace(",", "")), "number")
    return quantities


def preprocess(text: str) -> ProcessedText:
    original = normalize_text(text)
    working = _expand_contractions(original)
    # Strip quantity spans so "30 days" does not become content tokens.
    quantities = extract_quantities(original)
    for quantity in quantities:
        working = working.replace(quantity.text, " ")

    processed = ProcessedText(original=original, quantities=quantities)
    for raw in _WORD_RE.findall(working):
        if raw in NEGATION_WORDS:
            processed.negation_cues.append(raw)
            continue
        if raw.startswith("non-") or (raw.startswith("non") and len(raw) > 6 and raw not in {"nonetheless"}):
            base = raw[4:] if raw.startswith("non-") else raw[3:]
            processed.negation_cues.append(raw)
            processed.negated_terms.add(stem(base))
            processed.tokens.append(stem(base))
            continue
        prefix = next((p for p in NEGATING_PREFIXES if raw.startswith(p) and stem(raw[len(p) :]) in NEGATABLE_STEMS), None)
        if prefix:
            processed.negation_cues.append(raw)
            processed.negated_terms.add(stem(raw[len(prefix) :]))
            processed.tokens.append(stem(raw[len(prefix) :]))
            continue
        if raw.isdigit() or raw in STOPWORDS or raw in NUMBER_WORDS:
            continue
        for part in raw.split("-"):
            if part and part not in STOPWORDS and not part.isdigit():
                term = stem(part)
                if term not in IGNORED_TERMS:
                    processed.tokens.append(term)
    return processed
