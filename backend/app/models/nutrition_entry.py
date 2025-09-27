"""
Nutrition entry model.

Stores daily nutritional intake.  A unique constraint ensures only one
entry per user per date.
"""

from datetime import date

from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, UniqueConstraint

from .base import Base


class NutritionEntry(Base):
    __tablename__ = "nutrition_entries"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_nutrition_user_date"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)
    calories = Column(Integer, nullable=False)
    protein_g = Column(Numeric, nullable=True)
    carbs_g = Column(Numeric, nullable=True)
    fat_g = Column(Numeric, nullable=True)

    def __repr__(self) -> str:
        return f"<NutritionEntry user_id={self.user_id} date={self.date} calories={self.calories}>"