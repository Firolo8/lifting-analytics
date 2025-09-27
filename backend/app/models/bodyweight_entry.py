"""
Bodyweight entry model.

Stores daily bodyweight measurements in kilograms.  A unique constraint
ensures only one entry per user per date.
"""

from datetime import date

from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, UniqueConstraint

from .base import Base


class BodyweightEntry(Base):
    __tablename__ = "bodyweight_entries"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_bodyweight_user_date"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)
    bodyweight_kg = Column(Numeric, nullable=False)

    def __repr__(self) -> str:
        return f"<BodyweightEntry user_id={self.user_id} date={self.date} weight={self.bodyweight_kg}>"