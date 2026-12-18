"""Root API router mounted under /api."""

from fastapi import APIRouter

from app.api.routes import analytics, compare, conversations, documents, embeddings, health

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(documents.router)
api_router.include_router(embeddings.router)
api_router.include_router(conversations.router)
api_router.include_router(compare.router)
api_router.include_router(analytics.router)
