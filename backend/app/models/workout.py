"""
Workout model definition.

A workout groups multiple sets performed by a user on a given date.  Notes
can be stored to capture contextual information about the session.
"""

from datetime import date

from sqlalchemy import Column, Date, ForeignKey, Integer, String, Index

from .base import Base


class Workout(Base):
    __tablename__ = "workouts"
    __table_args__ = (
        Index("ix_workout_user_date", "user_id", "date"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)
    notes = Column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<Workout id={self.id} date={self.date}>"