"""
API v1 Router - Aggregates all v1 endpoints
"""

from fastapi import APIRouter, Depends

from app.api.v1.endpoints import events, sessions, users, analytics, api_keys, time_ranges, ingest
from app.core.security import require_admin

api_router = APIRouter()

api_router.include_router(
    events.router,
    prefix="/events",
    tags=["events"]
)

api_router.include_router(
    sessions.router,
    prefix="/sessions",
    tags=["sessions"]
)

api_router.include_router(
    users.router,
    prefix="/users",
    tags=["users"]
)

api_router.include_router(
    analytics.router,
    prefix="/analytics",
    tags=["analytics"],
    dependencies=[Depends(require_admin)],
)

api_router.include_router(
    api_keys.router,
    prefix="/api-keys",
    tags=["api-keys"],
    dependencies=[Depends(require_admin)],
)

api_router.include_router(
    time_ranges.router,
    prefix="/time-ranges",
    tags=["time-ranges"]
)

api_router.include_router(
    ingest.router,
    prefix="/ingest",
    tags=["ingest"]
)
