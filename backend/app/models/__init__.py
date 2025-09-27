"""Aggregate model metadata for Alembic's auto-generation."""

"""Import all model classes so that Alembic can discover them.

The ``Base`` is also imported here to provide a single metadata collection
across the application.
"""

from .base import Base  # noqa: F401

from .user import User  # noqa: F401
from .exercise import Exercise  # noqa: F401
from .workout import Workout  # noqa: F401
from .set import Set  # noqa: F401
from .bodyweight_entry import BodyweightEntry  # noqa: F401
from .nutrition_entry import NutritionEntry  # noqa: F401
from .program_template import ProgramTemplate  # noqa: F401
from .program_template_exercise import ProgramTemplateExercise  # noqa: F401
from .one_rep_max_estimate import OneRepMaxEstimate  # noqa: F401