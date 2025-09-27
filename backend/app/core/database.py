"""
Database session and engine configuration.

This module sets up the SQLAlchemy engine using the `DATABASE_URL` from the
environment.  It provides a session factory that can be used as a FastAPI
dependency.
"""

"""
Database session and engine configuration with a graceful fallback.

This module attempts to import SQLAlchemy.  If SQLAlchemy is not available
(for example, in a stripped‑down execution environment used for unit testing),
dummy classes and functions are defined so that the rest of the application
can still be imported without raising ImportError.  In such cases, any
database‑dependent functionality will not work and will raise at runtime.
"""

try:
    from sqlalchemy import create_engine  # type: ignore
    from sqlalchemy.orm import sessionmaker, Session  # type: ignore
except ImportError:  # pragma: no cover
    # Define minimal stand‑ins so that imports succeed.  These do not
    # provide any actual database functionality.  Attempting to use them
    # will result in runtime errors.
    create_engine = None  # type: ignore
    def sessionmaker(*args, **kwargs):  # type: ignore
        def _noop_session():  # type: ignore
            raise RuntimeError("SQLAlchemy is not installed; cannot create sessions")
        return _noop_session

    class Session:  # type: ignore
        pass

from .config import get_settings


def _create_engine():
    """Create the SQLAlchemy engine.

    If SQLAlchemy is unavailable (i.e. ``create_engine`` is ``None``),
    returns ``None``.  This allows the application to be imported in
    environments without SQLAlchemy (e.g. during limited unit tests).
    """
    settings = get_settings()
    if create_engine is None:
        return None
    return create_engine(settings.database_url, pool_pre_ping=True)


# Single engine instance reused across sessions.  If SQLAlchemy is not
# available, ``engine`` will be ``None``.
engine = _create_engine()

# Session factory.  When SQLAlchemy is unavailable this will be a no‑op
# factory that raises at call time.
if create_engine is None:
    # ``sessionmaker`` in this case returns a function that will raise
    SessionLocal = sessionmaker()
else:
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """FastAPI dependency that provides a database session.

    Yields a SQLAlchemy Session and ensures it is closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()