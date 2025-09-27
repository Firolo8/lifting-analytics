"""
Version 1 API routes.

This module defines the path operations available under `/api/v1`.  It wires
Pydantic schemas to SQLAlchemy CRUD operations via FastAPI dependency
injection.
"""

from typing import List, Any

from fastapi import APIRouter, Depends, HTTPException

# Import the database dependency from the top‑level dependencies package.  The
# ``app/api/v1`` package sits two levels deep, so we need three dots to
# traverse up to the top‐level ``app`` package.
from ...dependencies.database import get_db
# Import schema classes from the top‑level schemas package.  The ``routes``
# module resides under ``app/api/v1``, so we need three dots to reach
# ``app.schemas``.
# Avoid importing schema at module import time (lazy import in endpoints)
# from ...schemas.workout import WorkoutCreate, WorkoutRead
# Import CRUD functions from the top‑level CRUD package.  Use three dots
# to reach ``app.crud`` from ``app/api/v1``.
# Avoid importing CRUD functions at module import time (lazy import in endpoints)
# from ...crud.workout import create_workout, get_workouts

# Import sub‑routers for estimation and analytics
from .estimates import router as estimates_router  # noqa: E402
from .analytics import router as analytics_router  # noqa: E402

router = APIRouter()


@router.get("/", tags=["root"])
def read_root() -> dict[str, str]:
    """Root endpoint returns a short welcome message."""
    return {"message": "Welcome to the Lifting Analytics API"}


@router.get("/workouts", tags=["workouts"])
def list_workouts(db=Depends(get_db)) -> List[Any]:
    """Retrieve all logged workouts."""
    # Import the function lazily to avoid import errors when SQLAlchemy is unavailable
    from ...crud.workout import get_workouts  # type: ignore
    return get_workouts(db)


@router.post("/workouts", tags=["workouts"])
def log_workout(workout: Any, db=Depends(get_db)) -> Any:
    """Create a new workout entry."""
    # Import the function lazily to avoid import errors when SQLAlchemy is unavailable
    from ...crud.workout import create_workout  # type: ignore
    return create_workout(db, workout)


@router.get("/version", tags=["version"])
def get_version() -> dict[str, str]:
    """Return the current API version."""
    return {"version": "0.1.0"}

# Include sub‑routers for estimates and analytics
router.include_router(estimates_router)
router.include_router(analytics_router)