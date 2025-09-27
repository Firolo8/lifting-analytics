"""
One-rep max estimate model.

Stores estimated 1RM values calculated using various formulas for a
particular exercise on a specific date.  The ``source_set_id`` points
back to the originating set if known.
"""

from datetime import date

from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric

from .base import Base


class OneRepMaxEstimate(Base):
    __tablename__ = "one_rep_max_estimates"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    date = Column(Date, nullable=False)
    epley = Column(Numeric, nullable=True)
    brzycki = Column(Numeric, nullable=True)
    lombardi = Column(Numeric, nullable=True)
    median = Column(Numeric, nullable=True)
    source_set_id = Column(Integer, ForeignKey("sets.id"), nullable=True)

    def __repr__(self) -> str:
        return (
            f"<OneRepMaxEstimate id={self.id} exercise_id={self.exercise_id} date={self.date}>"
        )