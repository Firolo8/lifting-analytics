"""
Basic tests for the FastAPI application.
"""

from fastapi.testclient import TestClient

from ..main import app


client = TestClient(app)


def test_root_endpoint():
    """Ensure the root endpoint returns a welcome message."""
    response = client.get("/api/v1/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Lifting Analytics API"}