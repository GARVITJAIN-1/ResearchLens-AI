"""Unit tests for Phase 3 embedding registry, preprocessing, batching, and Qdrant metadata."""

from types import SimpleNamespace
import uuid

import numpy as np
import pytest

from app.core.exceptions import AppError, BadRequestError
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.models_registry import (
    get_collection_name,
    get_embedding_model_spec,
    list_embedding_models,
    preprocess_texts,
)
from app.rag.vector_store import build_vector_payload, generate_point_id


class _FakeGeminiClient:
    """Minimal fake google-genai client returning deterministic embeddings."""

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.calls: list[dict[str, object]] = []
        self.models = self

    def embed_content(self, *, model: str, contents: list[str], config: object) -> SimpleNamespace:
        self.calls.append({"model": model, "contents": list(contents), "config": config})
        items = [
            SimpleNamespace(
                values=[1.0] * self.dimension,
                statistics=SimpleNamespace(token_count=len(text.split()), truncated=False),
            )
            for text in contents
        ]
        return SimpleNamespace(
            embeddings=items,
            metadata=SimpleNamespace(billable_character_count=sum(len(t) for t in contents)),
        )


def test_model_registry_contains_gemini_and_legacy_dimensions() -> None:
    """Registry centralizes gemini-embedding-001 (384d) as active and preserves legacy metadata."""
    active_models = {m.model_name: m for m in list_embedding_models()}
    assert set(active_models.keys()) == {"gemini-embedding-001"}
    assert active_models["gemini-embedding-001"].dimension == 384
    assert (
        get_collection_name("gemini-embedding-001", prefix="researchlens")
        == "researchlens_gemini_embedding_001_384"
    )

    all_models = {m.model_name: m for m in list_embedding_models(include_legacy=True)}
    assert set(all_models.keys()) == {
        "gemini-embedding-001",
        "sentence-transformers/all-MiniLM-L6-v2",
        "BAAI/bge-base-en-v1.5",
        "intfloat/e5-base-v2",
    }
    assert all_models["sentence-transformers/all-MiniLM-L6-v2"].dimension == 384
    assert all_models["BAAI/bge-base-en-v1.5"].dimension == 768
    assert all_models["intfloat/e5-base-v2"].dimension == 768

    assert get_collection_name("BAAI/bge-base-en-v1.5", prefix="rl") == "rl_bge_base_en_v1_5"

    with pytest.raises(BadRequestError, match="Unsupported embedding model"):
        get_embedding_model_spec("unknown/model-v9")


def test_model_specific_preprocessing_for_e5_bge_and_minilm() -> None:
    """E5 adds passage/query prefixes; BGE adds query instruction; MiniLM adds none."""
    e5_spec = get_embedding_model_spec("intfloat/e5-base-v2")
    assert preprocess_texts(["  Hello   world  "], e5_spec, mode="passage") == [
        "passage: Hello world"
    ]
    assert preprocess_texts(["passage: already prefixed"], e5_spec, mode="passage") == [
        "passage: already prefixed"
    ]
    assert preprocess_texts(["What is RAG?"], e5_spec, mode="query") == ["query: What is RAG?"]

    bge_spec = get_embedding_model_spec("BAAI/bge-base-en-v1.5")
    assert preprocess_texts(["Chunk text"], bge_spec, mode="passage") == ["Chunk text"]
    assert preprocess_texts(["Find paper"], bge_spec, mode="query") == [
        "Represent this sentence for searching relevant passages: Find paper"
    ]

    minilm_spec = get_embedding_model_spec("sentence-transformers/all-MiniLM-L6-v2")
    assert preprocess_texts(["Chunk text"], minilm_spec, mode="passage") == ["Chunk text"]
    assert preprocess_texts(["Find paper"], minilm_spec, mode="query") == ["Find paper"]


def test_embedding_provider_batch_processing_and_empty_input() -> None:
    """Gemini provider handles empty inputs without API calls and encodes batches accurately."""
    spec = get_embedding_model_spec("gemini-embedding-001")
    fake_client = _FakeGeminiClient(dimension=spec.dimension)
    provider = GeminiEmbeddingProvider(spec, api_key="test-key", client=fake_client)

    assert provider.embed_passages([]) == []
    assert provider.embed_passages(["   ", "\n\t"]) == []
    assert fake_client.calls == []

    with pytest.raises(BadRequestError, match="empty"):
        provider.embed_query("   ")

    vectors = provider.embed_passages(["Alpha chunk", "Beta chunk", "Gamma chunk"], batch_size=2)
    assert len(vectors) == 3
    assert len(vectors[0]) == 384
    assert len(fake_client.calls) == 2
    assert fake_client.calls[0]["contents"] == ["Alpha chunk", "Beta chunk"]
    assert fake_client.calls[0]["config"].task_type == "RETRIEVAL_DOCUMENT"
    assert fake_client.calls[0]["config"].output_dimensionality == 384

    query_vec = provider.embed_query("Alpha query")
    assert len(query_vec) == 384
    assert fake_client.calls[2]["contents"] == ["Alpha query"]
    assert fake_client.calls[2]["config"].task_type == "RETRIEVAL_QUERY"
    assert fake_client.calls[2]["config"].output_dimensionality == 384


def test_embedding_provider_rejects_dimension_mismatch_and_missing_credentials() -> None:
    """Provider raises structured AppError on missing credentials or returned dimension mismatch."""
    from app.core.config import Settings

    spec = get_embedding_model_spec("gemini-embedding-001")
    provider = GeminiEmbeddingProvider(
        spec,
        api_key="test-key",
        client=_FakeGeminiClient(dimension=128),  # Wrong dimension!
    )

    with pytest.raises(AppError, match="dimension mismatch"):
        provider.embed_passages(["hello"])

    service = EmbeddingService(Settings(_env_file=None, GEMINI_API_KEY=""))
    with pytest.raises(AppError, match="GEMINI_API_KEY"):
        service.get_provider("gemini-embedding-001")

    with pytest.raises(BadRequestError, match="local SentenceTransformer inference"):
        service.get_provider("sentence-transformers/all-MiniLM-L6-v2")


def test_deterministic_point_id_and_metadata_payload() -> None:
    """Point IDs are deterministic per (doc, chunk, model) and payload avoids full text duplication."""
    doc_id = uuid.uuid4()
    chunk_id = uuid.uuid4()

    pid1 = generate_point_id(doc_id, chunk_id, "BAAI/bge-base-en-v1.5")
    pid2 = generate_point_id(doc_id, chunk_id, "BAAI/bge-base-en-v1.5")
    pid_other_model = generate_point_id(doc_id, chunk_id, "intfloat/e5-base-v2")

    assert pid1 == pid2
    assert pid1 != pid_other_model
    assert str(uuid.UUID(pid1)) == pid1

    payload = build_vector_payload(
        point_id=pid1,
        document_id=doc_id,
        chunk_id=chunk_id,
        chunk_index=3,
        page_number=2,
        title="Attention Is All You Need",
        section_name="3.2 Attention",
        embedding_model="BAAI/bge-base-en-v1.5",
        metadata={"publication_year": 2017},
    )

    assert payload["point_id"] == pid1
    assert payload["document_id"] == str(doc_id)
    assert payload["chunk_id"] == str(chunk_id)
    assert payload["chunk_index"] == 3
    assert payload["page_number"] == 2
    assert payload["title"] == "Attention Is All You Need"
    assert payload["section_name"] == "3.2 Attention"
    assert payload["embedding_model"] == "BAAI/bge-base-en-v1.5"
    assert "content" not in payload
