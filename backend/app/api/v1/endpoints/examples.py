"""Built-in example cases."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.verification import ExampleCase
from app.services.example_service import list_examples

router = APIRouter(tags=["verification"])


@router.get("/examples", response_model=list[ExampleCase], summary="The three built-in example cases")
def examples() -> list[ExampleCase]:
    return list(list_examples())
