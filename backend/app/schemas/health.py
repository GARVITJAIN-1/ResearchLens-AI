"""Pydantic schemas for the GET /api/health endpoint."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class DatabaseHealth(BaseModel):
    """PostgreSQL connectivity status details."""

    status: Literal["healthy", "unhealthy"]
    connected: bool
    dialect: str
    latency_ms: float | None = None
    error: str | None = None


class HealthResponse(BaseModel):
    """Service health-check response."""

    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    timestamp: datetime
    database: DatabaseHealth
