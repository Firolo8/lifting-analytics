"""
Exercise model definition.

Exercises can be global (``user_id`` is ``NULL``) or user-specific.  A
uniqueness constraint on ``(user_id, name)`` ensures that users can’t
accidentally create duplicate entries.  The ``is_bodyweight`` flag
indicates exercises where no external load is used.
"""

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    ForeignKey,
    UniqueConstraint,
)

from .base import Base


class Exercise(Base):
    __tablename__ = "exercises"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_exercise_user_name"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=True)
    equipment = Column(String, nullable=True)
    is_bodyweight = Column(Boolean, nullable=False, default=False)

    def __repr__(self) -> str:
        return f"<Exercise id={self.id} name={self.name!r}>"