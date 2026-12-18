"""Pydantic schemas for conversations and messages (Phase 1 contract)."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.conversation import MessageRole
from app.schemas.common import PaginationMeta


class MessageCreate(BaseModel):
    """Schema for creating a message inside a conversation."""

    role: MessageRole = MessageRole.USER
    content: str = Field(min_length=1)
    citations_json: list[dict[str, Any]] = Field(default_factory=list)


class MessageResponse(BaseModel):
    """Schema returned for a persisted conversation message."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: MessageRole
    content: str
    citations_json: list[dict[str, Any]]
    abstained: bool = False
    rag_metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class ConversationCreate(BaseModel):
    """Schema for creating a new research conversation session."""

    title: str = Field(default="Untitled Research Session", min_length=1, max_length=255)
    user_id: uuid.UUID | None = None
    document_scope_ids: list[str] = Field(default_factory=list)


class ConversationUpdate(BaseModel):
    """Schema for updating conversation title and/or document scope."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    document_scope_ids: list[str] | None = Field(default=None)


class ConversationDeleteResponse(BaseModel):
    """Confirmation payload after deleting a conversation and its cascaded messages."""

    deleted: bool
    conversation_id: uuid.UUID


class ConversationResponse(BaseModel):
    """Schema returned for a persisted research conversation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None = None
    title: str
    document_scope_ids: list[str]
    messages: list[MessageResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    """Paginated list of research conversations."""

    items: list[ConversationResponse]
    pagination: PaginationMeta
