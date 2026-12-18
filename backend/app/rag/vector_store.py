"""Qdrant vector store client, collection dimension validation, and metadata payloads."""

from dataclasses import dataclass
import logging
from typing import Any
import uuid

from qdrant_client import QdrantClient, models

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, ConflictError
from app.rag.models_registry import (
    EmbeddingModelSpec,
    get_collection_name,
    list_embedding_models,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class QdrantCollectionInfo:
    """Status and dimension validation result for a model's Qdrant collection."""

    collection_name: str
    model_name: str
    expected_dimension: int
    exists: bool
    actual_dimension: int | None
    dimension_valid: bool | None
    vectors_count: int
    status: str


@dataclass(frozen=True)
class VectorSearchHit:
    """Single retrieved vector match from Qdrant."""

    point_id: str
    score: float
    document_id: str
    chunk_id: str
    chunk_index: int
    page_number: int
    title: str | None
    section_name: str | None
    embedding_model: str
    metadata: dict[str, Any]


def generate_point_id(
    document_id: uuid.UUID | str,
    chunk_id: uuid.UUID | str,
    model_name: str,
) -> str:
    """Generate a deterministic UUIDv5 point ID to avoid duplicate vector insertion."""
    seed = f"{document_id}:{chunk_id}:{model_name}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, seed))


def build_vector_payload(
    *,
    point_id: str,
    document_id: uuid.UUID | str,
    chunk_id: uuid.UUID | str,
    chunk_index: int,
    page_number: int,
    title: str | None,
    section_name: str | None,
    embedding_model: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construct Qdrant point payload without duplicating full document/chunk text."""
    return {
        "point_id": point_id,
        "document_id": str(document_id),
        "chunk_id": str(chunk_id),
        "chunk_index": chunk_index,
        "page_number": page_number,
        "title": title,
        "section_name": section_name,
        "embedding_model": embedding_model,
        "metadata": metadata or {},
    }


def _extract_collection_dimension(collection_info: Any) -> int | None:
    vectors_cfg = getattr(getattr(getattr(collection_info, "config", None), "params", None), "vectors", None)
    if vectors_cfg is None:
        return None
    if isinstance(vectors_cfg, dict):
        first = next(iter(vectors_cfg.values()), None)
        return getattr(first, "size", None)
    return getattr(vectors_cfg, "size", None)


class QdrantVectorStore:
    """Wrapper over QdrantClient handling collection lifecycle, upserts, retrieval, and health."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: QdrantClient | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._injected_client = client
        self._client: QdrantClient | None = client

    @property
    def connection_mode(self) -> str:
        if self._injected_client is not None:
            return "injected"
        return "qdrant_cloud"

    def _get_client(self) -> QdrantClient:
        if self._client is not None:
            return self._client
        if not self._settings.QDRANT_URL or not self._settings.QDRANT_API_KEY:
            raise AppError(
                "Qdrant Cloud credentials are not configured (QDRANT_URL and QDRANT_API_KEY required).",
                code="QDRANT_UNAVAILABLE",
                status_code=503,
            )
        try:
            self._client = QdrantClient(
                url=self._settings.QDRANT_URL,
                api_key=self._settings.QDRANT_API_KEY,
                timeout=self._settings.QDRANT_TIMEOUT_SECONDS,
            )
            return self._client
        except Exception as exc:
            raise AppError(
                f"Failed to initialize Qdrant Cloud client: {exc}",
                code="QDRANT_UNAVAILABLE",
                status_code=503,
            ) from exc

    def close(self) -> None:
        """Close the underlying Qdrant client (releases local storage locks)."""
        if self._client is not None:
            try:
                self._client.close()
            finally:
                self._client = None
                self._injected_client = None

    def collection_name_for_model(self, model_name: str) -> str:
        """Resolve the collection name for a registered embedding model."""
        return get_collection_name(
            model_name,
            prefix=self._settings.QDRANT_COLLECTION_PREFIX,
        )

    def ensure_collection(self, spec: EmbeddingModelSpec) -> str:
        """Create collection if absent and validate vector dimension matches spec."""
        collection_name = self.collection_name_for_model(spec.model_name)
        client = self._get_client()

        try:
            exists = client.collection_exists(collection_name)
            if not exists:
                client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(
                        size=spec.dimension,
                        distance=models.Distance.COSINE,
                    ),
                )
                try:
                    client.create_payload_index(
                        collection_name=collection_name,
                        field_name="document_id",
                        field_schema=models.PayloadSchemaType.KEYWORD,
                    )
                except Exception:
                    pass
                logger.info(
                    "Created Qdrant collection",
                    extra={
                        "extra_fields": {
                            "collection_name": collection_name,
                            "dimension": spec.dimension,
                            "model_name": spec.model_name,
                        }
                    },
                )
                return collection_name

            info = client.get_collection(collection_name)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                f"Qdrant collection operation failed: {exc}",
                code="QDRANT_UNAVAILABLE",
                status_code=503,
            ) from exc

        actual_dim = _extract_collection_dimension(info)
        if actual_dim != spec.dimension:
            raise ConflictError(
                f"Qdrant collection '{collection_name}' has dimension {actual_dim}, "
                f"expected {spec.dimension} for '{spec.model_name}'.",
                code="COLLECTION_DIMENSION_MISMATCH",
                details={
                    "collection_name": collection_name,
                    "expected_dimension": spec.dimension,
                    "actual_dimension": actual_dim,
                },
            )
        return collection_name

    def upsert_points(
        self,
        *,
        spec: EmbeddingModelSpec,
        points: list[tuple[str, list[float], dict[str, Any]]],
        batch_size: int = 64,
    ) -> str:
        """Validate dimensions and upsert vector points into the model's Qdrant collection."""
        collection_name = self.ensure_collection(spec)
        if not points:
            return collection_name

        for point_id, vector, _payload in points:
            if len(vector) != spec.dimension:
                raise ConflictError(
                    f"Vector '{point_id}' has dimension {len(vector)}, expected {spec.dimension}.",
                    code="VECTOR_DIMENSION_MISMATCH",
                )

        client = self._get_client()
        try:
            for idx in range(0, len(points), max(1, batch_size)):
                batch = points[idx : idx + max(1, batch_size)]
                structs = [
                    models.PointStruct(id=pid, vector=vec, payload=payload)
                    for pid, vec, payload in batch
                ]
                client.upsert(collection_name=collection_name, points=structs, wait=True)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                f"Failed to upsert vectors into Qdrant: {exc}",
                code="QDRANT_UPSERT_FAILED",
                status_code=503,
            ) from exc

        return collection_name

    def delete_document_vectors(
        self,
        *,
        collection_name: str,
        document_id: uuid.UUID | str,
    ) -> None:
        """Delete all vectors belonging to a specific document from a collection."""
        client = self._get_client()
        try:
            if not client.collection_exists(collection_name):
                return
            client.delete(
                collection_name=collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="document_id",
                                match=models.MatchValue(value=str(document_id)),
                            )
                        ]
                    )
                ),
                wait=True,
            )
        except Exception as exc:
            raise AppError(
                f"Failed to delete document vectors from '{collection_name}': {exc}",
                code="QDRANT_DELETE_FAILED",
                status_code=503,
            ) from exc

    def count_document_vectors(
        self,
        *,
        collection_name: str,
        document_id: uuid.UUID | str,
    ) -> int:
        """Count stored Qdrant points for a given document_id."""
        client = self._get_client()
        try:
            if not client.collection_exists(collection_name):
                return 0
            result = client.count(
                collection_name=collection_name,
                count_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=str(document_id)),
                        )
                    ]
                ),
                exact=True,
            )
            return int(result.count)
        except Exception as exc:
            raise AppError(
                f"Failed to count document vectors in '{collection_name}': {exc}",
                code="QDRANT_UNAVAILABLE",
                status_code=503,
            ) from exc

    def search_vectors(
        self,
        *,
        spec: EmbeddingModelSpec,
        query_vector: list[float],
        document_ids: list[uuid.UUID | str] | None = None,
        limit: int = 5,
    ) -> list[VectorSearchHit]:
        """Retrieve nearest vectors from the model's Qdrant collection."""
        if len(query_vector) != spec.dimension:
            raise ConflictError(
                f"Query vector dimension {len(query_vector)} does not match {spec.dimension}.",
                code="VECTOR_DIMENSION_MISMATCH",
            )

        collection_name = self.collection_name_for_model(spec.model_name)
        client = self._get_client()
        try:
            if not client.collection_exists(collection_name):
                return []
            info = client.get_collection(collection_name)
            actual_dim = _extract_collection_dimension(info)
            if actual_dim != spec.dimension:
                raise ConflictError(
                    f"Collection '{collection_name}' dimension {actual_dim} mismatches {spec.dimension}.",
                    code="COLLECTION_DIMENSION_MISMATCH",
                )

            query_filter = None
            if document_ids:
                query_filter = models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchAny(any=[str(d) for d in document_ids]),
                        )
                    ]
                )

            response = client.query_points(
                collection_name=collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=max(1, limit),
                with_payload=True,
            )
            hits: list[VectorSearchHit] = []
            for pt in response.points:
                payload = dict(pt.payload or {})
                hits.append(
                    VectorSearchHit(
                        point_id=str(pt.id),
                        score=float(pt.score),
                        document_id=str(payload.get("document_id", "")),
                        chunk_id=str(payload.get("chunk_id", "")),
                        chunk_index=int(payload.get("chunk_index", 0)),
                        page_number=int(payload.get("page_number", 1)),
                        title=payload.get("title"),
                        section_name=payload.get("section_name"),
                        embedding_model=str(payload.get("embedding_model", spec.model_name)),
                        metadata=dict(payload.get("metadata") or {}),
                    )
                )
            return hits
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                f"Vector retrieval from Qdrant failed: {exc}",
                code="QDRANT_UNAVAILABLE",
                status_code=503,
            ) from exc

    def check_health(self) -> tuple[bool, str | None]:
        """Check Qdrant server/store reachability without raising."""
        try:
            client = self._get_client()
            client.get_collections()
            return True, None
        except Exception as exc:
            return False, str(exc)

    def inspect_collections(self) -> tuple[bool, list[QdrantCollectionInfo], str | None]:
        """Return collection existence, dimension validation, and vector counts for all models."""
        try:
            client = self._get_client()
            client.get_collections()
        except Exception as exc:
            return False, [], str(exc)

        results: list[QdrantCollectionInfo] = []
        for spec in list_embedding_models(include_legacy=True):
            collection_name = self.collection_name_for_model(spec.model_name)
            try:
                exists = bool(client.collection_exists(collection_name))
                if not exists:
                    # Show all active cloud model collections even before creation; skip uncreated legacy ones.
                    if not spec.is_active:
                        continue
                    results.append(
                        QdrantCollectionInfo(
                            collection_name=collection_name,
                            model_name=spec.model_name,
                            expected_dimension=spec.dimension,
                            exists=False,
                            actual_dimension=None,
                            dimension_valid=None,
                            vectors_count=0,
                            status="not_created",
                        )
                    )
                    continue

                info = client.get_collection(collection_name)
                actual_dim = _extract_collection_dimension(info)
                dim_valid = actual_dim == spec.dimension
                points_count = (
                    info.points_count
                    if getattr(info, "points_count", None) is not None
                    else getattr(info, "vectors_count", 0) or 0
                )
                results.append(
                    QdrantCollectionInfo(
                        collection_name=collection_name,
                        model_name=spec.model_name,
                        expected_dimension=spec.dimension,
                        exists=True,
                        actual_dimension=actual_dim,
                        dimension_valid=dim_valid,
                        vectors_count=int(points_count),
                        status="ready" if dim_valid else "dimension_mismatch",
                    )
                )
            except Exception as exc:
                return False, [], str(exc)

        return True, results, None
