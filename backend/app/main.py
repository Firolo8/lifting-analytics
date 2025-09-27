"""
Entry point for the FastAPI application.

This module creates the FastAPI instance, registers routers and configures
middleware.  Additional API versions can be mounted under `/api`.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.v1.routes import router as api_v1_router
from .core.config import get_settings


def get_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(title="Lifting Analytics API", version="0.1.0")

    # Configure CORS
    allowed_origins: list[str] = []
    if settings.allowed_origins:
        allowed_origins = [origin.strip() for origin in settings.allowed_origins.split(",")]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    application.include_router(api_v1_router, prefix="/api/v1")

    @application.get("/healthz", tags=["health"])
    def health_check() -> dict[str, str]:
        """Basic health check endpoint."""
        return {"status": "ok"}

    return application


app = get_application()