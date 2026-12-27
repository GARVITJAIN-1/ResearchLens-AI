"""Unit tests for the GET /api/health endpoint, CORS, and error handling."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import ResourceNotFoundError
from app.database.session import DatabaseHealthResult
from app.main import create_app


def test_health_endpoint_healthy_database(client: TestClient, monkeypatch) -> None:
    """GET /api/health returns ok status and database metrics when DB is reachable."""
    monkeypatch.setattr(
        "app.services.health_service.check_database_health",
        lambda: DatabaseHealthResult(connected=True, dialect="postgresql", latency_ms=1.25),
    )

    response = client.get("/api/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ResearchLens AI Test"
    assert payload["environment"] == "test"
    assert payload["database"]["status"] == "healthy"
    assert payload["database"]["connected"] is True
    assert payload["database"]["dialect"] == "postgresql"
    assert payload["database"]["latency_ms"] == 1.25
    assert payload["database"]["error"] is None


def test_health_endpoint_degraded_when_database_unreachable(client: TestClient, monkeypatch) -> None:
    """GET /api/health degrades gracefully without crashing when DB is offline."""
    monkeypatch.setattr(
        "app.services.health_service.check_database_health",
        lambda: DatabaseHealthResult(
            connected=False,
            dialect="postgresql",
            error="OperationalError",
        ),
    )

    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"]["status"] == "unhealthy"
    assert payload["database"]["connected"] is False
    assert payload["database"]["error"] == "OperationalError"


def test_cors_headers_allow_local_frontend(client: TestClient) -> None:
    """CORS middleware allows requests from the configured Next.js origin."""
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_allows_origin_when_configured_with_trailing_slash(test_settings: Settings) -> None:
    """Trailing slashes in CORS_ORIGINS are normalized so browser Origin headers match cleanly."""
    normalized_settings = test_settings.model_copy(
        update={
            "CORS_ORIGINS": Settings(
                _env_file=None,
                CORS_ORIGINS="https://researchlens-ai-zbkv.onrender.com/",
            ).CORS_ORIGINS
        }
    )
    app = create_app(settings_override=normalized_settings)

    with TestClient(app) as local_client:
        response = local_client.get(
            "/api/health",
            headers={"Origin": "https://researchlens-ai-zbkv.onrender.com"},
        )

    assert response.status_code == 200
    assert (
        response.headers.get("access-control-allow-origin")
        == "https://researchlens-ai-zbkv.onrender.com"
    )


def test_structured_error_envelope_on_app_error(test_settings: Settings) -> None:
    """AppError subclasses produce the standardized JSON ErrorResponse envelope."""
    app = create_app(settings_override=test_settings)

    @app.get("/api/_test-not-found")
    def trigger_not_found() -> None:
        raise ResourceNotFoundError("Paper not found", details={"document_id": "abc"})

    with TestClient(app) as local_client:
        response = local_client.get("/api/_test-not-found")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["message"] == "Paper not found"
    assert body["error"]["details"] == {"document_id": "abc"}
    assert "timestamp" in body


def test_validation_error_returns_structured_422(test_settings: Settings) -> None:
    """Query/body validation failures return the standardized VALIDATION_ERROR envelope."""
    app = create_app(settings_override=test_settings)

    @app.get("/api/_test-validate")
    def trigger_validation(limit: int) -> dict[str, int]:
        return {"limit": limit}

    with TestClient(app) as local_client:
        response = local_client.get("/api/_test-validate?limit=not-an-int")

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Request validation failed"
    assert isinstance(body["error"]["details"], list)


def test_unexpected_exception_returns_500_envelope(test_settings: Settings) -> None:
    """Unhandled exceptions return a sanitized 500 JSON envelope without leaking traces."""
    app = create_app(settings_override=test_settings)

    @app.get("/api/_test-crash")
    def trigger_crash() -> None:
        raise RuntimeError("sensitive internal detail")

    with TestClient(app, raise_server_exceptions=False) as local_client:
        response = local_client.get("/api/_test-crash")

    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive internal detail" not in response.text


def test_unknown_route_returns_structured_404(client: TestClient) -> None:
    """Unmatched routes return the standardized HTTP_404 ErrorResponse envelope."""
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "HTTP_404"
    assert body["error"]["message"] == "Not Found"


def test_structured_json_request_logging(client: TestClient, caplog) -> None:
    """HTTP middleware emits structured logs with method, path, status_code, and duration."""
    with caplog.at_level("INFO"):
        response = client.get("/api/health", headers={"X-Request-ID": "audit-req-123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "audit-req-123"
    http_records = [r for r in caplog.records if r.message == "HTTP request processed"]
    assert len(http_records) >= 1
    extra = getattr(http_records[-1], "extra_fields", {})
    assert extra["method"] == "GET"
    assert extra["path"] == "/api/health"
    assert extra["status_code"] == 200
    assert isinstance(extra["duration_ms"], float)
