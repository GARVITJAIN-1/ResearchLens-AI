"""Service layer for system and database health checks."""

from app.core.config import Settings
from app.database.session import check_database_health
from app.schemas.health import DatabaseHealth, HealthResponse
from app.utils.time import utc_now


def get_health_status(settings: Settings) -> HealthResponse:
    """Inspect application and PostgreSQL health and return a structured status payload."""
    db_result = check_database_health()
    db_health = DatabaseHealth(
        status="healthy" if db_result.connected else "unhealthy",
        connected=db_result.connected,
        dialect=db_result.dialect,
        latency_ms=db_result.latency_ms,
        error=db_result.error,
    )

    overall_status = "ok" if db_result.connected else "degraded"

    return HealthResponse(
        status=overall_status,
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        timestamp=utc_now(),
        database=db_health,
    )
