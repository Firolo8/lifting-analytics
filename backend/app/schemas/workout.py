"""
Pydantic schemas for workout models.

These classes define the shape of request and response bodies exposed by
the API. They are separate from SQLAlchemy models to decouple the
persistence layer from the public interface.
"""

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class WorkoutBase(BaseModel):
    date: date
    exercise: str = Field(..., description="Name of the exercise performed")
    sets: int = Field(..., ge=1, description="Number of sets completed")
    reps: int = Field(..., ge=1, description="Number of repetitions per set")
    weight: float = Field(..., ge=0, description="Weight used for the exercise")
    rpe: Optional[float] = Field(
        None, ge=0.0, le=10.0, description="Rate of perceived exertion (0–10)"
    )


class WorkoutCreate(WorkoutBase):
    """Schema for creating a new workout."""
    pass


class WorkoutRead(WorkoutBase):
    """Schema for reading an existing workout."""
    id: int

    # Pydantic v2 replacement for `class Config: orm_mode = True`
    model_config = ConfigDict(from_attributes=True)

