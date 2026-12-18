"""Multi-model embedding engine and Qdrant vector storage package."""

from app.rag.bm25 import (
    BM25CorpusChunk,
    BM25CorpusIndex,
    BM25Retriever,
    BM25SearchHit,
    CorpusWatermark,
    compute_corpus_watermark,
    get_shared_bm25_retriever,
    invalidate_shared_bm25_cache,
    load_completed_corpus_chunks,
    normalize_lexical_text,
    tokenize_technical_text,
)
from app.rag.embeddings import EmbeddingProviderProtocol, EmbeddingService
from app.rag.hybrid_retriever import (
    HybridRetrievalResult,
    HybridRetriever,
    HybridSearchHit,
    fuse_rrf,
)
from app.rag.llm import (
    ContextualizationResult,
    ContextualizedQueryOutput,
    DirectEvidenceItem,
    GeminiGenerationProvider,
    GenerationProviderProtocol,
    GenerationResult,
    GroundedAnswerOutput,
)
from app.rag.prompts import (
    CONTEXTUALIZE_PROMPT_VERSION,
    GROUNDED_QA_PROMPT_VERSION,
    ChatHistoryTurn,
    EvidencePromptChunk,
)
from app.rag.models_registry import (
    SUPPORTED_EMBEDDING_MODELS,
    EmbeddingModelSpec,
    get_collection_name,
    get_embedding_model_spec,
    list_embedding_models,
    preprocess_texts,
)
from app.rag.vector_store import (
    QdrantCollectionInfo,
    QdrantVectorStore,
    VectorSearchHit,
    build_vector_payload,
    generate_point_id,
)

__all__ = [
    "EmbeddingModelSpec",
    "SUPPORTED_EMBEDDING_MODELS",
    "get_embedding_model_spec",
    "list_embedding_models",
    "get_collection_name",
    "preprocess_texts",
    "EmbeddingProviderProtocol",
    "EmbeddingService",
    "BM25CorpusChunk",
    "BM25CorpusIndex",
    "BM25Retriever",
    "BM25SearchHit",
    "CorpusWatermark",
    "compute_corpus_watermark",
    "get_shared_bm25_retriever",
    "invalidate_shared_bm25_cache",
    "load_completed_corpus_chunks",
    "normalize_lexical_text",
    "tokenize_technical_text",
    "HybridSearchHit",
    "HybridRetrievalResult",
    "HybridRetriever",
    "fuse_rrf",
    "GenerationProviderProtocol",
    "GeminiGenerationProvider",
    "DirectEvidenceItem",
    "GroundedAnswerOutput",
    "ContextualizedQueryOutput",
    "GenerationResult",
    "ContextualizationResult",
    "EvidencePromptChunk",
    "ChatHistoryTurn",
    "CONTEXTUALIZE_PROMPT_VERSION",
    "GROUNDED_QA_PROMPT_VERSION",
    "QdrantCollectionInfo",
    "QdrantVectorStore",
    "VectorSearchHit",
    "generate_point_id",
    "build_vector_payload",
]
