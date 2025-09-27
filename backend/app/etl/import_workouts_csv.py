"""
CLI script to import workout CSVs into the database.

This script reads workout sessions, exercises and sets from CSV files
located in the provided data directory and populates the relational
database.  It is idempotent: running it multiple times will not
duplicate existing rows thanks to unique constraints and checks.

Usage:
    python -m app.etl.import_workouts_csv --data-dir ./data --user-id 1
"""

from __future__ import annotations

import argparse
import csv
import os
from decimal import Decimal
from datetime import datetime
from typing import Dict, Tuple

from sqlalchemy import create_engine, select
import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    Base,
    User,
    Exercise,
    Workout,
    Set,
)


def parse_date(raw: str) -> datetime.date:
    """Parse dates in M/D format assuming the current year if necessary."""
    raw = raw.strip()
    if not raw:
        return None  # type: ignore[return-value]
    # If input already has year (e.g. 2025-05-09), let fromisoformat handle
    if len(raw.split("-")) == 3:
        return datetime.fromisoformat(raw).date()
    # Otherwise assume current year (from config) is 2025
    # Format like 5/9 or 05/09
    try:
        dt = datetime.strptime(raw, "%m/%d")
    except ValueError:
        dt = datetime.strptime(raw, "%m/%d/%y")  # fallback
    return dt.replace(year=datetime.now().year).date()


