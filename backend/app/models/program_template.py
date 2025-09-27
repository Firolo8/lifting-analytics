"""
Program template model.

Defines reusable program templates that belong to a user.  Each template
can have multiple associated exercises (see ``ProgramTemplateExercise``).
"""

from sqlalchemy import Column, ForeignKey, Integer, String

from .base import Base


class ProgramTemplate(Base):
    __tablename__ = "program_templates"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    notes = Column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<ProgramTemplate id={self.id} name={self.name!r}>"