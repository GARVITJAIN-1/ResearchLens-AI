"""Persistent conversation CRUD and grounded RAG question-answering endpoints."""

from functools import lru_cache
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.routes.embeddings import get_embedding_service, get_vector_store
from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.rag.bm25 import BM25Retriever, get_shared_bm25_retriever
from app.rag.embeddings import EmbeddingService
from app.rag.hybrid_retriever import HybridRetriever
from app.rag.llm import GeminiGenerationProvider, GenerationProviderProtocol
from app.rag.vector_store import QdrantVectorStore
from app.schemas.chat import ChatTurnRequest, ChatTurnResponse
from app.schemas.conversation import (
    ConversationCreate,
    ConversationDeleteResponse,
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdate,
)
from app.services.chunk_hydration import ChunkHydrationService
from app.services.conversation_service import ConversationService
from app.services.rag_service import RagService

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@lru_cache(maxsize=1)
def _cached_bm25_retriever() -> BM25Retriever:
    return get_shared_bm25_retriever()


@lru_cache(maxsize=1)
def _cached_generation_provider() -> GeminiGenerationProvider:
    return GeminiGenerationProvider(get_settings())


@lru_cache(maxsize=1)
def _cached_conversation_service() -> ConversationService:
    return ConversationService()


@lru_cache(maxsize=1)
def _cached_chunk_hydration_service() -> ChunkHydrationService:
    return ChunkHydrationService()


def get_current_actor_id() -> uuid.UUID | None:
    """Resolve authenticated actor UUID when auth is enabled; None in single-user dev mode."""
    return None


def get_bm25_retriever(settings: Settings = Depends(get_settings)) -> BM25Retriever:
    """Provide the shared or settings-scoped BM25Retriever."""
    if settings is get_settings():
        return _cached_bm25_retriever()
    return BM25Retriever(settings)


def get_hybrid_retriever(
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
    bm25_retriever: BM25Retriever = Depends(get_bm25_retriever),
) -> HybridRetriever:
    """Construct a HybridRetriever backed by injected embedding, Qdrant, and BM25 dependencies."""
    return HybridRetriever(
        settings=settings,
        embedding_service=embedding_service,
        vector_store=vector_store,
        bm25_retriever=bm25_retriever,
    )


def get_generation_provider(
    settings: Settings = Depends(get_settings),
) -> GenerationProviderProtocol:
    """Provide configured GeminiGenerationProvider (overridable in tests)."""
    if settings is get_settings():
        return _cached_generation_provider()
    return GeminiGenerationProvider(settings)


def get_conversation_service() -> ConversationService:
    """Provide ConversationService instance."""
    return _cached_conversation_service()


def get_chunk_hydration_service() -> ChunkHydrationService:
    """Provide ChunkHydrationService instance."""
    return _cached_chunk_hydration_service()


def get_rag_service(
    settings: Settings = Depends(get_settings),
    conversation_service: ConversationService = Depends(get_conversation_service),
    hydration_service: ChunkHydrationService = Depends(get_chunk_hydration_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
    bm25_retriever: BM25Retriever = Depends(get_bm25_retriever),
    hybrid_retriever: HybridRetriever = Depends(get_hybrid_retriever),
    generation_provider: GenerationProviderProtocol = Depends(get_generation_provider),
) -> RagService:
    """Provide fully wired RagService using request-scoped or cached dependencies."""
    return RagService(
        settings=settings,
        conversation_service=conversation_service,
        hydration_service=hydration_service,
        embedding_service=embedding_service,
        vector_store=vector_store,
        bm25_retriever=bm25_retriever,
        hybrid_retriever=hybrid_retriever,
        generation_provider=generation_provider,
    )


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a persistent research conversation session",
)
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ConversationResponse:
    """Create a conversation owned by the resolved actor (ignoring client-supplied user_id)."""
    return conversation_service.create_conversation(
        db=db,
        payload=payload,
        actor_user_id=actor_user_id,
    )


@router.get(
    "",
    response_model=ConversationListResponse,
    summary="List conversations for the active actor",
)
def list_conversations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ConversationListResponse:
    """Return paginated conversations ordered by most recently updated."""
    return conversation_service.list_conversations(
        db=db,
        limit=limit,
        offset=offset,
        actor_user_id=actor_user_id,
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
    summary="Get conversation details and persisted message history",
)
def get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ConversationResponse:
    """Fetch a single conversation and ordered messages if owned by the active actor."""
    return conversation_service.get_conversation(
        db=db,
        conversation_id=conversation_id,
        actor_user_id=actor_user_id,
    )


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
    summary="Update conversation title and/or scoped document IDs",
)
def update_conversation(
    conversation_id: uuid.UUID,
    payload: ConversationUpdate,
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ConversationResponse:
    """Update a conversation's title and/or validated document scope."""
    return conversation_service.update_conversation(
        db=db,
        conversation_id=conversation_id,
        title=payload.title,
        document_scope_ids=payload.document_scope_ids,
        actor_user_id=actor_user_id,
    )


@router.delete(
    "/{conversation_id}",
    response_model=ConversationDeleteResponse,
    summary="Delete a conversation and cascade-delete its messages",
)
def delete_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ConversationDeleteResponse:
    """Delete an owned conversation and its cascaded message history."""
    conversation_service.delete_conversation(
        db=db,
        conversation_id=conversation_id,
        actor_user_id=actor_user_id,
    )
    return ConversationDeleteResponse(
        deleted=True,
        conversation_id=conversation_id,
    )


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatTurnResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit a research question and receive a citation-grounded RAG response",
)
def ask_conversation_question(
    conversation_id: uuid.UUID,
    payload: ChatTurnRequest,
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    rag_service: RagService = Depends(get_rag_service),
) -> ChatTurnResponse:
    """Run history-aware retrieval, Neon hydration, Gemini generation, and atomic persistence."""
    return rag_service.answer_question(
        db=db,
        conversation_id=conversation_id,
        request=payload,
        actor_user_id=actor_user_id,
        persist=True,
    )
