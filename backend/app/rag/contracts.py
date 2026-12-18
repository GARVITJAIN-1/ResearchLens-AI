"""Phase 2 RAG contracts and reusable prompts/constants preserved from app3.py."""

from dataclasses import dataclass
from typing import Protocol


LEGACY_CHUNK_SIZE = 5000
LEGACY_CHUNK_OVERLAP = 500
LEGACY_EMBEDDING_MODEL = "all-MiniLM-L6-v2"

CONTEXTUALIZE_QUESTION_SYSTEM_PROMPT = (
    "Given a chat history and the latest user question "
    "which might reference context in the chat history, "
    "formulate a standalone question which can be understood "
    "without the chat history. Do not answer the question, "
    "just reformulate it if needed and otherwise return it as is."
)

QA_SYSTEM_PROMPT = (
    "You are an assistant for question answering tasks. "
    "Use the following pieces of retrieved context to answer "
    "the question. If you don't know the answer, say that you "
    "don't know. Use three sentences maximum and keep the answer concise.\n"
    "{context}"
)


@dataclass(frozen=True)
class RAGConfigSnapshot:
    """Baseline RAG configuration inherited from the legacy prototype."""

    chunk_size: int = LEGACY_CHUNK_SIZE
    chunk_overlap: int = LEGACY_CHUNK_OVERLAP
    embedding_model: str = LEGACY_EMBEDDING_MODEL


class HybridRetrieverProtocol(Protocol):
    """Protocol to be implemented in Phase 2 using Qdrant + sparse/dense retrieval."""

    def retrieve(self, query: str, *, document_ids: list[str] | None = None, top_k: int = 5) -> list[dict]:
        """Retrieve ranked document chunks for a query."""
        ...
