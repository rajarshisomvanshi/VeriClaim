"""Built-in example cases (also used as automated test fixtures)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.schemas.verification import ExampleCase

EXAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "examples.json"


@lru_cache
def list_examples() -> tuple[ExampleCase, ...]:
    return tuple(ExampleCase(**item) for item in json.loads(EXAMPLES_PATH.read_text(encoding="utf-8")))
