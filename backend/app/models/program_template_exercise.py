"""
Program template exercise model.

Represents an exercise within a program template.  It stores the order
within the template, number of sets, reps prescription and other
training parameters.
"""

from sqlalchemy import Column, ForeignKey, Integer, String

from .base import Base


class ProgramTemplateExercise(Base):
    __tablename__ = "program_template_exercises"

    id = Column(Integer, primary_key=True)
    template_id = Column(Integer, ForeignKey("program_templates.id"), nullable=False)
    order_index = Column(Integer, nullable=False)
    exercise_name = Column(String, nullable=False)
    sets = Column(Integer, nullable=False)
    reps = Column(String, nullable=False)
    rpe_target = Column(String, nullable=True)
    percent_of_e1rm = Column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<ProgramTemplateExercise id={self.id} exercise_name={self.exercise_name!r}>"