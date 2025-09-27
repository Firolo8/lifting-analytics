"""Base class for SQLAlchemy models.

All models in the application should inherit from ``Base``.  This module
centralises the declarative base so that Alembic can import metadata from
a single location.
"""

"""
Declarative base for SQLAlchemy models.

This module defines a ``Base`` class used by all SQLAlchemy models.  If
SQLAlchemy is not installed, a dummy ``Base`` is defined instead.  This
allows the models package to be imported in environments without
SQLAlchemy (e.g. during certain tests).  Actual database operations
require SQLAlchemy to be installed.
"""

try:
    from sqlalchemy.orm import declarative_base  # type: ignore

    Base = declarative_base()
except ImportError:  # pragma: no cover
    # Define a minimal stand‑in for ``Base`` when SQLAlchemy is unavailable.
    class DummyBase:
        metadata = None

    Base = DummyBase()