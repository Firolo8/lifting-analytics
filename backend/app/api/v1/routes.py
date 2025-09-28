from __future__ import annotations

from fastapi import APIRouter, Depends, Body

from ...dependencies.database import get_db
from ...schemas.workout import WorkoutCreate, WorkoutRead

# Sub-routers
from .estimates import router as estimates_router
from .analytics import router as analytics_router

router = APIRouter()

@router.get("/", tags=["root"])
def read_root() -> dict[str, str]:
    return {"message": "Welcome to the Lifting Analytics API"}

@router.get("/version", tags=["version"])
def get_version() -> dict[str, str]:
    return {"version": "0.1.0"}

# mount sub-routers
router.include_router(estimates_router)
router.include_router(analytics_router)

@router.get("/workouts", tags=["workouts"], response_model=list[WorkoutRead])
def list_workouts(db=Depends(get_db)) -> list[WorkoutRead]:
    from ...crud.workout import get_workouts  # lazy import to avoid cycles
    return get_workouts(db)

@router.post("/workouts", tags=["workouts"], response_model=WorkoutRead)
def log_workout(workout: WorkoutCreate = Body(...), db=Depends(get_db)) -> WorkoutRead:
    from ...crud.workout import create_workout  # lazy import to avoid cycles
    return create_workout(
        db,
        date=workout.date,
        exercise_name=workout.exercise,
        reps=workout.reps,
        weight=workout.weight,
        rpe=workout.rpe)
