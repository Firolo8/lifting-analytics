from datetime import date as _date
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import select, func

from ..models.workout import Workout  # type: ignore
from ..models.set import Set  # type: ignore
from ..models.exercise import Exercise  # type: ignore


def get_workouts(db: Session, limit: int = 200) -> List[dict]:
    """
    Return a flat list of recent logged sets, shaped for the frontend schema.
    Each row corresponds to one set performed on a workout date.
    """
    stmt = (
        select(
            Set.id.label("id"),
            Workout.date.label("date"),
            Exercise.name.label("exercise"),
            func.cast(1, Set.reps.type).label("sets"),
            Set.reps.label("reps"),
            Set.weight.label("weight"),
            Set.rpe.label("rpe"),
        )
        .join(Workout, Set.workout_id == Workout.id)
        .join(Exercise, Set.exercise_id == Exercise.id)
        .order_by(Workout.date.desc(), Set.set_index.asc())
        .limit(limit)
    )
    rows = db.execute(stmt).all()
    return [
        {
            "id": r.id,
            "date": r.date,
            "exercise": r.exercise,
            "sets": int(r.sets),
            "reps": int(r.reps),
            "weight": float(r.weight) if r.weight is not None else 0.0,
            "rpe": float(r.rpe) if r.rpe is not None else None,
        }
        for r in rows
    ]


def create_workout(
    db: Session,
    *,
    date: _date,
    exercise_name: str,
    reps: int,
    weight: float,
    rpe: Optional[float] = None,
) -> dict:
    """
    Minimal inserter: ensures Exercise exists, creates (or finds) a Workout for the date,
    then inserts a single Set (set_index = next index).
    Returns a dict shaped like the read schema.
    """
    ex = db.execute(
        select(Exercise).where(func.lower(Exercise.name) == func.lower(exercise_name))
    ).scalar_one_or_none()
    if not ex:
        ex = Exercise(name=exercise_name)
        db.add(ex)
        db.flush()

    wk = db.execute(select(Workout).where(Workout.date == date)).scalar_one_or_none()
    if not wk:
        wk = Workout(date=date)
        db.add(wk)
        db.flush()

    next_idx = db.execute(
        select(func.coalesce(func.max(Set.set_index), 0) + 1).where(
            (Set.workout_id == wk.id) & (Set.exercise_id == ex.id)
        )
    ).scalar_one()

    s = Set(
        workout_id=wk.id,
        exercise_id=ex.id,
        set_index=next_idx,
        weight=weight,
        reps=reps,
        rpe=rpe,
    )
    db.add(s)
    db.commit()
    db.refresh(s)

    return {
        "id": s.id,
        "date": wk.date,
        "exercise": ex.name,
        "sets": 1,
        "reps": int(s.reps),
        "weight": float(s.weight) if s.weight is not None else 0.0,
        "rpe": float(s.rpe) if s.rpe is not None else None,
    }
