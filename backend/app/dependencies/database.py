"""
Database dependency for FastAPI routes.

Re-exporting the session provider here helps decouple API modules from
the lower-level database utilities.  If you need to swap out the
database layer in the future (e.g., for unit tests), override the
dependency here.
"""

from ..core.database import get_db

__all__ = ["get_db"]