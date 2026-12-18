"""Phase 10 end-to-end RAG evaluation metrics (strictly separate from Phase 8 retrieval metrics)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
import re
import sys
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.rag.bm25 import normalize_lexical_text, tokenize_technical_text
from app.schemas.chat import GroundedAnswerResponse
from evaluation.datasets.schema import BenchmarkQuestion, QuestionCategory
from evaluation.metrics.retrieval_metrics import (
    QuestionRankingMetrics,
    aggregate_metric_rows,
    summarize_latencies_ms,
)

_CITATION_TAG_RE = re.compile(r"\[([A-Za-z0-9_-]+)\]")
_SENTENCE_SPLIT_RE = re.compile(
    r"(?<!\be\.g)(?<!\bi\.e)(?<!\bet al)(?<!\bFig)(?<!\bEq)(?<!\bSec)(?<!\bNo)(?<!\bDr)(?<!\bvs)(?<=[.!?])\s+"
)
_NUMERIC_TOKEN_RE = re.compile(r"(?<![a-z0-9])[-+]?\d+(?:[.,]\d+)?%?(?![a-z0-9])")

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "both",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "these",
        "this",
        "to",
        "using",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
)


@dataclass(frozen=True)
class ExtractedClaim:
    """Single atomic claim extracted from direct_evidence or explanation."""

    claim_id: str
    source_section: str
    text: str
    cited_ids: tuple[str, ...]


@dataclass(frozen=True)
class ClaimSupportDetail:
    """Support check of one extracted claim against retrieved chunks and assigned citations."""

    claim_id: str
    source_section: str
    text: str
    cited_ids: tuple[str, ...]
    supported_by_retrieved: bool
    supported_by_cited: bool
    token_overlap_ratio: float
    missing_numeric_tokens: tuple[str, ...]


@dataclass(frozen=True)
class AnswerCorrectnessMetrics:
    """Deterministic lexical/numeric proxy metrics comparing generated text to expected answer."""

    factual_key_term_recall: float
    completeness: float
    question_relevance: float
    expected_token_f1: float
    numeric_match_rate: float | None
    evaluation_method: str = "deterministic_lexical_numeric_proxy"
    is_human_verified: bool = False


@dataclass(frozen=True)
class FaithfulnessMetrics:
    """Claim-level faithfulness evaluated strictly against actual retrieved source chunk text."""

    total_claims: int
    supported_claims: int
    unsupported_claims: int
    faithfulness_ratio: float
    claim_details: tuple[ClaimSupportDetail, ...] = ()


@dataclass(frozen=True)
class CitationQualityMetrics:
    """Citation precision, coverage, validity, and claim-support metrics."""

    emitted_citations_count: int
    valid_citations_count: int
    invalid_citations_count: int
    missing_citations_count: int
    citation_doc_precision: float
    citation_chunk_precision: float
    citation_chunk_coverage: float
    citation_doc_coverage: float
    supported_citation_claims: int
    unsupported_citation_claims: int
    citation_claim_support_rate: float


@dataclass(frozen=True)
class AbstentionQualityMetrics:
    """Per-question abstention outcome split cleanly by benchmark answerability."""

    is_unanswerable: bool
    abstained: bool
    correct_abstention: bool | None
    false_answer: bool | None
    unsupported_answer: bool | None
    incorrect_abstention: bool | None


@dataclass(frozen=True)
class JudgeAssessment:
    """Optional supplementary LLM judge output (never conflated with human ground truth)."""

    judge_model: str
    judge_prompt_version: str
    correctness_score: float | None = None
    completeness_score: float | None = None
    faithfulness_score: float | None = None
    rationale: str = ""
    is_human_verified: bool = False


@dataclass(frozen=True)
class ModelTokenPricing:
    """Explicit USD per-1M token pricing; cost remains None unless provided."""

    input_usd_per_1m: float
    output_usd_per_1m: float


def _strip_citation_tags(text: str) -> str:
    return _CITATION_TAG_RE.sub("", text or "").strip()


def _content_tokens(text: str) -> list[str]:
    normalized = normalize_lexical_text(_strip_citation_tags(text))
    tokens = tokenize_technical_text(normalized)
    return [tok for tok in tokens if tok not in _STOPWORDS and len(tok) > 1]


def _numeric_tokens(text: str) -> list[str]:
    normalized = normalize_lexical_text(_strip_citation_tags(text)).lower()
    raw = _NUMERIC_TOKEN_RE.findall(normalized)
    cleaned: list[str] = []
    for item in raw:
        stripped = item.rstrip("%").replace(",", "")
        if stripped:
            cleaned.append(stripped)
    return cleaned


def _token_f1(pred_tokens: Sequence[str], ref_tokens: Sequence[str]) -> float:
    if not pred_tokens and not ref_tokens:
        return 1.0
    if not pred_tokens or not ref_tokens:
        return 0.0
    pred_counts = Counter(pred_tokens)
    ref_counts = Counter(ref_tokens)
    overlap = sum((pred_counts & ref_counts).values())
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred_tokens)
    recall = overlap / len(ref_tokens)
    return round(2.0 * precision * recall / (precision + recall), 6)


def extract_answer_claims(answer: GroundedAnswerResponse) -> list[ExtractedClaim]:
    """Extract verifiable claims from direct_evidence and non-duplicate explanation sentences."""
    if answer.abstained:
        return []

    claims: list[ExtractedClaim] = []
    seen_normalized: set[str] = set()

    for idx, item in enumerate(answer.answer_sections.direct_evidence, start=1):
        stmt = (item.statement or "").strip()
        if not stmt:
            continue
        norm = normalize_lexical_text(_strip_citation_tags(stmt)).lower()
        if norm:
            seen_normalized.add(norm)
        claims.append(
            ExtractedClaim(
                claim_id=f"E{idx}",
                source_section="direct_evidence",
                text=stmt,
                cited_ids=tuple(str(c).strip() for c in item.citation_ids if str(c).strip()),
            )
        )

    expl_text = (answer.answer_sections.explanation or "").strip()
    if expl_text:
        expl_idx = 0
        for sentence in _SENTENCE_SPLIT_RE.split(expl_text):
            cleaned = sentence.strip()
            if not cleaned or len(_content_tokens(cleaned)) < 2:
                continue
            norm = normalize_lexical_text(_strip_citation_tags(cleaned)).lower()
            if norm in seen_normalized:
                continue
            seen_normalized.add(norm)
            expl_idx += 1
            inline_cids = tuple(_CITATION_TAG_RE.findall(cleaned))
            claims.append(
                ExtractedClaim(
                    claim_id=f"S{expl_idx}",
                    source_section="explanation",
                    text=cleaned,
                    cited_ids=inline_cids,
                )
            )

    return claims


def _is_text_supported_by_sources(
    claim_text: str,
    source_texts: Sequence[str],
    *,
    min_token_overlap: float = 0.45,
) -> tuple[bool, float, tuple[str, ...]]:
    """Determine if a claim is supported by actual retrieved/cited chunk texts."""
    if not source_texts:
        return False, 0.0, tuple(_numeric_tokens(claim_text))

    claim_tokens = list(dict.fromkeys(_content_tokens(claim_text)))
    claim_nums = list(dict.fromkeys(_numeric_tokens(claim_text)))
    if not claim_tokens and not claim_nums:
        return True, 1.0, ()

    best_overlap = 0.0
    best_missing_nums: tuple[str, ...] = tuple(claim_nums)

    for src in source_texts:
        src_token_set = set(_content_tokens(src))
        src_num_set = set(_numeric_tokens(src))
        if claim_tokens:
            matched_tokens = sum(1 for tok in claim_tokens if tok in src_token_set)
            overlap = matched_tokens / len(claim_tokens)
        else:
            overlap = 1.0
        missing_nums = tuple(num for num in claim_nums if num not in src_num_set)

        if overlap > best_overlap or (overlap == best_overlap and len(missing_nums) < len(best_missing_nums)):
            best_overlap = overlap
            best_missing_nums = missing_nums

    # Combined corpus check allows claims spanning multiple retrieved chunks.
    combined_tokens: set[str] = set()
    combined_nums: set[str] = set()
    for src in source_texts:
        combined_tokens.update(_content_tokens(src))
        combined_nums.update(_numeric_tokens(src))

    if claim_tokens:
        combined_overlap = sum(1 for tok in claim_tokens if tok in combined_tokens) / len(claim_tokens)
    else:
        combined_overlap = 1.0
    combined_missing_nums = tuple(num for num in claim_nums if num not in combined_nums)

    overlap_score = max(best_overlap, combined_overlap)
    missing_nums = (
        best_missing_nums
        if len(best_missing_nums) <= len(combined_missing_nums)
        else combined_missing_nums
    )

    tokens_supported = overlap_score >= min_token_overlap or (
        len(claim_tokens) >= 4
        and sum(1 for tok in claim_tokens if tok in combined_tokens) >= 3
        and len(missing_nums) == 0
    )
    nums_supported = len(missing_nums) == 0
    return bool(tokens_supported and nums_supported), round(overlap_score, 6), missing_nums


def evaluate_faithfulness(
    *,
    answer: GroundedAnswerResponse,
    retrieved_chunk_texts: Sequence[str],
    cited_chunk_texts_by_id: Mapping[str, str],
) -> FaithfulnessMetrics:
    """Measure claim support strictly against actual retrieved source text."""
    claims = extract_answer_claims(answer)
    if answer.abstained:
        return FaithfulnessMetrics(
            total_claims=0,
            supported_claims=0,
            unsupported_claims=0,
            faithfulness_ratio=1.0,
            claim_details=(),
        )

    if not claims:
        return FaithfulnessMetrics(
            total_claims=0,
            supported_claims=0,
            unsupported_claims=0,
            faithfulness_ratio=0.0,
            claim_details=(),
        )

    details: list[ClaimSupportDetail] = []
    supported_count = 0
    for claim in claims:
        sup_retrieved, overlap, missing_nums = _is_text_supported_by_sources(
            claim.text,
            retrieved_chunk_texts,
        )
        cited_sources = [
            cited_chunk_texts_by_id[cid]
            for cid in claim.cited_ids
            if cid in cited_chunk_texts_by_id
        ]
        if cited_sources:
            sup_cited, _, _ = _is_text_supported_by_sources(claim.text, cited_sources)
        else:
            sup_cited = False

        if sup_retrieved:
            supported_count += 1
        details.append(
            ClaimSupportDetail(
                claim_id=claim.claim_id,
                source_section=claim.source_section,
                text=claim.text,
                cited_ids=claim.cited_ids,
                supported_by_retrieved=sup_retrieved,
                supported_by_cited=sup_cited,
                token_overlap_ratio=overlap,
                missing_numeric_tokens=missing_nums,
            )
        )

    total = len(claims)
    return FaithfulnessMetrics(
        total_claims=total,
        supported_claims=supported_count,
        unsupported_claims=total - supported_count,
        faithfulness_ratio=round(supported_count / total, 6),
        claim_details=tuple(details),
    )


def evaluate_citation_quality(
    *,
    question: BenchmarkQuestion,
    answer: GroundedAnswerResponse,
    hydrated_chunk_ids: set[str],
    cited_chunk_texts_by_id: Mapping[str, str],
    faithfulness: FaithfulnessMetrics,
) -> CitationQualityMetrics:
    """Measure citation validity, missing citations, provenance, and claim-level support."""
    if answer.abstained:
        emitted = len(answer.citations)
        return CitationQualityMetrics(
            emitted_citations_count=emitted,
            valid_citations_count=0,
            invalid_citations_count=emitted,
            missing_citations_count=0,
            citation_doc_precision=1.0 if emitted == 0 else 0.0,
            citation_chunk_precision=1.0 if emitted == 0 else 0.0,
            citation_chunk_coverage=1.0 if emitted == 0 else 0.0,
            citation_doc_coverage=1.0 if emitted == 0 else 0.0,
            supported_citation_claims=0,
            unsupported_citation_claims=0,
            citation_claim_support_rate=1.0 if emitted == 0 else 0.0,
        )

    valid_citations = []
    invalid_count = 0
    for cit in answer.citations:
        cid_str = str(cit.citation_id).strip()
        chunk_str = str(cit.chunk_id).strip()
        if (
            cid_str
            and cit.verified is True
            and chunk_str in hydrated_chunk_ids
            and cid_str in cited_chunk_texts_by_id
        ):
            valid_citations.append(cit)
        else:
            invalid_count += 1

    valid_cids = {str(c.citation_id).strip() for c in valid_citations}
    claims = extract_answer_claims(answer)
    missing_citations_count = 0
    for claim in claims:
        if not claim.cited_ids or not any(cid in valid_cids for cid in claim.cited_ids):
            missing_citations_count += 1

    rel_docs = {str(d) for d in question.relevant_document_ids}
    rel_chunks = {str(c) for c in question.relevant_chunk_ids}

    emitted_count = len(answer.citations)
    cited_doc_ids = [str(c.document_id) for c in valid_citations]
    cited_chunk_ids = [str(c.chunk_id) for c in valid_citations]

    if emitted_count > 0:
        doc_prec = (
            sum(1 for d in cited_doc_ids if d in rel_docs) / emitted_count
            if rel_docs
            else 0.0
        )
        chunk_prec = (
            sum(1 for c in cited_chunk_ids if c in rel_chunks) / emitted_count
            if rel_chunks
            else 0.0
        )
    else:
        doc_prec = 0.0
        chunk_prec = 0.0

    chunk_cov = (
        len(set(cited_chunk_ids) & rel_chunks) / len(rel_chunks)
        if rel_chunks
        else 0.0
    )
    doc_cov = (
        len(set(cited_doc_ids) & rel_docs) / len(rel_docs)
        if rel_docs
        else 0.0
    )

    sup_cit_claims = sum(1 for d in faithfulness.claim_details if d.supported_by_cited)
    unsup_cit_claims = len(faithfulness.claim_details) - sup_cit_claims
    cit_claim_rate = (
        round(sup_cit_claims / len(faithfulness.claim_details), 6)
        if faithfulness.claim_details
        else 0.0
    )

    return CitationQualityMetrics(
        emitted_citations_count=emitted_count,
        valid_citations_count=len(valid_citations),
        invalid_citations_count=invalid_count,
        missing_citations_count=missing_citations_count,
        citation_doc_precision=round(doc_prec, 6),
        citation_chunk_precision=round(chunk_prec, 6),
        citation_chunk_coverage=round(chunk_cov, 6),
        citation_doc_coverage=round(doc_cov, 6),
        supported_citation_claims=sup_cit_claims,
        unsupported_citation_claims=unsup_cit_claims,
        citation_claim_support_rate=cit_claim_rate,
    )


def _generated_answer_text(answer: GroundedAnswerResponse) -> str:
    if answer.abstained:
        return answer.abstention_reason or ""
    parts: list[str] = []
    if answer.answer_sections.explanation:
        parts.append(answer.answer_sections.explanation)
    for item in answer.answer_sections.direct_evidence:
        if item.statement:
            parts.append(item.statement)
    return " ".join(parts).strip()


def evaluate_answer_correctness(
    *,
    question: BenchmarkQuestion,
    answer: GroundedAnswerResponse,
) -> AnswerCorrectnessMetrics | None:
    """Compute automated lexical/numeric alignment against expected_answer for answerable questions."""
    if question.question_category == QuestionCategory.UNANSWERABLE:
        return None
    if answer.abstained:
        return AnswerCorrectnessMetrics(
            factual_key_term_recall=0.0,
            completeness=0.0,
            question_relevance=0.0,
            expected_token_f1=0.0,
            numeric_match_rate=0.0 if _numeric_tokens(question.expected_answer) else None,
        )

    gen_text = _generated_answer_text(answer)
    gen_tokens = _content_tokens(gen_text)
    gen_token_set = set(gen_tokens)
    exp_tokens = _content_tokens(question.expected_answer)
    exp_unique = list(dict.fromkeys(exp_tokens))
    q_unique = list(dict.fromkeys(_content_tokens(question.question)))

    key_term_recall = (
        sum(1 for t in exp_unique if t in gen_token_set) / len(exp_unique)
        if exp_unique
        else 1.0
    )
    exp_nums = list(dict.fromkeys(_numeric_tokens(question.expected_answer)))
    gen_num_set = set(_numeric_tokens(gen_text))
    num_match: float | None = (
        round(sum(1 for n in exp_nums if n in gen_num_set) / len(exp_nums), 6)
        if exp_nums
        else None
    )
    completeness = (
        0.7 * key_term_recall + 0.3 * num_match
        if num_match is not None
        else key_term_recall
    )
    q_rel = (
        sum(1 for t in q_unique if t in gen_token_set) / len(q_unique)
        if q_unique
        else 1.0
    )

    return AnswerCorrectnessMetrics(
        factual_key_term_recall=round(key_term_recall, 6),
        completeness=round(completeness, 6),
        question_relevance=round(q_rel, 6),
        expected_token_f1=_token_f1(gen_tokens, exp_tokens),
        numeric_match_rate=num_match,
    )


def evaluate_question_abstention(
    *,
    question: BenchmarkQuestion,
    answer: GroundedAnswerResponse,
) -> AbstentionQualityMetrics:
    """Assess abstention correctness relative to benchmark answerability."""
    is_unans = question.question_category == QuestionCategory.UNANSWERABLE
    abstained = bool(answer.abstained)
    if is_unans:
        correct_abs = abstained and len(answer.citations) == 0
        false_ans = not abstained
        unsupported_ans = (not abstained) or (abstained and len(answer.citations) > 0)
        return AbstentionQualityMetrics(
            is_unanswerable=True,
            abstained=abstained,
            correct_abstention=correct_abs,
            false_answer=false_ans,
            unsupported_answer=unsupported_ans,
            incorrect_abstention=None,
        )
    return AbstentionQualityMetrics(
        is_unanswerable=False,
        abstained=abstained,
        correct_abstention=None,
        false_answer=None,
        unsupported_answer=None,
        incorrect_abstention=abstained,
    )


def calculate_api_cost_usd(
    *,
    prompt_tokens: int,
    output_tokens: int,
    pricing: ModelTokenPricing | None,
) -> float | None:
    """Compute API cost only when verified per-token pricing is supplied; never invent cost."""
    if pricing is None:
        return None
    if prompt_tokens < 0 or output_tokens < 0:
        return None
    cost = (prompt_tokens / 1_000_000.0) * pricing.input_usd_per_1m + (
        output_tokens / 1_000_000.0
    ) * pricing.output_usd_per_1m
    return round(cost, 8)


def aggregate_phase10_results(
    per_question_records: Sequence[Mapping[str, Any]],
    *,
    pricing: ModelTokenPricing | None = None,
) -> dict[str, Any]:
    """Aggregate Phase 10 generation/faithfulness/citation/abstention metrics separately from retrieval."""
    succeeded = [r for r in per_question_records if r.get("status") == "SUCCEEDED"]
    failed = [r for r in per_question_records if r.get("status") == "FAILED"]
    not_executed = [r for r in per_question_records if r.get("status") not in {"SUCCEEDED", "FAILED"}]

    ans_succeeded = [r for r in succeeded if not r.get("is_unanswerable")]
    unans_succeeded = [r for r in succeeded if r.get("is_unanswerable")]

    # 1. Phase 8 retrieval metrics (answerable questions only, strictly separate)
    retrieval_rows = [
        r["retrieval_metrics"]
        for r in ans_succeeded
        if isinstance(r.get("retrieval_metrics"), Mapping)
    ]
    retrieval_summary = aggregate_metric_rows(retrieval_rows)

    # 2. Answer correctness (answerable succeeded questions)
    corr_rows = [
        r["answer_correctness"]
        for r in ans_succeeded
        if isinstance(r.get("answer_correctness"), Mapping)
    ]
    if corr_rows:
        num_rates = [
            float(c["numeric_match_rate"])
            for c in corr_rows
            if c.get("numeric_match_rate") is not None
        ]
        correctness_summary: dict[str, Any] = {
            "sample_size": len(corr_rows),
            "mean_factual_key_term_recall": round(
                sum(float(c["factual_key_term_recall"]) for c in corr_rows) / len(corr_rows),
                6,
            ),
            "mean_completeness": round(
                sum(float(c["completeness"]) for c in corr_rows) / len(corr_rows),
                6,
            ),
            "mean_question_relevance": round(
                sum(float(c["question_relevance"]) for c in corr_rows) / len(corr_rows),
                6,
            ),
            "mean_expected_token_f1": round(
                sum(float(c["expected_token_f1"]) for c in corr_rows) / len(corr_rows),
                6,
            ),
            "mean_numeric_match_rate": (
                round(sum(num_rates) / len(num_rates), 6) if num_rates else None
            ),
            "numeric_sample_size": len(num_rates),
            "is_human_verified": False,
            "evaluation_method": "deterministic_lexical_numeric_proxy",
        }
    else:
        correctness_summary = {"sample_size": 0, "is_human_verified": False}

    # 3. Faithfulness (evaluated on non-abstained answerable claims against actual retrieved chunks)
    faith_rows = [
        r["faithfulness"]
        for r in ans_succeeded
        if isinstance(r.get("faithfulness"), Mapping) and not r.get("abstained")
    ]
    if faith_rows:
        total_claims = sum(int(f["total_claims"]) for f in faith_rows)
        supported_claims = sum(int(f["supported_claims"]) for f in faith_rows)
        unsupported_claims = sum(int(f["unsupported_claims"]) for f in faith_rows)
        faithfulness_summary = {
            "sample_size": len(faith_rows),
            "total_claims": total_claims,
            "supported_claims": supported_claims,
            "unsupported_claims": unsupported_claims,
            "macro_faithfulness_ratio": round(
                sum(float(f["faithfulness_ratio"]) for f in faith_rows) / len(faith_rows),
                6,
            ),
            "micro_faithfulness_ratio": (
                round(supported_claims / total_claims, 6) if total_claims > 0 else 0.0
            ),
            "is_human_verified": False,
        }
    else:
        faithfulness_summary = {
            "sample_size": 0,
            "total_claims": 0,
            "supported_claims": 0,
            "unsupported_claims": 0,
            "is_human_verified": False,
        }

    # 4. Citation quality (non-abstained answerable items)
    cit_rows = [
        r["citation_quality"]
        for r in ans_succeeded
        if isinstance(r.get("citation_quality"), Mapping) and not r.get("abstained")
    ]
    if cit_rows:
        n_cit = len(cit_rows)
        total_sup_cc = sum(int(c["supported_citation_claims"]) for c in cit_rows)
        total_unsup_cc = sum(int(c["unsupported_citation_claims"]) for c in cit_rows)
        citation_summary = {
            "sample_size": n_cit,
            "total_emitted_citations": sum(int(c["emitted_citations_count"]) for c in cit_rows),
            "total_valid_citations": sum(int(c["valid_citations_count"]) for c in cit_rows),
            "total_invalid_citations": sum(int(c["invalid_citations_count"]) for c in cit_rows),
            "total_missing_citation_claims": sum(int(c["missing_citations_count"]) for c in cit_rows),
            "mean_citation_doc_precision": round(
                sum(float(c["citation_doc_precision"]) for c in cit_rows) / n_cit, 6
            ),
            "mean_citation_chunk_precision": round(
                sum(float(c["citation_chunk_precision"]) for c in cit_rows) / n_cit, 6
            ),
            "mean_citation_chunk_coverage": round(
                sum(float(c["citation_chunk_coverage"]) for c in cit_rows) / n_cit, 6
            ),
            "mean_citation_doc_coverage": round(
                sum(float(c["citation_doc_coverage"]) for c in cit_rows) / n_cit, 6
            ),
            "mean_citation_claim_support_rate": round(
                sum(float(c["citation_claim_support_rate"]) for c in cit_rows) / n_cit, 6
            ),
            "supported_citation_claims": total_sup_cc,
            "unsupported_citation_claims": total_unsup_cc,
        }
    else:
        citation_summary = {"sample_size": 0}

    # 5. Abstention quality
    n_unans = len(unans_succeeded)
    n_ans = len(ans_succeeded)
    correct_abs = sum(
        1
        for r in unans_succeeded
        if (r.get("abstention_quality") or {}).get("correct_abstention") is True
    )
    false_ans = sum(
        1
        for r in unans_succeeded
        if (r.get("abstention_quality") or {}).get("false_answer") is True
    )
    unsup_ans = sum(
        1
        for r in unans_succeeded
        if (r.get("abstention_quality") or {}).get("unsupported_answer") is True
    )
    incorrect_abs = sum(
        1
        for r in ans_succeeded
        if (r.get("abstention_quality") or {}).get("incorrect_abstention") is True
    )
    abstention_summary = {
        "unanswerable_sample_size": n_unans,
        "answerable_sample_size": n_ans,
        "correct_abstentions": correct_abs,
        "false_answers_on_unanswerable": false_ans,
        "unsupported_answers_on_unanswerable": unsup_ans,
        "incorrect_abstentions_on_answerable": incorrect_abs,
        "correct_abstention_rate": round(correct_abs / n_unans, 6) if n_unans else None,
        "false_answer_rate": round(false_ans / n_unans, 6) if n_unans else None,
        "unsupported_answer_rate": round(unsup_ans / n_unans, 6) if n_unans else None,
        "incorrect_abstention_rate": round(incorrect_abs / n_ans, 6) if n_ans else None,
    }

    # 6. Latencies, token accounting & cost
    embed_lat = [
        float(r["latency_ms"]["embed_ms"])
        for r in succeeded
        if isinstance(r.get("latency_ms"), Mapping) and r["latency_ms"].get("embed_ms") is not None
    ]
    ret_lat = [
        float(r["latency_ms"]["retrieval_ms"])
        for r in succeeded
        if isinstance(r.get("latency_ms"), Mapping) and r["latency_ms"].get("retrieval_ms") is not None
    ]
    gen_lat = [
        float(r["latency_ms"]["generation_ms"])
        for r in succeeded
        if isinstance(r.get("latency_ms"), Mapping) and r["latency_ms"].get("generation_ms") is not None
    ]
    total_lat = [
        float(r["latency_ms"]["total_end_to_end_ms"])
        for r in succeeded
        if isinstance(r.get("latency_ms"), Mapping) and r["latency_ms"].get("total_end_to_end_ms") is not None
    ]

    prompt_tokens_total = sum(
        int((r.get("tokens") or {}).get("prompt_tokens") or 0) for r in succeeded
    )
    output_tokens_total = sum(
        int((r.get("tokens") or {}).get("output_tokens") or 0) for r in succeeded
    )
    all_tokens_total = sum(
        int((r.get("tokens") or {}).get("total_tokens") or 0) for r in succeeded
    )
    cost_usd = calculate_api_cost_usd(
        prompt_tokens=prompt_tokens_total,
        output_tokens=output_tokens_total,
        pricing=pricing,
    )

    return {
        "execution_summary": {
            "total_questions": len(per_question_records),
            "succeeded": len(succeeded),
            "failed": len(failed),
            "not_executed": len(not_executed),
            "answerable_succeeded": n_ans,
            "unanswerable_succeeded": n_unans,
        },
        "retrieval_metrics": retrieval_summary,
        "answer_correctness": correctness_summary,
        "faithfulness": faithfulness_summary,
        "citation_quality": citation_summary,
        "abstention_quality": abstention_summary,
        "latency_ms": {
            "embed_query_ms": summarize_latencies_ms(embed_lat),
            "retrieval_ms": summarize_latencies_ms(ret_lat),
            "generation_ms": summarize_latencies_ms(gen_lat),
            "total_end_to_end_ms": summarize_latencies_ms(total_lat),
            "small_sample_note": (
                "Sample size is small (< 20); interpret median and p95 as indicative only."
                if len(total_lat) < 20
                else None
            ),
        },
        "token_and_cost": {
            "prompt_tokens": prompt_tokens_total,
            "output_tokens": output_tokens_total,
            "total_tokens": all_tokens_total,
            "estimated_cost_usd": cost_usd,
            "cost_note": (
                "Calculated from explicit ModelTokenPricing."
                if cost_usd is not None
                else "Estimated cost is omitted (None) because verified per-token API pricing was not supplied."
            ),
        },
        "errors": [
            {
                "question_id": r.get("question_id"),
                "error_code": r.get("error_code"),
                "error_message": r.get("error_message"),
            }
            for r in failed
        ],
    }


def serialize_dataclass(obj: Any) -> Any:
    """Convert nested dataclasses into JSON-safe dictionaries."""
    if obj is None:
        return None
    return asdict(obj)