def import_data(data_dir: str, user_id: int, session: Session) -> None:
    """Import workouts, exercises and sets from CSV files for a given user."""

    # Ensure user exists
    user = session.get(User, user_id)
    if not user:
        user = User(id=user_id, display_name=f"User {user_id}")
        session.add(user)
        session.commit()

    # File names may include numbers like (1).csv; find appropriate files
    def find_file(prefix: str) -> str:
        for fname in os.listdir(data_dir):
            if fname.startswith(prefix) and fname.endswith(".csv"):
                return os.path.join(data_dir, fname)
        raise FileNotFoundError(f"No CSV file starting with {prefix} found in {data_dir}")

    sessions_path = find_file("workout_sessions")
    exercises_path = find_file("workout_exercises")
    sets_path = find_file("workout_sets_improved")

    # Parse sessions
    sessions: Dict[str, datetime.date] = {}
    with open(sessions_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            sid = row["session_id"].strip()
            # Determine date using iso column if present, fallback to raw
            date_str = (row.get("date_iso_assumed_2025") or "").strip()
            if not date_str:
                date_str = row.get("date_raw", "").strip()
            if not date_str:
                continue
            try:
                date_obj = parse_date(date_str)
            except Exception:
                continue
            sessions[sid] = date_obj

    # Create workouts for each session
    session_id_map: Dict[str, int] = {}
    for sid, wdate in sessions.items():
        # Check if workout exists for user/date; if not create
        existing = session.execute(
            select(Workout).where(Workout.user_id == user_id, Workout.date == wdate)
        ).scalars().first()
        if existing:
            session_id_map[sid] = existing.id
            continue
        workout = Workout(user_id=user_id, date=wdate, notes=None)
        session.add(workout)
        session.commit()
        session_id_map[sid] = workout.id

    # Parse and upsert exercises
    # Mapping from (session_id, exercise_id_str) -> exercise_name_norm
    exercise_map: Dict[Tuple[str, str], str] = {}
    with open(exercises_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            sid = row["session_id"].strip()
            ex_id = row["exercise_id"].strip()
            name_norm = row.get("exercise_name_norm") or row.get("exercise_name")
            name_norm = name_norm.strip()
            exercise_map[(sid, ex_id)] = name_norm
            # Upsert exercise by (user_id, lower(name_norm))
            existing = session.execute(
                select(Exercise).where(
                    Exercise.user_id == user_id,
                    sa.func.lower(Exercise.name) == name_norm.lower(),
                )
            ).scalars().first()
            if not existing:
                exercise = Exercise(user_id=user_id, name=name_norm, category=None, equipment=None, is_bodyweight=False)
                session.add(exercise)
                session.commit()

    # Build exercise name -> id mapping (case-insensitive)
    exercise_name_to_id: Dict[str, int] = {}
    exercises = session.execute(
        select(Exercise).where(Exercise.user_id == user_id)
    ).scalars().all()
    for ex in exercises:
        exercise_name_to_id[ex.name.lower()] = ex.id

    # Insert sets
    with open(sets_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        # Track set indices per workout/exercise
        counters: Dict[Tuple[int, int], int] = {}
        for row in reader:
            sid = row["session_id"].strip()
            ex_id_str = row.get("exercise_id", "").strip()
            # Determine exercise name
            ex_name = None
            if (sid, ex_id_str) in exercise_map:
                ex_name = exercise_map[(sid, ex_id_str)]
            else:
                ex_name = row.get("exercise_name", "").strip()
            if not ex_name:
                continue
            ex_key = ex_name.lower()
            exercise_id = exercise_name_to_id.get(ex_key)
            if not exercise_id:
                # fallback: create new exercise
                exercise = Exercise(user_id=user_id, name=ex_name, category=None, equipment=None, is_bodyweight=False)
                session.add(exercise)
                session.commit()
                exercise_id = exercise.id
                exercise_name_to_id[ex_key] = exercise_id

            # Determine workout_id
            workout_id = session_id_map.get(sid)
            if not workout_id:
                continue

            key = (workout_id, exercise_id)
            set_idx = counters.get(key, 0) + 1
            counters[key] = set_idx

            # Parse weight and reps
            weight_str = row.get("weight", "").strip()
            reps_str = row.get("reps", "").strip()
            weight: Decimal
            reps: Decimal
            try:
                weight = Decimal(weight_str) if weight_str else Decimal(0)
            except Exception:
                weight = Decimal(0)
            # Reps may be fractional (e.g. 5.5)
            try:
                reps = Decimal(reps_str) if reps_str else Decimal(0)
            except Exception:
                # attempt to parse from reps_raw
                rr = row.get("reps_raw", "")
                rr_clean = ''.join(ch for ch in rr if ch.isdigit() or ch == '.')
                try:
                    reps = Decimal(rr_clean) if rr_clean else Decimal(0)
                except Exception:
                    reps = Decimal(0)

            # Compose notes
            notes_parts = []
            if row.get("notes"):
                notes_parts.append(row["notes"].strip())
            if row.get("line"):
                # include raw line for context
                notes_parts.append(row["line"].strip())
            # mark weight_each_dumbbell if true
            if row.get("weight_each_dumbbell") and row["weight_each_dumbbell"].strip().lower() == "true":
                notes_parts.append("each dumbbell")
            notes = " | ".join(notes_parts) if notes_parts else None

            # Check for existing set to avoid duplicates
            existing = session.execute(
                select(Set).where(
                    Set.workout_id == workout_id,
                    Set.exercise_id == exercise_id,
                    Set.set_index == set_idx,
                    Set.weight == weight,
                    Set.reps == reps,
                )
            ).scalars().first()
            if existing:
                continue

            workout_set = Set(
                workout_id=workout_id,
                exercise_id=exercise_id,
                set_index=set_idx,
                weight=weight,
                reps=reps,
                rpe=None,
                side=None,
                notes=notes,
            )
            session.add(workout_set)
        # commit once at end for performance
        session.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import workout CSVs into database")
    parser.add_argument("--data-dir", required=True, help="Directory containing workout CSV files")
    parser.add_argument("--user-id", type=int, required=True, help="User ID to assign workouts to")
    args = parser.parse_args()

    settings = get_settings()
    # Create a new engine and session factory for CLI usage
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        import_data(args.data_dir, args.user_id, session)
    print("ETL import completed successfully.")


if __name__ == "__main__":
    main()