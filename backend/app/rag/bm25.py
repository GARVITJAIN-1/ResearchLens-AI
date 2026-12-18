"""Identifier-aware in-memory Okapi BM25 retriever hydrated from Neon PostgreSQL."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
import math
import re
import threading
import unicodedata
import uuid
from weakref import WeakSet

from sqlalchemy import String, cast, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.document import Document, ProcessingStatus
from app.models.document_chunk import DocumentChunk

_SPLIT_HYPHEN_ID_RE = re.compile(r"\b([A-Za-z]{1,10})-\s+(\d{1,5}[A-Za-z]?)\b")
_COMPOUND_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)*")
_DELIMITER_SPLIT_RE = re.compile(r"[._-]+")


@dataclass(frozen=True)
class BM25CorpusChunk:
    """In-memory representation of an ingested DocumentChunk with document provenance."""

    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int
    title: str | None
    section_name: str | None
    content: str


@dataclass(frozen=True)
class BM25SearchHit:
    """Single ranked lexical match returned by BM25 search."""

    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int
    title: str | None
    section_name: str | None
    score: float
    rank: int


@dataclass(frozen=True)
class CorpusWatermark:
    """Database state fingerprint used for safe in-memory BM25 cache invalidation."""

    doc_count: int
    chunk_count: int
    total_chunk_chars: int
    actual_content_chars: int
    max_doc_updated_at: datetime | None
    max_chunk_created_at: datetime | None
    max_chunk_id: str | None


def normalize_lexical_text(raw: str) -> str:
    """Normalize PDF soft hyphens, zero-width spaces, and Unicode ligatures."""
    if not raw:
        return ""
    cleaned = raw.replace("\xad ", "").replace("\xad", "").replace("\u200b", "")
    cleaned = unicodedata.normalize("NFKC", cleaned)
    # Repair split technical identifiers such as 'LIT- 301' into 'LIT-301'.
    cleaned = _SPLIT_HYPHEN_ID_RE.sub(r"\1-\2", cleaned)
    return " ".join(cleaned.split()).strip()


def tokenize_technical_text(raw: str) -> list[str]:
    """Tokenize academic CPS text while preserving technical identifiers and sub-tokens.

    Preserves compound tags and decimal/integer identifiers verbatim (e.g. 'dpit-301',
    'p501', 'uv401', '5.2', '115', 'vae-lstm') and also emits delimiter-split sub-tokens
    (e.g. 'dpit', '301', 'vae', 'lstm', '5', '2') when delimiters are present.
    """
    normalized = normalize_lexical_text(raw)
    if not normalized:
        return []

    tokens: list[str] = []
    for match in _COMPOUND_TOKEN_RE.finditer(normalized):
        token = match.group(0).lower()
        tokens.append(token)
        if any(sep in token for sep in ("-", "_", ".")):
            for part in _DELIMITER_SPLIT_RE.split(token):
                if part and part != token:
                    tokens.append(part)
    return tokens


class BM25CorpusIndex:
    """Stateless in-memory Okapi BM25 inverted index with RSJ positive IDF smoothing."""

    def __init__(
        self,
        chunks: Sequence[BM25CorpusChunk],
        *,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        if k1 < 0.0:
            raise ValueError(f"BM25 k1 must be >= 0; got {k1}.")
        if not 0.0 <= b <= 1.0:
            raise ValueError(f"BM25 b must be in [0.0, 1.0]; got {b}.")

        self._k1 = float(k1)
        self._b = float(b)
        self._chunks: list[BM25CorpusChunk] = list(chunks)
        self._doc_lengths: list[int] = []
        self._doc_term_freqs: list[Counter[str]] = []
        self._postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self._idf: dict[str, float] = {}

        total_length = 0
        df_counts: Counter[str] = Counter()

        for doc_pos, chunk in enumerate(self._chunks):
            tokens = tokenize_technical_text(chunk.content)
            tf = Counter(tokens)
            doc_len = len(tokens)
            self._doc_lengths.append(doc_len)
            self._doc_term_freqs.append(tf)
            total_length += doc_len
            for term, freq in tf.items():
                df_counts[term] += 1
                self._postings[term].append((doc_pos, freq))

        n_docs = len(self._chunks)
        self._corpus_size = n_docs
        self._avgdl = (total_length / n_docs) if n_docs > 0 else 0.0

        # Positive Robertson-Sparck Jones IDF smoothing: log((N - df + 0.5) / (df + 0.5) + 1.0)
        for term, df in df_counts.items():
            self._idf[term] = math.log(((n_docs - df + 0.5) / (df + 0.5)) + 1.0)

    @property
    def corpus_size(self) -> int:
        """Return total number of indexed chunks."""
        return self._corpus_size

    @property
    def avgdl(self) -> float:
        """Return average tokenized chunk length."""
        return self._avgdl

    @property
    def idf_table(self) -> dict[str, float]:
        """Return computed IDF weights keyed by token."""
        return dict(self._idf)

    def search(
        self,
        query: str,
        *,
        document_ids: Sequence[uuid.UUID | str] | None = None,
        limit: int = 10,
    ) -> list[BM25SearchHit]:
        """Score and rank matching chunks using Okapi BM25."""
        if self._corpus_size == 0 or self._avgdl <= 0.0:
            return []

        query_tokens = tokenize_technical_text(query)
        if not query_tokens:
            return []

        filter_doc_set: set[str] | None = None
        if document_ids:
            cleaned_ids = {str(d).strip() for d in document_ids if str(d).strip()}
            if cleaned_ids:
                filter_doc_set = cleaned_ids

        query_tf = Counter(query_tokens)
        scores_by_pos: dict[int, float] = defaultdict(float)

        for term, q_freq in query_tf.items():
            idf = self._idf.get(term)
            if idf is None:
                continue
            for doc_pos, tf_d in self._postings.get(term, ()):
                chunk = self._chunks[doc_pos]
                if filter_doc_set is not None and chunk.document_id not in filter_doc_set:
                    continue
                doc_len = self._doc_lengths[doc_pos]
                denom = tf_d + self._k1 * (
                    1.0 - self._b + self._b * (doc_len / self._avgdl)
                )
                if denom <= 0.0:
                    continue
                tf_weight = (tf_d * (self._k1 + 1.0)) / denom
                scores_by_pos[doc_pos] += q_freq * idf * tf_weight

        if not scores_by_pos:
            return []

        ranked_positions = sorted(
            scores_by_pos.items(),
            key=lambda item: (
                -item[1],
                self._chunks[item[0]].document_id,
                self._chunks[item[0]].chunk_index,
                self._chunks[item[0]].chunk_id,
            ),
        )[: max(1, int(limit))]

        return [
            BM25SearchHit(
                chunk_id=self._chunks[doc_pos].chunk_id,
                document_id=self._chunks[doc_pos].document_id,
                chunk_index=self._chunks[doc_pos].chunk_index,
                page_number=self._chunks[doc_pos].page_number,
                title=self._chunks[doc_pos].title,
                section_name=self._chunks[doc_pos].section_name,
                score=float(score),
                rank=rank,
            )
            for rank, (doc_pos, score) in enumerate(ranked_positions, start=1)
        ]


def compute_corpus_watermark(db: Session) -> CorpusWatermark:
    """Compute a DB corpus fingerprint over COMPLETED documents and their chunks."""
    doc_row = db.execute(
        select(
            func.count(Document.id),
            func.max(Document.updated_at),
        ).where(Document.processing_status == ProcessingStatus.COMPLETED)
    ).one()

    chunk_row = db.execute(
        select(
            func.count(DocumentChunk.id),
            func.coalesce(func.sum(DocumentChunk.character_count), 0),
            func.coalesce(func.sum(func.length(DocumentChunk.content)), 0),
            func.max(DocumentChunk.created_at),
            func.max(cast(DocumentChunk.id, String)),
        )
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(Document.processing_status == ProcessingStatus.COMPLETED)
    ).one()

    return CorpusWatermark(
        doc_count=int(doc_row[0] or 0),
        max_doc_updated_at=doc_row[1],
        chunk_count=int(chunk_row[0] or 0),
        total_chunk_chars=int(chunk_row[1] or 0),
        actual_content_chars=int(chunk_row[2] or 0),
        max_chunk_created_at=chunk_row[3],
        max_chunk_id=str(chunk_row[4]) if chunk_row[4] is not None else None,
    )


def load_completed_corpus_chunks(db: Session) -> list[BM25CorpusChunk]:
    """Load all DocumentChunk texts belonging to COMPLETED documents from PostgreSQL."""
    stmt = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            DocumentChunk.chunk_index,
            DocumentChunk.page_number,
            Document.title,
            DocumentChunk.section_name,
            DocumentChunk.content,
        )
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(Document.processing_status == ProcessingStatus.COMPLETED)
        .order_by(DocumentChunk.document_id.asc(), DocumentChunk.chunk_index.asc())
    )
    rows = db.execute(stmt).all()
    return [
        BM25CorpusChunk(
            chunk_id=str(row.id),
            document_id=str(row.document_id),
            chunk_index=int(row.chunk_index),
            page_number=int(row.page_number),
            title=row.title,
            section_name=row.section_name,
            content=row.content,
        )
        for row in rows
    ]


class BM25Retriever:
    """Stateless, watermark-cached Okapi BM25 retriever backed by PostgreSQL."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        k1: float | None = None,
        b: float | None = None,
    ) -> None:
        resolved = settings or get_settings()
        self._k1 = resolved.BM25_K1 if k1 is None else float(k1)
        self._b = resolved.BM25_B if b is None else float(b)
        self._lock = threading.Lock()
        self._cached_watermark: CorpusWatermark | None = None
        self._cached_index: BM25CorpusIndex | None = None
        self._cached_session_bind: object | None = None
        with _bm25_registry_lock:
            _active_bm25_retrievers.add(self)

    def invalidate(self) -> None:
        """Clear the in-memory BM25 index cache explicitly."""
        with self._lock:
            self._cached_watermark = None
            self._cached_index = None
            self._cached_session_bind = None

    def get_index(self, db: Session) -> BM25CorpusIndex:
        """Return a fresh or watermark-valid in-memory BM25CorpusIndex."""
        watermark = compute_corpus_watermark(db)
        bind = db.get_bind()
        with self._lock:
            if (
                self._cached_index is not None
                and self._cached_watermark == watermark
                and self._cached_session_bind is bind
            ):
                return self._cached_index

            chunks = load_completed_corpus_chunks(db)
            index = BM25CorpusIndex(chunks, k1=self._k1, b=self._b)
            self._cached_watermark = watermark
            self._cached_index = index
            self._cached_session_bind = bind
            return index

    def search(
        self,
        *,
        db: Session,
        query: str,
        document_ids: Sequence[uuid.UUID | str] | None = None,
        limit: int = 10,
    ) -> list[BM25SearchHit]:
        """Search COMPLETED document chunks in PostgreSQL via cached in-memory BM25."""
        index = self.get_index(db)
        return index.search(query, document_ids=document_ids, limit=limit)


_bm25_registry_lock = threading.RLock()
_active_bm25_retrievers: WeakSet[BM25Retriever] = WeakSet()
_shared_bm25_retriever: BM25Retriever | None = None


def get_shared_bm25_retriever(settings: Settings | None = None) -> BM25Retriever:
    """Return a process-wide cached BM25Retriever using default runtime settings."""
    global _shared_bm25_retriever
    if settings is not None:
        return BM25Retriever(settings)
    with _bm25_registry_lock:
        if _shared_bm25_retriever is None:
            _shared_bm25_retriever = BM25Retriever(get_settings())
        return _shared_bm25_retriever


def invalidate_shared_bm25_cache() -> None:
    """Invalidate all live in-memory BM25 index caches after corpus mutations."""
    with _bm25_registry_lock:
        retrievers = list(_active_bm25_retrievers)
        if _shared_bm25_retriever is not None and _shared_bm25_retriever not in retrievers:
            retrievers.append(_shared_bm25_retriever)
    for retriever in retrievers:
        retriever.invalidate()
