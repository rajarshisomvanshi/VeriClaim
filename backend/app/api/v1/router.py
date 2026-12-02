"""Aggregates all v1 endpoint routers."""

from fastapi import APIRouter

from app.api.v1.endpoints import examples, logs, system, verification

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(examples.router)
api_router.include_router(verification.router)
api_router.include_router(logs.router)
