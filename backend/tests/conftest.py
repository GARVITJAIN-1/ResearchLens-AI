"""Pytest fixtures for ResearchLens AI backend tests."""

from collections.abc import Generator

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.database.session import reset_engine
from app.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    """Isolated settings configured with an in-memory SQLite database."""
    return Settings(
        APP_NAME="ResearchLens AI Test",
        APP_ENV="test",
        APP_VERSION="0.1.0-test",
        LOG_LEVEL="WARNING",
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        CORS_ORIGINS=["http://localhost:3000"],
    )


@pytest.fixture
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """FastAPI TestClient backed by isolated test settings."""
    reset_engine()
    app = create_app(settings_override=test_settings)
    with TestClient(app) as test_client:
        yield test_client
    reset_engine()
