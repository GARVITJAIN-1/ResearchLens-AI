"""Conversation persistence, document scope authorization, and history service."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone
import logging
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    DatabaseConnectionError,
    ResourceNotFoundError,
)
from app.models.conversation import Conversation, Message, MessageRole
from app.models.document import Document, EmbeddingStatus, ProcessingStatus
from app.rag.prompts import ChatHistoryTurn
from app.schemas.common import PaginationMeta
from app.schemas.conversation import (
    ConversationCreate,
    ConversationListResponse,
    ConversationResponse,
)

logger = logging.getLogger(__name__)


def parse_document_scope_ids(raw_ids: Sequence[uuid.UUID | str]) -> list[uuid.UUID]:
    """Parse and deduplicate UUID document identifiers while preserving order."""
    parsed: list[uuid.UUID] = []
    seen: set[uuid.UUID] = set()
    for raw in raw_ids:
        raw_str = str(raw).strip()
        try:
            doc_uuid = raw if isinstance(raw, uuid.UUID) else uuid.UUID(raw_str)
        except ValueError as exc:
            raise BadRequestError(
                f"Invalid document UUID in scope: '{raw_str}'.",
                code="INVALID_DOCUMENT_ID",
                details={"document_id": raw_str},
            ) from exc
        if doc_uuid not in seen:
            seen.add(doc_uuid)
            parsed.append(doc_uuid)
    return parsed


class ConversationService:
    """Service managing research conversations, document scopes, and atomic turn persistence."""

    def validate_document_scope(
        self,
        *,
        db: Session,
        document_ids: Sequence[uuid.UUID | str],
        actor_user_id: uuid.UUID | None = None,
        require_embedded: bool = True,
    ) -> list[uuid.UUID]:
        """Verify every requested document exists, belongs to actor, and is eligible."""
        unique_ids = parse_document_scope_ids(document_ids)
        if not unique_ids:
            return []

        try:
            rows = list(
                db.scalars(
                    select(Document)
                    .where(Document.id.in_(unique_ids))
                    .where(Document.owner_id == actor_user_id)
                ).all()
            )
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                "Failed to validate document scope against PostgreSQL.",
                details={"error_type": type(exc).__name__},
            ) from exc

        by_id = {doc.id: doc for doc in rows}
        missing_or_unauthorized = [str(uid) for uid in unique_ids if uid not in by_id]
        if missing_or_unauthorized:
            raise ResourceNotFoundError(
                "One or more documents in scope were not found.",
                details={"missing_document_ids": missing_or_unauthorized},
            )

        for uid in unique_ids:
            doc = by_id[uid]
            if doc.processing_status != ProcessingStatus.COMPLETED:
                raise ConflictError(
                    f"Document '{doc.id}' has not completed ingestion ({doc.processing_status}).",
                    code="DOCUMENT_NOT_INGESTED",
                    details={"document_id": str(doc.id), "processing_status": doc.processing_status},
                )
            if require_embedded and doc.embedding_status != EmbeddingStatus.COMPLETED:
                raise ConflictError(
                    f"Document '{doc.id}' has not completed embedding ({doc.embedding_status}).",
                    code="DOCUMENT_NOT_EMBEDDED",
                    details={"document_id": str(doc.id), "embedding_status": doc.embedding_status},
                )

        return unique_ids

    def list_eligible_document_ids(
        self,
        *,
        db: Session,
        actor_user_id: uuid.UUID | None = None,
        require_embedded: bool = True,
    ) -> list[uuid.UUID]:
        """Return all authorized, eligible document IDs for unscoped workspace retrieval."""
        stmt = (
            select(Document.id)
            .where(Document.owner_id == actor_user_id)
            .where(Document.processing_status == ProcessingStatus.COMPLETED)
            .order_by(Document.created_at.asc())
        )
        if require_embedded:
            stmt = stmt.where(Document.embedding_status == EmbeddingStatus.COMPLETED)

        try:
            return list(db.scalars(stmt).all())
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                "Failed to list eligible documents from PostgreSQL.",
                details={"error_type": type(exc).__name__},
            ) from exc

    def create_conversation(
        self,
        *,
        db: Session,
        payload: ConversationCreate,
        actor_user_id: uuid.UUID | None = None,
    ) -> ConversationResponse:
        """Create a persistent conversation scoped strictly to actor_user_id.

        Ignores any client-supplied ``payload.user_id`` so callers cannot spoof
        ownership across users or workspaces.
        """
        cleaned_title = " ".join(payload.title.split()).strip()
        if not cleaned_title:
            raise BadRequestError("Conversation title cannot be blank.", code="INVALID_TITLE")

        validated_scope = self.validate_document_scope(
            db=db,
            document_ids=payload.document_scope_ids,
            actor_user_id=actor_user_id,
            require_embedded=False,
        )

        convo = Conversation(
            user_id=actor_user_id,
            title=cleaned_title,
            document_scope_ids=[str(doc_id) for doc_id in validated_scope],
        )
        try:
            db.add(convo)
            db.commit()
            db.refresh(convo)
        except SQLAlchemyError as exc:
            db.rollback()
            raise DatabaseConnectionError(
                "Failed to create conversation.",
                details={"error_type": type(exc).__name__},
            ) from exc

        return ConversationResponse.model_validate(convo)

    def get_conversation_model(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        actor_user_id: uuid.UUID | None = None,
        include_messages: bool = False,
    ) -> Conversation:
        """Fetch Conversation ORM row enforcing ownership boundaries."""
        stmt = (
            select(Conversation)
            .where(Conversation.id == conversation_id)
            .where(Conversation.user_id == actor_user_id)
        )
        if include_messages:
            stmt = stmt.options(selectinload(Conversation.messages))

        try:
            convo = db.scalar(stmt)
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                "Failed to load conversation from PostgreSQL.",
                details={"error_type": type(exc).__name__},
            ) from exc

        if convo is None:
            raise ResourceNotFoundError(
                f"Conversation '{conversation_id}' not found.",
                details={"conversation_id": str(conversation_id)},
            )
        return convo

    def get_conversation(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        actor_user_id: uuid.UUID | None = None,
    ) -> ConversationResponse:
        """Return conversation details and ordered persisted messages."""
        convo = self.get_conversation_model(
            db=db,
            conversation_id=conversation_id,
            actor_user_id=actor_user_id,
            include_messages=True,
        )
        return ConversationResponse.model_validate(convo)

    def list_conversations(
        self,
        *,
        db: Session,
        limit: int = 20,
        offset: int = 0,
        actor_user_id: uuid.UUID | None = None,
    ) -> ConversationListResponse:
        """Return paginated conversations belonging exclusively to actor_user_id."""
        try:
            total = int(
                db.scalar(
                    select(func.count())
                    .select_from(Conversation)
                    .where(Conversation.user_id == actor_user_id)
                )
                or 0
            )
            rows = list(
                db.scalars(
                    select(Conversation)
                    .where(Conversation.user_id == actor_user_id)
                    .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
                    .offset(offset)
                    .limit(limit)
                ).all()
            )
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                "Failed to list conversations from PostgreSQL.",
                details={"error_type": type(exc).__name__},
            ) from exc

        return ConversationListResponse(
            items=[ConversationResponse.model_validate(row) for row in rows],
            pagination=PaginationMeta(total=total, limit=limit, offset=offset),
        )

    def update_conversation(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        title: str | None = None,
        document_scope_ids: Sequence[uuid.UUID | str] | None = None,
        actor_user_id: uuid.UUID | None = None,
    ) -> ConversationResponse:
        """Update conversation title and/or validated document scope."""
        convo = self.get_conversation_model(
            db=db,
            conversation_id=conversation_id,
            actor_user_id=actor_user_id,
            include_messages=True,
        )

        if title is not None:
            cleaned_title = " ".join(title.split()).strip()
            if not cleaned_title:
                raise BadRequestError("Conversation title cannot be blank.", code="INVALID_TITLE")
            convo.title = cleaned_title

        if document_scope_ids is not None:
            validated_scope = self.validate_document_scope(
                db=db,
                document_ids=document_scope_ids,
                actor_user_id=actor_user_id,
                require_embedded=False,
            )
            convo.document_scope_ids = [str(doc_id) for doc_id in validated_scope]

        convo.updated_at = datetime.now(timezone.utc)
        try:
            db.commit()
            db.refresh(convo)
        except SQLAlchemyError as exc:
            db.rollback()
            raise DatabaseConnectionError(
                "Failed to update conversation.",
                details={"error_type": type(exc).__name__},
            ) from exc

        return ConversationResponse.model_validate(convo)

    def delete_conversation(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        actor_user_id: uuid.UUID | None = None,
    ) -> bool:
        """Delete a conversation and cascade-delete its messages."""
        convo = self.get_conversation_model(
            db=db,
            conversation_id=conversation_id,
            actor_user_id=actor_user_id,
        )
        try:
            db.delete(convo)
            db.commit()
            return True
        except SQLAlchemyError as exc:
            db.rollback()
            raise DatabaseConnectionError(
                "Failed to delete conversation.",
                details={"error_type": type(exc).__name__},
            ) from exc

    def get_bounded_history(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        max_turns: int = 6,
        actor_user_id: uuid.UUID | None = None,
    ) -> list[ChatHistoryTurn]:
        """Load bounded chronological USER/ASSISTANT turns strictly for one conversation."""
        self.get_conversation_model(
            db=db,
            conversation_id=conversation_id,
            actor_user_id=actor_user_id,
        )
        if max_turns <= 0:
            return []

        try:
            recent_desc = list(
                db.scalars(
                    select(Message)
                    .where(Message.conversation_id == conversation_id)
                    .where(Message.role.in_([MessageRole.USER, MessageRole.ASSISTANT]))
                    .order_by(Message.created_at.desc(), Message.id.desc())
                    .limit(max_turns)
                ).all()
            )
        except SQLAlchemyError as exc:
            raise DatabaseConnectionError(
                "Failed to load conversation history.",
                details={"error_type": type(exc).__name__},
            ) from exc

        recent_chrono = list(reversed(recent_desc))
        return [
            ChatHistoryTurn(
                role=msg.role.value,
                content=msg.content,
            )
            for msg in recent_chrono
        ]

    def persist_chat_turn(
        self,
        *,
        db: Session,
        conversation_id: uuid.UUID,
        user_question: str,
        assistant_content: str,
        citations_json: list[dict[str, Any]],
        abstained: bool,
        rag_metadata_json: dict[str, Any],
        actor_user_id: uuid.UUID | None = None,
    ) -> tuple[Message, Message]:
        """Atomically persist user and assistant messages in one transaction.

        Should be called only after retrieval and generation succeed so failures
        never leave orphan user turns in the database.
        """
        convo = self.get_conversation_model(
            db=db,
            conversation_id=conversation_id,
            actor_user_id=actor_user_id,
        )

        now = datetime.now(timezone.utc)
        user_msg = Message(
            conversation_id=convo.id,
            role=MessageRole.USER,
            content=user_question,
            citations_json=[],
            abstained=False,
            rag_metadata_json={},
            created_at=now,
            updated_at=now,
        )
        assistant_msg = Message(
            conversation_id=convo.id,
            role=MessageRole.ASSISTANT,
            content=assistant_content,
            citations_json=citations_json,
            abstained=abstained,
            rag_metadata_json=rag_metadata_json,
            created_at=now,
            updated_at=now,
        )
        convo.updated_at = now

        try:
            db.add_all([user_msg, assistant_msg])
            db.flush()
            db.commit()
            db.refresh(user_msg)
            db.refresh(assistant_msg)
            return user_msg, assistant_msg
        except SQLAlchemyError as exc:
            db.rollback()
            raise DatabaseConnectionError(
                "Failed to persist conversation turn atomically.",
                details={"error_type": type(exc).__name__},
            ) from exc
