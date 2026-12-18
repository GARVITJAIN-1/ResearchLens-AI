"""Shared Pydantic schemas for error envelopes and pagination."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Structured error descriptor returned by global exception handlers."""

    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """Top-level error response envelope."""

    error: ErrorDetail
    request_id: str | None = None
    timestamp: datetime


class PaginationMeta(BaseModel):
    """Pagination metadata for list endpoints."""

    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
