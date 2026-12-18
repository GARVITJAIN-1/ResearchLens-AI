"""Grounded side-by-side paper comparison endpoint."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.routes.conversations import get_current_actor_id, get_rag_service
from app.database.session import get_db
from app.schemas.compare import CompareRequest, CompareResponse
from app.services.rag_service import RagService

router = APIRouter(prefix="/compare", tags=["Compare"])


@router.post(
    "",
    response_model=CompareResponse,
    status_code=status.HTTP_200_OK,
    summary="Compare two selected papers across a structured research dimension",
)
def compare_research_papers(
    payload: CompareRequest,
    db: Session = Depends(get_db),
    actor_user_id: uuid.UUID | None = Depends(get_current_actor_id),
    rag_service: RagService = Depends(get_rag_service),
) -> CompareResponse:
    """Run independent per-paper retrieval, hydration, and citation-verified synthesis."""
    return rag_service.compare_documents(
        db=db,
        request=payload,
        actor_user_id=actor_user_id,
    )
