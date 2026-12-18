"""Hybrid retrieval engine fusing Gemini+Qdrant dense search and Neon BM25 via RRF."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
import math
import time
from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError
from app.rag.bm25 import BM25Retriever, BM25SearchHit
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import QdrantVectorStore, VectorSearchHit


@dataclass(frozen=True)
class HybridSearchHit:
    """Single fused search hit preserving dense, lexical, and RRF provenance."""

    rank: int
    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int
    title: str | None
    section_name: str | None
    dense_score: float | None
    dense_rank: int | None
    bm25_score: float | None
    bm25_rank: int | None
    rrf_score: float
    retrieval_sources: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize hit provenance into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class HybridRetrievalResult:
    """Complete hybrid retrieval execution result including stage latencies."""

    hits: list[HybridSearchHit]
    dense_candidate_count: int
    bm25_candidate_count: int
    dense_duplicates_dropped: int
    bm25_duplicates_dropped: int
    embed_latency_ms: float
    dense_search_latency_ms: float
    bm25_search_latency_ms: float
    fusion_latency_ms: float


def _deduplicate_dense_hits(
    hits: Sequence[VectorSearchHit],
) -> tuple[list[tuple[int, VectorSearchHit]], int]:
    seen: set[str] = set()
    unique: list[tuple[int, VectorSearchHit]] = []
    dropped = 0
    for hit in hits:
        cid = str(hit.chunk_id).strip()
        if not cid:
            continue
        if cid in seen:
            dropped += 1
            continue
        seen.add(cid)
        unique.append((len(unique) + 1, hit))
    return unique, dropped


def _deduplicate_bm25_hits(
    hits: Sequence[BM25SearchHit],
) -> tuple[list[tuple[int, BM25SearchHit]], int]:
    seen: set[str] = set()
    unique: list[tuple[int, BM25SearchHit]] = []
    dropped = 0
    for hit in hits:
        cid = str(hit.chunk_id).strip()
        if not cid:
            continue
        if cid in seen:
            dropped += 1
            continue
        seen.add(cid)
        unique.append((len(unique) + 1, hit))
    return unique, dropped


def fuse_rrf(
    *,
    dense_hits: Sequence[VectorSearchHit],
    bm25_hits: Sequence[BM25SearchHit],
    k_rrf: int = 60,
    dense_weight: float = 1.0,
    bm25_weight: float = 1.0,
    top_k: int = 10,
) -> tuple[list[HybridSearchHit], int, int]:
    """Fuse dense and BM25 rankings using weighted Reciprocal Rank Fusion (RRF).

    RRFScore(c) = sum_m [ weight_m / (k_rrf + rank_m(c)) ]
    Deduplicates by canonical chunk_id and breaks ties deterministically by:
    (-round(rrf_score, 12), min_modality_rank, dense_rank, bm25_rank, chunk_id).
    """
    if k_rrf < 1:
        raise ValueError(f"k_rrf must be >= 1; got {k_rrf}.")
    if top_k < 1:
        raise ValueError(f"top_k must be >= 1; got {top_k}.")
    if dense_weight < 0.0 or bm25_weight < 0.0:
        raise ValueError("RRF weights must be non-negative.")

    dedup_dense, dense_dropped = _deduplicate_dense_hits(dense_hits)
    dedup_bm25, bm25_dropped = _deduplicate_bm25_hits(bm25_hits)

    fused: dict[str, dict[str, Any]] = {}

    for rank, d_hit in dedup_dense:
        cid = str(d_hit.chunk_id).strip()
        fused[cid] = {
            "chunk_id": cid,
            "document_id": str(d_hit.document_id),
            "chunk_index": int(d_hit.chunk_index),
            "page_number": int(d_hit.page_number),
            "title": d_hit.title,
            "section_name": d_hit.section_name,
            "dense_score": float(d_hit.score),
            "dense_rank": rank,
            "bm25_score": None,
            "bm25_rank": None,
            "rrf_score": dense_weight / (k_rrf + rank),
            "retrieval_sources": ["dense"],
        }

    for rank, b_hit in dedup_bm25:
        cid = str(b_hit.chunk_id).strip()
        contrib = bm25_weight / (k_rrf + rank)
        existing = fused.get(cid)
        if existing is None:
            fused[cid] = {
                "chunk_id": cid,
                "document_id": str(b_hit.document_id),
                "chunk_index": int(b_hit.chunk_index),
                "page_number": int(b_hit.page_number),
                "title": b_hit.title,
                "section_name": b_hit.section_name,
                "dense_score": None,
                "dense_rank": None,
                "bm25_score": float(b_hit.score),
                "bm25_rank": rank,
                "rrf_score": contrib,
                "retrieval_sources": ["bm25"],
            }
        else:
            existing["bm25_score"] = float(b_hit.score)
            existing["bm25_rank"] = rank
            existing["rrf_score"] += contrib
            existing["retrieval_sources"].append("bm25")
            if existing["title"] is None and b_hit.title is not None:
                existing["title"] = b_hit.title
            if existing["section_name"] is None and b_hit.section_name is not None:
                existing["section_name"] = b_hit.section_name

    def _sort_key(item: dict[str, Any]) -> tuple[float, int, int, int, str]:
        d_rank = item["dense_rank"] if item["dense_rank"] is not None else 10**9
        b_rank = item["bm25_rank"] if item["bm25_rank"] is not None else 10**9
        return (
            -round(float(item["rrf_score"]), 12),
            min(d_rank, b_rank),
            d_rank,
            b_rank,
            item["chunk_id"],
        )

    ordered = sorted(fused.values(), key=_sort_key)[:top_k]
    final_hits = [
        HybridSearchHit(
            rank=idx,
            chunk_id=row["chunk_id"],
            document_id=row["document_id"],
            chunk_index=row["chunk_index"],
            page_number=row["page_number"],
            title=row["title"],
            section_name=row["section_name"],
            dense_score=row["dense_score"],
            dense_rank=row["dense_rank"],
            bm25_score=row["bm25_score"],
            bm25_rank=row["bm25_rank"],
            rrf_score=float(row["rrf_score"]),
            retrieval_sources=list(row["retrieval_sources"]),
        )
        for idx, row in enumerate(ordered, start=1)
    ]
    return final_hits, dense_dropped, bm25_dropped


class HybridRetriever:
    """RRF hybrid retriever combining Gemini+Qdrant dense vectors and Neon BM25."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        embedding_service: EmbeddingService | None = None,
        vector_store: QdrantVectorStore | None = None,
        bm25_retriever: BM25Retriever | None = None,
        db: Session | None = None,
        session_factory: Callable[[], Session] | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._embedding_service = embedding_service or EmbeddingService(self._settings)
        self._vector_store = vector_store or QdrantVectorStore(self._settings)
        self._bm25_retriever = bm25_retriever or BM25Retriever(self._settings)
        self._db = db
        self._session_factory = session_factory

    def retrieve_detailed(
        self,
        query: str,
        *,
        db: Session | None = None,
        document_ids: Sequence[uuid.UUID | str] | None = None,
        top_k: int | None = None,
        candidate_k: int | None = None,
        k_rrf: int | None = None,
        dense_weight: float = 1.0,
        bm25_weight: float = 1.0,
    ) -> HybridRetrievalResult:
        """Run dense + BM25 retrieval and RRF fusion, returning hits and stage timings."""
        cleaned_query = " ".join((query or "").split()).strip()
        if not cleaned_query:
            raise BadRequestError("Query text cannot be empty.", code="EMPTY_RETRIEVAL_QUERY")

        resolved_top_k = top_k if top_k is not None else self._settings.RETRIEVAL_TOP_K
        resolved_candidate_k = (
            candidate_k if candidate_k is not None else self._settings.HYBRID_CANDIDATE_K
        )
        resolved_k_rrf = k_rrf if k_rrf is not None else self._settings.RRF_K

        provider = self._embedding_service.get_provider(self._settings.resolved_embedding_model)
        spec = provider.spec

        t_embed = time.perf_counter()
        query_vector = provider.embed_query(cleaned_query)
        embed_latency_ms = round((time.perf_counter() - t_embed) * 1000.0, 3)

        if len(query_vector) != spec.dimension or not all(
            isinstance(v, (int, float)) and math.isfinite(float(v)) for v in query_vector
        ):
            raise ValueError(
                f"Invalid query vector generated for '{spec.model_name}' (dim={len(query_vector)})."
            )

        t_dense = time.perf_counter()
        dense_hits = self._vector_store.search_vectors(
            spec=spec,
            query_vector=query_vector,
            document_ids=list(document_ids) if document_ids else None,
            limit=resolved_candidate_k,
        )
        dense_search_latency_ms = round((time.perf_counter() - t_dense) * 1000.0, 3)

        active_db = db or self._db
        owns_session = False
        if active_db is None:
            if self._session_factory is None:
                raise ValueError(
                    "A SQLAlchemy Session (db) or session_factory is required for BM25 retrieval."
                )
            active_db = self._session_factory()
            owns_session = True

        try:
            t_bm25 = time.perf_counter()
            bm25_hits = self._bm25_retriever.search(
                db=active_db,
                query=cleaned_query,
                document_ids=document_ids,
                limit=resolved_candidate_k,
            )
            bm25_search_latency_ms = round((time.perf_counter() - t_bm25) * 1000.0, 3)
        finally:
            if owns_session:
                active_db.close()

        t_fuse = time.perf_counter()
        fused_hits, dense_dropped, bm25_dropped = fuse_rrf(
            dense_hits=dense_hits,
            bm25_hits=bm25_hits,
            k_rrf=resolved_k_rrf,
            dense_weight=dense_weight,
            bm25_weight=bm25_weight,
            top_k=resolved_top_k,
        )
        fusion_latency_ms = round((time.perf_counter() - t_fuse) * 1000.0, 3)

        return HybridRetrievalResult(
            hits=fused_hits,
            dense_candidate_count=len(dense_hits),
            bm25_candidate_count=len(bm25_hits),
            dense_duplicates_dropped=dense_dropped,
            bm25_duplicates_dropped=bm25_dropped,
            embed_latency_ms=embed_latency_ms,
            dense_search_latency_ms=dense_search_latency_ms,
            bm25_search_latency_ms=bm25_search_latency_ms,
            fusion_latency_ms=fusion_latency_ms,
        )

    def retrieve(
        self,
        query: str,
        *,
        document_ids: list[str] | None = None,
        top_k: int = 10,
    ) -> list[dict[str, Any]]:
        """HybridRetrieverProtocol-compatible entrypoint returning serialized chunk hits."""
        result = self.retrieve_detailed(
            query,
            document_ids=document_ids,
            top_k=top_k,
        )
        return [hit.to_dict() for hit in result.hits]
