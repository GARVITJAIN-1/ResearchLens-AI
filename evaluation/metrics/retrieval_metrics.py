"""Pure information-retrieval evaluation metrics for ResearchLens AI."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
import math
from typing import Protocol, TypeVar

DEFAULT_TOP_KS: tuple[int, ...] = (1, 3, 5, 10)
DEFAULT_BINARY_RELEVANCE_THRESHOLD = 2


class ChunkHitLike(Protocol):
    """Minimal protocol for a ranked retrieval hit containing chunk and document IDs."""

    @property
    def chunk_id(self) -> str: ...

    @property
    def document_id(self) -> str: ...


THit = TypeVar("THit", bound=ChunkHitLike)


@dataclass(frozen=True)
class QuestionRankingMetrics:
    """Computed chunk-level and secondary diagnostic metrics for one question."""

    recall_at_1: float
    recall_at_3: float
    recall_at_5: float
    recall_at_10: float
    precision_at_1: float
    precision_at_3: float
    precision_at_5: float
    precision_at_10: float
    mrr_at_10: float
    ndcg_at_10: float
    hit_rate_at_1: float
    hit_rate_at_3: float
    hit_rate_at_5: float
    hit_rate_at_10: float
    doc_recall_at_1: float
    doc_recall_at_3: float
    doc_recall_at_5: float
    doc_recall_at_10: float

    def to_dict(self) -> dict[str, float]:
        """Serialize metric fields into a flat dictionary."""
        return asdict(self)


def deduplicate_preserving_order(items: Sequence[str]) -> list[str]:
    """Return unique non-empty identifiers while preserving first-seen order."""
    seen: set[str] = set()
    unique: list[str] = []
    for raw in items:
        item = str(raw).strip()
        if not item or item in seen:
            continue
        seen.add(item)
        unique.append(item)
    return unique


def deduplicate_hits_by_chunk_id(hits: Sequence[THit]) -> tuple[list[THit], list[str]]:
    """Deduplicate ranked hits by chunk_id, preserving first-seen rank order."""
    seen: set[str] = set()
    deduped: list[THit] = []
    duplicate_chunk_ids: list[str] = []
    for hit in hits:
        cid = str(hit.chunk_id).strip()
        if not cid:
            continue
        if cid in seen:
            duplicate_chunk_ids.append(cid)
            continue
        seen.add(cid)
        deduped.append(hit)
    return deduped, duplicate_chunk_ids


def is_binary_relevant_question(
    relevance_grade: int,
    *,
    threshold: int = DEFAULT_BINARY_RELEVANCE_THRESHOLD,
) -> bool:
    """Return True when question-level grade meets the binary relevance threshold."""
    return int(relevance_grade) >= int(threshold)


def build_question_grade_map(
    relevant_chunk_ids: Iterable[str],
    question_relevance_grade: int,
    *,
    binary_threshold: int = DEFAULT_BINARY_RELEVANCE_THRESHOLD,
) -> dict[str, int]:
    """Map every ground-truth chunk ID to the question-level grade if relevant.

    Benchmark v1 stores a single question-level relevance_grade (0-3) rather than
    individual chunk-level grades, so every relevant chunk for a question shares
    the same graded gain.
    """
    if not is_binary_relevant_question(question_relevance_grade, threshold=binary_threshold):
        return {}
    grade = int(question_relevance_grade)
    return {str(cid).strip(): grade for cid in relevant_chunk_ids if str(cid).strip()}


def _validate_k(k: int) -> int:
    if k < 1:
        raise ValueError(f"Cutoff k must be >= 1; got {k}.")
    return int(k)


def _prepare_top_k(
    retrieved_ids: Sequence[str],
    k: int,
    *,
    deduplicate: bool = True,
) -> list[str]:
    validated_k = _validate_k(k)
    ordered = deduplicate_preserving_order(retrieved_ids) if deduplicate else [
        str(x).strip() for x in retrieved_ids if str(x).strip()
    ]
    return ordered[:validated_k]


def recall_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str] | frozenset[str] | Sequence[str],
    k: int,
    *,
    deduplicate: bool = True,
) -> float:
    """Fraction of ground-truth relevant IDs recovered within the top-K results."""
    relevant_set = {str(x).strip() for x in relevant_ids if str(x).strip()}
    if not relevant_set:
        return 0.0
    top_k = _prepare_top_k(retrieved_ids, k, deduplicate=deduplicate)
    hits = sum(1 for cid in top_k if cid in relevant_set)
    return hits / len(relevant_set)


def precision_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str] | frozenset[str] | Sequence[str],
    k: int,
    *,
    deduplicate: bool = True,
) -> float:
    """Standard Precision@K using K as the fixed denominator."""
    validated_k = _validate_k(k)
    relevant_set = {str(x).strip() for x in relevant_ids if str(x).strip()}
    if not relevant_set:
        return 0.0
    top_k = _prepare_top_k(retrieved_ids, validated_k, deduplicate=deduplicate)
    hits = sum(1 for cid in top_k if cid in relevant_set)
    return hits / validated_k


def hit_rate_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str] | frozenset[str] | Sequence[str],
    k: int,
    *,
    deduplicate: bool = True,
) -> float:
    """Binary indicator (1.0 or 0.0) of whether at least one relevant ID is in top-K."""
    relevant_set = {str(x).strip() for x in relevant_ids if str(x).strip()}
    if not relevant_set:
        return 0.0
    top_k = _prepare_top_k(retrieved_ids, k, deduplicate=deduplicate)
    return 1.0 if any(cid in relevant_set for cid in top_k) else 0.0


def mrr_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str] | frozenset[str] | Sequence[str],
    k: int = 10,
    *,
    deduplicate: bool = True,
) -> float:
    """Reciprocal rank (1 / 1-based position) of the first relevant ID within top-K."""
    relevant_set = {str(x).strip() for x in relevant_ids if str(x).strip()}
    if not relevant_set:
        return 0.0
    top_k = _prepare_top_k(retrieved_ids, k, deduplicate=deduplicate)
    for rank, cid in enumerate(top_k, start=1):
        if cid in relevant_set:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    retrieved_ids: Sequence[str],
    relevance_grades: Mapping[str, int],
    k: int = 10,
    *,
    deduplicate: bool = True,
) -> float:
    """Normalized Discounted Cumulative Gain @ K with exponential gain (2**rel - 1)."""
    validated_k = _validate_k(k)
    positive_grades = [
        int(grade) for grade in relevance_grades.values() if int(grade) > 0
    ]
    if not positive_grades:
        return 0.0

    ideal_grades = sorted(positive_grades, reverse=True)[:validated_k]
    idcg = sum(
        ((2**grade) - 1) / math.log2(rank + 1)
        for rank, grade in enumerate(ideal_grades, start=1)
    )
    if idcg <= 0.0:
        return 0.0

    top_k = _prepare_top_k(retrieved_ids, validated_k, deduplicate=deduplicate)
    dcg = 0.0
    for rank, cid in enumerate(top_k, start=1):
        grade = int(relevance_grades.get(cid, 0))
        if grade > 0:
            dcg += ((2**grade) - 1) / math.log2(rank + 1)
    return dcg / idcg


def compute_doc_recall_at_k(
    retrieved_doc_ids_per_chunk: Sequence[str],
    relevant_document_ids: set[str] | frozenset[str] | Sequence[str],
    k: int,
) -> float:
    """Secondary diagnostic: document recall across unique doc IDs seen in top-K chunks."""
    validated_k = _validate_k(k)
    relevant_docs = {str(d).strip() for d in relevant_document_ids if str(d).strip()}
    if not relevant_docs:
        return 0.0
    top_k_docs = {
        str(d).strip() for d in retrieved_doc_ids_per_chunk[:validated_k] if str(d).strip()
    }
    return len(top_k_docs & relevant_docs) / len(relevant_docs)


def evaluate_question_ranking(
    *,
    retrieved_chunk_ids: Sequence[str],
    retrieved_document_ids: Sequence[str],
    relevant_chunk_ids: Sequence[str],
    relevant_document_ids: Sequence[str],
    question_relevance_grade: int,
    binary_threshold: int = DEFAULT_BINARY_RELEVANCE_THRESHOLD,
    deduplicate: bool = True,
) -> QuestionRankingMetrics:
    """Compute all baseline chunk-level metrics and secondary diagnostics for one question."""
    if len(retrieved_chunk_ids) != len(retrieved_document_ids):
        raise ValueError(
            "retrieved_chunk_ids and retrieved_document_ids must have identical length."
        )

    is_relevant_q = is_binary_relevant_question(
        question_relevance_grade,
        threshold=binary_threshold,
    )
    relevant_chunk_set = (
        {str(cid).strip() for cid in relevant_chunk_ids if str(cid).strip()}
        if is_relevant_q
        else set()
    )
    grade_map = build_question_grade_map(
        relevant_chunk_ids,
        question_relevance_grade,
        binary_threshold=binary_threshold,
    )

    if deduplicate:
        seen_chunks: set[str] = set()
        ordered_chunks: list[str] = []
        ordered_docs: list[str] = []
        for raw_cid, raw_did in zip(retrieved_chunk_ids, retrieved_document_ids):
            cid = str(raw_cid).strip()
            if not cid or cid in seen_chunks:
                continue
            seen_chunks.add(cid)
            ordered_chunks.append(cid)
            ordered_docs.append(str(raw_did).strip())
    else:
        ordered_chunks = [str(c).strip() for c in retrieved_chunk_ids if str(c).strip()]
        ordered_docs = [str(d).strip() for d in retrieved_document_ids]

    return QuestionRankingMetrics(
        recall_at_1=recall_at_k(ordered_chunks, relevant_chunk_set, 1, deduplicate=False),
        recall_at_3=recall_at_k(ordered_chunks, relevant_chunk_set, 3, deduplicate=False),
        recall_at_5=recall_at_k(ordered_chunks, relevant_chunk_set, 5, deduplicate=False),
        recall_at_10=recall_at_k(ordered_chunks, relevant_chunk_set, 10, deduplicate=False),
        precision_at_1=precision_at_k(ordered_chunks, relevant_chunk_set, 1, deduplicate=False),
        precision_at_3=precision_at_k(ordered_chunks, relevant_chunk_set, 3, deduplicate=False),
        precision_at_5=precision_at_k(ordered_chunks, relevant_chunk_set, 5, deduplicate=False),
        precision_at_10=precision_at_k(ordered_chunks, relevant_chunk_set, 10, deduplicate=False),
        mrr_at_10=mrr_at_k(ordered_chunks, relevant_chunk_set, 10, deduplicate=False),
        ndcg_at_10=ndcg_at_k(ordered_chunks, grade_map, 10, deduplicate=False),
        hit_rate_at_1=hit_rate_at_k(ordered_chunks, relevant_chunk_set, 1, deduplicate=False),
        hit_rate_at_3=hit_rate_at_k(ordered_chunks, relevant_chunk_set, 3, deduplicate=False),
        hit_rate_at_5=hit_rate_at_k(ordered_chunks, relevant_chunk_set, 5, deduplicate=False),
        hit_rate_at_10=hit_rate_at_k(ordered_chunks, relevant_chunk_set, 10, deduplicate=False),
        doc_recall_at_1=compute_doc_recall_at_k(
            ordered_docs, relevant_document_ids, 1
        ) if is_relevant_q else 0.0,
        doc_recall_at_3=compute_doc_recall_at_k(
            ordered_docs, relevant_document_ids, 3
        ) if is_relevant_q else 0.0,
        doc_recall_at_5=compute_doc_recall_at_k(
            ordered_docs, relevant_document_ids, 5
        ) if is_relevant_q else 0.0,
        doc_recall_at_10=compute_doc_recall_at_k(
            ordered_docs, relevant_document_ids, 10
        ) if is_relevant_q else 0.0,
    )


def aggregate_metric_rows(metric_rows: Sequence[Mapping[str, float]]) -> dict[str, float]:
    """Compute macro averages across succeeded question metric dictionaries."""
    if not metric_rows:
        return {}
    keys = list(metric_rows[0].keys())
    count = len(metric_rows)
    return {
        key: round(sum(float(row[key]) for row in metric_rows) / count, 6)
        for key in keys
    }


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = (len(sorted_values) - 1) * q
    low = math.floor(pos)
    high = math.ceil(pos)
    if low == high:
        return float(sorted_values[low])
    weight = pos - low
    return float(sorted_values[low] * (1.0 - weight) + sorted_values[high] * weight)


def summarize_latencies_ms(values_ms: Sequence[float]) -> dict[str, float]:
    """Compute count, mean, min, p50, p95, and max for timing measurements in milliseconds."""
    if not values_ms:
        return {
            "count": 0.0,
            "mean_ms": 0.0,
            "min_ms": 0.0,
            "p50_ms": 0.0,
            "p95_ms": 0.0,
            "max_ms": 0.0,
        }
    ordered = sorted(float(v) for v in values_ms)
    return {
        "count": float(len(ordered)),
        "mean_ms": round(sum(ordered) / len(ordered), 3),
        "min_ms": round(ordered[0], 3),
        "p50_ms": round(_percentile(ordered, 0.50), 3),
        "p95_ms": round(_percentile(ordered, 0.95), 3),
        "max_ms": round(ordered[-1], 3),
    }
