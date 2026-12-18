"""Centralized registry of supported embedding models, dimensions, and prefixes."""

from dataclasses import dataclass
from typing import Literal

from app.core.exceptions import BadRequestError


@dataclass(frozen=True)
class EmbeddingModelSpec:
    """Immutable specification for a supported embedding model."""

    model_name: str
    short_name: str
    model_version: str
    dimension: int
    normalize_embeddings: bool
    passage_prefix: str
    query_prefix: str
    max_seq_length: int
    description: str
    provider: str = "gemini"
    is_active: bool = True


SUPPORTED_EMBEDDING_MODELS: dict[str, EmbeddingModelSpec] = {
    "gemini-embedding-001": EmbeddingModelSpec(
        model_name="gemini-embedding-001",
        short_name="gemini_embedding_001_384",
        model_version="001",
        dimension=384,
        normalize_embeddings=True,
        passage_prefix="",
        query_prefix="",
        max_seq_length=2048,
        description="Google Gemini hosted cloud embeddings (gemini-embedding-001, 384d Matryoshka).",
        provider="gemini",
        is_active=True,
    ),
    "sentence-transformers/all-MiniLM-L6-v2": EmbeddingModelSpec(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        short_name="all_minilm_l6_v2",
        model_version="v2",
        dimension=384,
        normalize_embeddings=True,
        passage_prefix="",
        query_prefix="",
        max_seq_length=256,
        description="Legacy 384-dim MiniLM collection (local inference disabled in Phase 6).",
        provider="legacy_local",
        is_active=False,
    ),
    "BAAI/bge-base-en-v1.5": EmbeddingModelSpec(
        model_name="BAAI/bge-base-en-v1.5",
        short_name="bge_base_en_v1_5",
        model_version="v1.5",
        dimension=768,
        normalize_embeddings=True,
        passage_prefix="",
        query_prefix="Represent this sentence for searching relevant passages: ",
        max_seq_length=512,
        description="Legacy 768-dim BGE collection (local inference disabled in Phase 6).",
        provider="legacy_local",
        is_active=False,
    ),
    "intfloat/e5-base-v2": EmbeddingModelSpec(
        model_name="intfloat/e5-base-v2",
        short_name="e5_base_v2",
        model_version="v2",
        dimension=768,
        normalize_embeddings=True,
        passage_prefix="passage: ",
        query_prefix="query: ",
        max_seq_length=512,
        description="Legacy 768-dim E5 collection (local inference disabled in Phase 6).",
        provider="legacy_local",
        is_active=False,
    ),
}


def list_embedding_models(*, include_legacy: bool = False) -> list[EmbeddingModelSpec]:
    """Return registered active cloud embedding models (optionally including legacy specs)."""
    if include_legacy:
        return list(SUPPORTED_EMBEDDING_MODELS.values())
    return [spec for spec in SUPPORTED_EMBEDDING_MODELS.values() if spec.is_active]


def get_embedding_model_spec(model_name: str) -> EmbeddingModelSpec:
    """Resolve an EmbeddingModelSpec by name or raise BadRequestError."""
    normalized = (model_name or "").strip()
    spec = SUPPORTED_EMBEDDING_MODELS.get(normalized)
    if spec is None:
        raise BadRequestError(
            f"Unsupported embedding model '{model_name}'.",
            code="UNSUPPORTED_EMBEDDING_MODEL",
            details={"supported_models": list(SUPPORTED_EMBEDDING_MODELS.keys())},
        )
    return spec


def get_collection_name(model_name: str, *, prefix: str = "researchlens") -> str:
    """Compute the dedicated Qdrant collection name for a registered embedding model."""
    spec = get_embedding_model_spec(model_name)
    clean_prefix = prefix.strip().strip("_") or "researchlens"
    return f"{clean_prefix}_{spec.short_name}"


def preprocess_texts(
    texts: list[str],
    spec: EmbeddingModelSpec,
    *,
    mode: Literal["passage", "query"],
) -> list[str]:
    """Apply model-specific normalization and passage/query prefixes without duplicating prefixes."""
    if not texts:
        return []

    prefix = spec.passage_prefix if mode == "passage" else spec.query_prefix
    processed: list[str] = []
    for raw in texts:
        cleaned = " ".join(raw.split()).strip()
        if not cleaned:
            continue
        if prefix and not cleaned.startswith(prefix):
            processed.append(f"{prefix}{cleaned}")
        else:
            processed.append(cleaned)
    return processed
