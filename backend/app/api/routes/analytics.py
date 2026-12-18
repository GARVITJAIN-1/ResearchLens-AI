"""Analytics API routes exposing live corpus, Qdrant, telemetry, and benchmark summaries."""

from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.routes.embeddings import get_vector_store
from app.database.session import get_db
from app.rag.vector_store import QdrantVectorStore
from app.schemas.analytics import AnalyticsOverviewResponse
from app.services.analytics_service import get_analytics_overview

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def get_eval_results_dir() -> Path | None:
    """Provide default evaluation results path (overridable in unit tests)."""
    return None


@router.get(
    "",
    response_model=AnalyticsOverviewResponse,
    summary="Get live corpus, embedding, RAG query telemetry, and evaluation analytics",
)
def read_analytics_overview(
    db: Session = Depends(get_db),
    vector_store: QdrantVectorStore = Depends(get_vector_store),
    eval_results_dir: Path | None = Depends(get_eval_results_dir),
) -> AnalyticsOverviewResponse:
    """Aggregate real metrics from Neon PostgreSQL, Qdrant Cloud, and evaluation results."""
    return get_analytics_overview(
        db=db,
        vector_store=vector_store,
        eval_results_dir=eval_results_dir,
    )
