"""
Set model definition.

Each row represents a single set performed in a workout for a given exercise.
The composite unique constraint helps prevent accidental duplicate entries.
"""

from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    Numeric,
    String,
    Index,
    UniqueConstraint,
)

from .base import Base


class Set(Base):
    __tablename__ = "sets"
    __table_args__ = (
        Index("ix_set_exercise_workout", "exercise_id", "workout_id"),
        UniqueConstraint(
            "workout_id",
            "exercise_id",
            "set_index",
            "weight",
            "reps",
            name="uq_set_workout_exercise_index_weight_reps",
        ),
    )

    id = Column(Integer, primary_key=True)
    workout_id = Column(Integer, ForeignKey("workouts.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    set_index = Column(Integer, nullable=False)
    weight = Column(Numeric, nullable=False)
    weight_unit = Column(String, nullable=False, default="lb")
    reps = Column(Numeric, nullable=False)
    rpe = Column(Numeric, nullable=True)
    side = Column(String, nullable=True)
    notes = Column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<Set id={self.id} workout_id={self.workout_id} exercise_id={self.exercise_id}>"