"""
Endpoints for estimating one‑rep maxes and storing estimates.
"""

from datetime import date
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
# Avoid importing ``Session`` at module import time when SQLAlchemy may not be
# installed.  Instead, annotate the dependency parameter as ``Any``.
from typing import Any

# Import the database dependency from the top‑level dependencies package.  The
# ``estimates`` module lives under ``app/api/v1``, so we need three dots
# to reach the top‑level ``app`` package.
from ...dependencies.database import get_db
# Models are imported lazily within the endpoint function to avoid import
# errors when SQLAlchemy is unavailable at module import time.
from ...services.one_rm import estimate_all

router = APIRouter(prefix="/estimates", tags=["estimates"])


class OneRMEstimateRequest(BaseModel):
    exercise_id: int = Field(..., description="ID of the exercise")
    weight: float = Field(..., description="Weight lifted")
    reps: float = Field(..., description="Number of repetitions performed")
    rpe: Optional[float] = Field(None, description="Rate of perceived exertion (optional)")
    formulas: Optional[List[str]] = Field(
        None, description="Specific formulas to compute (default: all)"
    )


@router.post("/one-rm")
def estimate_one_rm(request: OneRMEstimateRequest, db: Any = Depends(get_db)):
    """Estimate 1RM values and persist the results."""
    # Import models lazily to avoid import errors when SQLAlchemy is unavailable
    try:
        from ...models.exercise import Exercise  # type: ignore
        from ...models.one_rep_max_estimate import OneRepMaxEstimate  # type: ignore
    except Exception as exc:
        # If the models cannot be imported (likely because SQLAlchemy is not installed),
        # raise an HTTP exception indicating that the operation is unsupported.
        raise HTTPException(status_code=500, detail="Database models unavailable")

    # Validate exercise exists and derive user_id
    exercise = db.query(Exercise).filter(Exercise.id == request.exercise_id).first()
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")
    if exercise.user_id is None:
        raise HTTPException(
            status_code=400,
            detail="Exercise is global; cannot determine user_id for estimate",
        )

    estimates = estimate_all(
        weight=request.weight,
        reps=request.reps,
        rpe=request.rpe,
        formulas=request.formulas,
    )

    # Persist into one_rep_max_estimates
    orm = OneRepMaxEstimate(
        user_id=exercise.user_id,
        exercise_id=request.exercise_id,
        date=date.today(),
        epley=estimates["formulas"].get("epley"),
        brzycki=estimates["formulas"].get("brzycki"),
        lombardi=estimates["formulas"].get("lombardi"),
        median=estimates["median"],
        source_set_id=None,
    )
    db.add(orm)
    db.commit()
    db.refresh(orm)

    return estimates