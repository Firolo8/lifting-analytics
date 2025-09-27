"""
Analytics endpoints.

Provides aggregated views over workouts, sets, bodyweight and nutrition data.
"""

from datetime import date, datetime
from typing import List, Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, Query
# ``func`` and ``select`` are imported from SQLAlchemy when available.  In
# environments where SQLAlchemy is not installed (e.g. certain unit test
# environments), these will remain ``None`` but the module can still be
# imported.  Functions that use them will fail at runtime if called
# without SQLAlchemy.
try:
    from sqlalchemy import func, select  # type: ignore
except ImportError:  # pragma: no cover
    func = None  # type: ignore
    select = None  # type: ignore
from typing import Any

# Import the database dependency from the top‑level dependencies package.  The
# ``analytics`` module lives under ``app/api/v1``, so we need three dots
# to reach the top‑level ``app`` package.
from ...dependencies.database import get_db
# Models are imported lazily within endpoint functions to avoid import
# errors when SQLAlchemy is unavailable at module import time.
from ...services.one_rm import epley


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/one-rm-timeline")
def one_rm_timeline(
    exercise_id: int,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    db: Any = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Return a timeline of estimated 1RM values per date for an exercise.

    It combines stored estimates from ``one_rep_max_estimates`` with computed
    estimates derived from sets when no stored estimate exists for a date.
    """
    # Import models lazily to avoid import errors when SQLAlchemy is unavailable
    try:
        from ...models.exercise import Exercise  # type: ignore
        from ...models.set import Set  # type: ignore
        from ...models.workout import Workout  # type: ignore
        from ...models.one_rep_max_estimate import OneRepMaxEstimate  # type: ignore
    except Exception:
        raise HTTPException(status_code=500, detail="Database models unavailable")

    # Check exercise exists
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    # Build base query conditions
    conditions = [OneRepMaxEstimate.exercise_id == exercise_id]
    if from_date:
        conditions.append(OneRepMaxEstimate.date >= from_date)
    if to_date:
        conditions.append(OneRepMaxEstimate.date <= to_date)

    # Retrieve stored estimates
    stored = db.query(OneRepMaxEstimate).filter(*conditions).all()
    timeline: Dict[date, Dict[str, Any]] = {}
    for est in stored:
        timeline[est.date] = {
            'date': est.date.isoformat(),
            'value': float(est.median) if est.median is not None else None,
            'source': 'stored',
        }

    # Compute estimates from sets for dates without stored entries
    # Query sets joined to workouts
    set_conditions = [Set.exercise_id == exercise_id]
    if from_date:
        set_conditions.append(Workout.date >= from_date)
    if to_date:
        set_conditions.append(Workout.date <= to_date)
    sets_data = db.query(Workout.date, Set.weight, Set.reps).join(Set, Set.workout_id == Workout.id).filter(*set_conditions).all()
    # Group by date
    grouped: Dict[date, List[tuple]] = {}
    for wdate, weight, reps in sets_data:
        grouped.setdefault(wdate, []).append((float(weight), float(reps)))
    for wdate, sets_list in grouped.items():
        if wdate in timeline:
            continue
        # Compute best estimated 1RM using Epley formula
        ests = [epley(weight, reps) for weight, reps in sets_list if reps > 0]
        if not ests:
            continue
        best = max(ests)
        timeline[wdate] = {
            'date': wdate.isoformat(),
            'value': best,
            'source': 'computed',
        }

    # Sort timeline by date
    result = sorted(timeline.values(), key=lambda x: x['date'])
    return result


@router.get("/volume")
def volume(
    group_by: str = Query('week', enum=['week']),
    exercise_id: Optional[int] = None,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    db: Any = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Return training volume grouped by the specified interval.

    Volume is calculated as weight × reps summed over the period.  Currently
    only grouping by week is supported.
    """
    if group_by != 'week':
        raise HTTPException(status_code=400, detail="Only weekly grouping is supported")
    # Import models lazily to avoid import errors when SQLAlchemy is unavailable
    try:
        from ...models.workout import Workout  # type: ignore
        from ...models.set import Set  # type: ignore
    except Exception:
        raise HTTPException(status_code=500, detail="Database models unavailable")
    # Build query
    query = db.query(
        func.date_trunc('week', Workout.date).label('week_start'),
        func.sum(Set.weight * Set.reps).label('volume')
    ).join(Set, Set.workout_id == Workout.id)
    if exercise_id:
        query = query.filter(Set.exercise_id == exercise_id)
    if from_date:
        query = query.filter(Workout.date >= from_date)
    if to_date:
        query = query.filter(Workout.date <= to_date)
    query = query.group_by(func.date_trunc('week', Workout.date)).order_by(func.date_trunc('week', Workout.date))
    rows = query.all()
    return [
        {
            'week_start': row.week_start.date().isoformat() if isinstance(row.week_start, datetime) else row.week_start.isoformat(),
            'volume': float(row.volume),
        }
        for row in rows
    ]


@router.get("/set-distribution")
def set_distribution(
    exercise_id: Optional[int] = None,
    bins: Optional[str] = None,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    db: Any = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Return a histogram of set weights.

    The ``bins`` parameter can be a comma‑separated list of numeric bin edges
    (e.g. "0,100,200,300").  If omitted, five equal‑sized bins between the
    minimum and maximum weights are used.
    """
    # Import models lazily to avoid import errors when SQLAlchemy is unavailable
    try:
        from ...models.set import Set  # type: ignore
        from ...models.workout import Workout  # type: ignore
    except Exception:
        raise HTTPException(status_code=500, detail="Database models unavailable")
    # Query relevant sets
    query = db.query(Set.weight).join(Workout, Set.workout_id == Workout.id)
    if exercise_id:
        query = query.filter(Set.exercise_id == exercise_id)
    if from_date:
        query = query.filter(Workout.date >= from_date)
    if to_date:
        query = query.filter(Workout.date <= to_date)
    weights = [float(w[0]) for w in query.all() if w[0] is not None]
    if not weights:
        return []
    min_w, max_w = min(weights), max(weights)
    # Determine bin edges
    if bins:
        try:
            edges = [float(x) for x in bins.split(',')]
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid bins format")
    else:
        step = (max_w - min_w) / 5.0
        edges = [min_w + i * step for i in range(6)]
    # Build counts
    counts = []
    for start, end in zip(edges[:-1], edges[1:]):
        count = sum(1 for w in weights if start <= w < end)
        counts.append({
            'bin_start': start,
            'bin_end': end,
            'count': count,
        })
    return counts


@router.get("/bw-calories-overlay")
def bw_calories_overlay(
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    user_id: Optional[int] = None,
    db: Any = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Return bodyweight and calorie intake over time.

    For each date where bodyweight or nutrition entries exist, returns the
    recorded bodyweight (kg) and calories.  If ``user_id`` is omitted, all
    entries are aggregated; otherwise only the specified user's data is
    included.
    """
    # Import models lazily to avoid import errors when SQLAlchemy is unavailable
    try:
        from ...models.bodyweight_entry import BodyweightEntry  # type: ignore
        from ...models.nutrition_entry import NutritionEntry  # type: ignore
    except Exception:
        raise HTTPException(status_code=500, detail="Database models unavailable")
    # Fetch bodyweight entries
    bw_query = db.query(BodyweightEntry).filter()
    if user_id:
        bw_query = bw_query.filter(BodyweightEntry.user_id == user_id)
    if from_date:
        bw_query = bw_query.filter(BodyweightEntry.date >= from_date)
    if to_date:
        bw_query = bw_query.filter(BodyweightEntry.date <= to_date)
    bw_entries = {e.date: float(e.bodyweight_kg) for e in bw_query.all()}
    # Fetch nutrition entries
    nut_query = db.query(NutritionEntry).filter()
    if user_id:
        nut_query = nut_query.filter(NutritionEntry.user_id == user_id)
    if from_date:
        nut_query = nut_query.filter(NutritionEntry.date >= from_date)
    if to_date:
        nut_query = nut_query.filter(NutritionEntry.date <= to_date)
    nut_entries = {e.date: e.calories for e in nut_query.all()}
    # Combine dates
    dates = sorted(set(bw_entries.keys()) | set(nut_entries.keys()))
    result = []
    for d in dates:
        result.append({
            'date': d.isoformat(),
            'bodyweight_kg': bw_entries.get(d),
            'calories': nut_entries.get(d),
        })
    return result