"""
CRUD operations for the Workout model.

Separating database logic into a CRUD module helps keep the API routes
lightweight and easier to test.  Additional functions (update, delete) can
be added here as needed.
"""

try:
    from sqlalchemy.orm import Session  # type: ignore
except ImportError:
    # Define a dummy Session class when SQLAlchemy is unavailable.  This
    # allows the module to be imported in environments without SQLAlchemy.
    class Session:  # type: ignore
        pass

from ..models.workout import Workout
from ..schemas.workout import WorkoutCreate


def get_workouts(db: Session) -> list[Workout]:
    """Return all workouts from the database."""
    return db.query(Workout).all()


def create_workout(db: Session, workout_in: WorkoutCreate) -> Workout:
    """Create a workout entry in the database."""
    workout = Workout(**workout_in.dict())
    db.add(workout)
    db.commit()
    db.refresh(workout)
    return workout