"""
Application configuration utilities.

This module centralises configuration, reading values from environment
variables or providing sensible defaults.  For a production deployment
you should replace defaults with environment-specific values.
"""

from functools import lru_cache
"""
Application configuration utilities.

This module provides a ``Settings`` class that reads configuration
from environment variables.  It attempts to import ``BaseSettings`` from
``pydantic`` (for Pydantic v1.x) or ``pydantic_settings`` (for Pydantic
v2.x).  If neither is available, a minimal fallback class is used that
reads values directly from the environment.
"""

import os
from functools import lru_cache
from typing import Optional

try:
    # Try Pydantic v1.x
    from pydantic import BaseSettings  # type: ignore
except Exception:
    try:
        # Try Pydantic v2.x external package
        from pydantic_settings import BaseSettings  # type: ignore
    except Exception:
        # Fallback: define a minimal BaseSettings that reads from environment
        class BaseSettings:  # type: ignore
            """Fallback settings when Pydantic is unavailable.

            This minimal implementation reads attributes from environment
            variables and uses defaults defined on the class.  It does not
            perform type validation.
            """

            def __init__(self, **kwargs):
                for field, default in self.__class__.__dict__.items():
                    if field.startswith('_') or callable(default):
                        continue
                    env_name = field.upper()
                    value = os.getenv(env_name, default)
                    setattr(self, field, value)

            class Config:
                env_prefix = ""
                env_file = ".env"
                env_file_encoding = "utf-8"



from typing import Optional


class Settings(BaseSettings):
    """Holds configuration values pulled from environment variables."""

    # SQLAlchemy database URL
    database_url: str = "sqlite:///./test.db"
    # Comma-separated list of origins allowed for CORS (e.g. "http://localhost:5173,http://localhost:3000")
    allowed_origins: Optional[str] = None

    class Config:
        env_prefix = ""
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Return a cached instance of the Settings object."""
    return Settings()