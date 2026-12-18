"""Google Gemini cloud LLM generation provider with structured JSON output and safety checks."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
import json
import logging
import re
import threading
import time
from typing import Any, Protocol

from pydantic import BaseModel, Field, ValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, BadRequestError
from app.rag.gemini_client import (
    create_genai_client,
    execute_with_gemini_retry,
    sanitize_gemini_error_text,
)
from app.rag.prompts import (
    CONTEXTUALIZE_PROMPT_VERSION,
    CONTEXTUALIZE_SYSTEM_INSTRUCTION,
    GROUNDED_QA_PROMPT_VERSION,
    GROUNDED_QA_SYSTEM_INSTRUCTION,
    ChatHistoryTurn,
    EvidencePromptChunk,
    build_contextualize_contents,
    build_grounded_qa_contents,
)

logger = logging.getLogger(__name__)

_CITATION_REF_RE = re.compile(r"\[(C\d+)\]")
_SAFETY_BLOCK_FINISH_REASONS = frozenset(
    {
        "SAFETY",
        "BLOCKLIST",
        "PROHIBITED_CONTENT",
        "SPII",
        "RECITATION",
        "IMAGE_SAFETY",
        "IMAGE_PROHIBITED_CONTENT",
        "IMAGE_RECITATION",
    }
)
_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class DirectEvidenceItem(BaseModel):
    """Single factual statement directly backed by cited evidence chunk IDs."""

    statement: str = Field(min_length=1)
    citation_ids: list[str] = Field(default_factory=list)


class GroundedAnswerOutput(BaseModel):
    """Structured Gemini response schema enforcing evidence vs. explanation separation."""

    abstained: bool
    abstention_reason: str | None = None
    direct_evidence: list[DirectEvidenceItem] = Field(default_factory=list)
    explanation: str = ""
    conflicts_or_gaps: str | None = None


class ContextualizedQueryOutput(BaseModel):
    """Structured Gemini response schema for follow-up query rewriting."""

    standalone_query: str = Field(min_length=1)
    was_rewritten: bool = False


class GenerationResult(BaseModel):
    """Grounded generation output plus model, prompt version, citation, and usage metadata."""

    answer: GroundedAnswerOutput
    model: str
    prompt_version: str
    used_citation_ids: list[str] = Field(default_factory=list)
    usage: dict[str, int] = Field(default_factory=dict)
    latency_ms: float = 0.0


class ContextualizationResult(BaseModel):
    """Query contextualization output plus execution telemetry."""

    standalone_query: str
    was_rewritten: bool
    model: str
    prompt_version: str
    usage: dict[str, int] = Field(default_factory=dict)
    latency_ms: float = 0.0


class GenerationProviderProtocol(Protocol):
    """Abstract cloud LLM generation interface decoupling callers from SDK specifics."""

    def contextualize_question(
        self,
        *,
        question: str,
        chat_history: Sequence[ChatHistoryTurn | Mapping[str, str]] | None = None,
    ) -> ContextualizationResult:
        """Rewrite a follow-up question into a standalone query when chat history is present."""
        ...

    def generate_grounded_answer(
        self,
        *,
        question: str,
        evidence_chunks: Sequence[EvidencePromptChunk],
        chat_history: Sequence[ChatHistoryTurn | Mapping[str, str]] | None = None,
    ) -> GenerationResult:
        """Generate a structured, citation-grounded answer or abstain when evidence is insufficient."""
        ...


def _normalize_enum_name(value: Any) -> str:
    if value is None:
        return ""
    name = getattr(value, "name", None)
    if isinstance(name, str) and name:
        return name.upper()
    raw = str(value).strip()
    if "." in raw:
        raw = raw.rsplit(".", 1)[-1]
    return raw.upper()


def _extract_usage_metadata(response: Any) -> dict[str, int]:
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return {
            "prompt_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "thoughts_tokens": 0,
        }
    prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
    output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
    total_tokens = int(getattr(usage, "total_token_count", 0) or 0)
    thoughts_tokens = int(getattr(usage, "thoughts_token_count", 0) or 0)
    return {
        "prompt_tokens": prompt_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens or (prompt_tokens + output_tokens),
        "thoughts_tokens": thoughts_tokens,
    }


def _check_safety_and_finish_reason(response: Any) -> str:
    """Validate response was not blocked by safety filters and return normalized finish reason."""
    prompt_feedback = getattr(response, "prompt_feedback", None)
    if prompt_feedback is not None:
        block_reason = _normalize_enum_name(getattr(prompt_feedback, "block_reason", None))
        if block_reason and block_reason != "BLOCK_REASON_UNSPECIFIED":
            raise AppError(
                f"Gemini blocked the prompt due to policy/safety filters ({block_reason}).",
                code="GEMINI_SAFETY_BLOCKED",
                status_code=502,
                details={"block_reason": block_reason},
            )

    candidates = getattr(response, "candidates", None) or []
    if candidates:
        finish_reason = _normalize_enum_name(getattr(candidates[0], "finish_reason", None))
        if finish_reason in _SAFETY_BLOCK_FINISH_REASONS:
            raise AppError(
                f"Gemini blocked the generated response due to safety/policy filters ({finish_reason}).",
                code="GEMINI_SAFETY_BLOCKED",
                status_code=502,
                details={"finish_reason": finish_reason},
            )
        return finish_reason
    return ""


def _extract_raw_text(response: Any) -> str:
    """Extract raw response text or serialized parsed payload from GenerateContentResponse."""
    text = getattr(response, "text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()

    candidates = getattr(response, "candidates", None) or []
    if candidates:
        content = getattr(candidates[0], "content", None)
        parts = getattr(content, "parts", None) or []
        chunks = [
            str(getattr(part, "text", ""))
            for part in parts
            if isinstance(getattr(part, "text", None), str)
        ]
        joined = "".join(chunks).strip()
        if joined:
            return joined

    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, BaseModel):
        return parsed.model_dump_json()
    if isinstance(parsed, dict):
        return json.dumps(parsed)
    return ""


def _parse_json_object(response: Any, *, finish_reason: str, api_key: str) -> dict[str, Any]:
    """Parse structured JSON object from Gemini response, raising AppError on invalid JSON."""
    raw_text = _extract_raw_text(response)
    if not raw_text:
        raise AppError(
            "Gemini returned an empty generation response.",
            code="GEMINI_INVALID_RESPONSE",
            status_code=502,
            details={"finish_reason": finish_reason or None},
        )

    cleaned = _JSON_FENCE_RE.sub("", raw_text).strip()
    try:
        loaded = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        detail = (
            "Gemini generation was truncated at max_output_tokens before completing JSON."
            if finish_reason == "MAX_TOKENS"
            else sanitize_gemini_error_text(str(exc), api_key=api_key)
        )
        raise AppError(
            f"Gemini returned malformed structured JSON output: {detail}",
            code="GEMINI_INVALID_RESPONSE",
            status_code=502,
        ) from exc

    if not isinstance(loaded, dict):
        raise AppError(
            "Gemini structured output must be a JSON object.",
            code="GEMINI_INVALID_RESPONSE",
            status_code=502,
        )
    return loaded


def _validate_grounded_answer(
    payload: dict[str, Any],
    *,
    valid_citation_ids: set[str],
) -> tuple[GroundedAnswerOutput, list[str]]:
    """Validate GroundedAnswerOutput schema, citation IDs, and abstention invariants."""
    try:
        answer = GroundedAnswerOutput.model_validate(payload)
    except ValidationError as exc:
        raise AppError(
            "Gemini returned an invalid grounded-answer schema.",
            code="GEMINI_INVALID_RESPONSE",
            status_code=502,
            details={"validation_errors": exc.errors()},
        ) from exc

    used_ids: list[str] = []
    seen_ids: set[str] = set()
    invalid_ids: set[str] = set()

    for item in answer.direct_evidence:
        if not item.citation_ids:
            raise AppError(
                "Gemini returned direct_evidence without supporting citation_ids.",
                code="GEMINI_INVALID_CITATIONS",
                status_code=502,
            )
        normalized_item_ids: list[str] = []
        for raw_cid in item.citation_ids:
            cid = str(raw_cid).strip().strip("[]")
            if cid not in valid_citation_ids:
                invalid_ids.add(cid)
            else:
                normalized_item_ids.append(cid)
                if cid not in seen_ids:
                    seen_ids.add(cid)
                    used_ids.append(cid)
        item.citation_ids = normalized_item_ids

        for inline_cid in _CITATION_REF_RE.findall(item.statement):
            if inline_cid not in valid_citation_ids:
                invalid_ids.add(inline_cid)
            elif inline_cid not in seen_ids:
                seen_ids.add(inline_cid)
                used_ids.append(inline_cid)

    for inline_cid in _CITATION_REF_RE.findall(answer.explanation):
        if inline_cid not in valid_citation_ids:
            invalid_ids.add(inline_cid)
        elif inline_cid not in seen_ids:
            seen_ids.add(inline_cid)
            used_ids.append(inline_cid)

    if invalid_ids:
        raise AppError(
            f"Gemini referenced unknown citation IDs: {sorted(invalid_ids)}.",
            code="GEMINI_INVALID_CITATIONS",
            status_code=502,
            details={"invalid_citation_ids": sorted(invalid_ids)},
        )

    if answer.abstained:
        reason = (answer.abstention_reason or "").strip()
        answer.abstention_reason = (
            reason or "Insufficient evidence in retrieved research paper excerpts."
        )
        if not answer.explanation.strip():
            answer.explanation = answer.abstention_reason
        return answer, []

    if not answer.direct_evidence:
        raise AppError(
            "Gemini returned a non-abstained answer with no cited direct_evidence.",
            code="GEMINI_INVALID_RESPONSE",
            status_code=502,
        )

    if not answer.explanation.strip():
        raise AppError(
            "Gemini returned a non-abstained answer with an empty explanation.",
            code="GEMINI_INVALID_RESPONSE",
            status_code=502,
        )

    return answer, used_ids


class GeminiGenerationProvider:
    """Cloud-only Google Gemini LLM provider with structured JSON output."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        api_key: str | None = None,
        chat_model: str | None = None,
        query_rewrite_model: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        retry_base_delay: float = 1.0,
        max_history_turns: int | None = None,
        max_context_chunks: int | None = None,
        max_context_chars: int | None = None,
        client: Any = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        cfg = settings or get_settings()
        self._api_key = (cfg.GEMINI_API_KEY if api_key is None else api_key) or ""
        self._api_key = self._api_key.strip()
        self._chat_model = (chat_model or cfg.resolved_chat_model).strip()
        self._query_rewrite_model = (
            query_rewrite_model or cfg.resolved_query_rewrite_model
        ).strip()
        self._temperature = (
            cfg.GEMINI_GENERATION_TEMPERATURE
            if temperature is None
            else float(temperature)
        )
        self._max_output_tokens = (
            cfg.GEMINI_MAX_OUTPUT_TOKENS
            if max_output_tokens is None
            else int(max_output_tokens)
        )
        self._timeout_seconds = max(
            1.0,
            float(
                cfg.GEMINI_GENERATION_TIMEOUT_SECONDS
                if timeout_seconds is None
                else timeout_seconds
            ),
        )
        self._max_retries = max(
            0, int(cfg.GEMINI_MAX_RETRIES if max_retries is None else max_retries)
        )
        self._retry_base_delay = max(0.0, float(retry_base_delay))
        self._max_history_turns = (
            cfg.RAG_MAX_HISTORY_TURNS
            if max_history_turns is None
            else max(0, int(max_history_turns))
        )
        self._max_context_chunks = (
            cfg.RAG_MAX_CONTEXT_CHUNKS
            if max_context_chunks is None
            else max(1, int(max_context_chunks))
        )
        self._max_context_chars = (
            cfg.RAG_MAX_CONTEXT_CHARS
            if max_context_chars is None
            else max(500, int(max_context_chars))
        )
        self._client = client
        self._sleep_fn = sleep_fn
        self._client_lock = threading.Lock()

    @property
    def chat_model(self) -> str:
        """Configured Gemini model name for grounded answer generation."""
        return self._chat_model

    @property
    def query_rewrite_model(self) -> str:
        """Configured Gemini model name for query contextualization."""
        return self._query_rewrite_model

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        with self._client_lock:
            if self._client is not None:
                return self._client
            self._client = create_genai_client(
                api_key=self._api_key,
                timeout_seconds=self._timeout_seconds,
                missing_key_message=(
                    "GEMINI_API_KEY is missing. Configure GEMINI_API_KEY in backend/.env "
                    "to use Gemini cloud generation."
                ),
            )
            return self._client

    def _call_generate_content(
        self,
        *,
        model_name: str,
        contents: str,
        system_instruction: str,
        response_schema: type[BaseModel],
        temperature: float,
        max_output_tokens: int,
        operation_name: str,
    ) -> Any:
        from google.genai import types

        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json",
            response_schema=response_schema,
        )

        return execute_with_gemini_retry(
            lambda: client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            ),
            model_name=model_name,
            operation_name=operation_name,
            timeout_seconds=self._timeout_seconds,
            max_retries=self._max_retries,
            retry_base_delay=self._retry_base_delay,
            sleep_fn=self._sleep_fn,
            api_key=self._api_key,
        )

    def contextualize_question(
        self,
        *,
        question: str,
        chat_history: Sequence[ChatHistoryTurn | Mapping[str, str]] | None = None,
    ) -> ContextualizationResult:
        """Rewrite a follow-up question into a standalone query when history exists."""
        cleaned_question = " ".join((question or "").split()).strip()
        if not cleaned_question:
            raise BadRequestError(
                "Question text cannot be empty.",
                code="EMPTY_GENERATION_INPUT",
            )

        if not chat_history or self._max_history_turns <= 0:
            return ContextualizationResult(
                standalone_query=cleaned_question,
                was_rewritten=False,
                model=self._query_rewrite_model,
                prompt_version=CONTEXTUALIZE_PROMPT_VERSION,
                usage={
                    "prompt_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "thoughts_tokens": 0,
                },
                latency_ms=0.0,
            )

        contents = build_contextualize_contents(
            question=cleaned_question,
            chat_history=chat_history,
            max_turns=self._max_history_turns,
        )

        t0 = time.perf_counter()
        response = self._call_generate_content(
            model_name=self._query_rewrite_model,
            contents=contents,
            system_instruction=CONTEXTUALIZE_SYSTEM_INSTRUCTION,
            response_schema=ContextualizedQueryOutput,
            temperature=0.0,
            max_output_tokens=256,
            operation_name="query_contextualization",
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        finish_reason = _check_safety_and_finish_reason(response)
        payload = _parse_json_object(
            response,
            finish_reason=finish_reason,
            api_key=self._api_key,
        )
        try:
            parsed = ContextualizedQueryOutput.model_validate(payload)
        except ValidationError as exc:
            raise AppError(
                "Gemini returned an invalid contextualized-query schema.",
                code="GEMINI_INVALID_RESPONSE",
                status_code=502,
                details={"validation_errors": exc.errors()},
            ) from exc

        standalone_query = " ".join(parsed.standalone_query.split()).strip()
        if not standalone_query:
            raise AppError(
                "Gemini contextualization returned an empty standalone_query.",
                code="GEMINI_INVALID_RESPONSE",
                status_code=502,
            )

        usage = _extract_usage_metadata(response)
        logger.info(
            "Gemini query contextualization completed",
            extra={
                "extra_fields": {
                    "model": self._query_rewrite_model,
                    "prompt_version": CONTEXTUALIZE_PROMPT_VERSION,
                    "was_rewritten": parsed.was_rewritten,
                    "latency_ms": latency_ms,
                    **usage,
                }
            },
        )
        return ContextualizationResult(
            standalone_query=standalone_query,
            was_rewritten=parsed.was_rewritten,
            model=self._query_rewrite_model,
            prompt_version=CONTEXTUALIZE_PROMPT_VERSION,
            usage=usage,
            latency_ms=latency_ms,
        )

    def generate_grounded_answer(
        self,
        *,
        question: str,
        evidence_chunks: Sequence[EvidencePromptChunk],
        chat_history: Sequence[ChatHistoryTurn | Mapping[str, str]] | None = None,
    ) -> GenerationResult:
        """Generate a structured, citation-grounded answer or explicit abstention."""
        cleaned_question = " ".join((question or "").split()).strip()
        if not cleaned_question:
            raise BadRequestError(
                "Question text cannot be empty.",
                code="EMPTY_GENERATION_INPUT",
            )

        if not evidence_chunks:
            reason = "No retrieved research paper excerpts were provided."
            return GenerationResult(
                answer=GroundedAnswerOutput(
                    abstained=True,
                    abstention_reason=reason,
                    direct_evidence=[],
                    explanation=reason,
                    conflicts_or_gaps=None,
                ),
                model=self._chat_model,
                prompt_version=GROUNDED_QA_PROMPT_VERSION,
                used_citation_ids=[],
                usage={
                    "prompt_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "thoughts_tokens": 0,
                },
                latency_ms=0.0,
            )

        contents, included_chunks = build_grounded_qa_contents(
            question=cleaned_question,
            evidence_chunks=evidence_chunks,
            chat_history=chat_history,
            max_history_turns=self._max_history_turns,
            max_chunks=self._max_context_chunks,
            max_chars=self._max_context_chars,
        )
        if not included_chunks:
            reason = "Retrieved research paper excerpts contained no readable text."
            return GenerationResult(
                answer=GroundedAnswerOutput(
                    abstained=True,
                    abstention_reason=reason,
                    direct_evidence=[],
                    explanation=reason,
                    conflicts_or_gaps=None,
                ),
                model=self._chat_model,
                prompt_version=GROUNDED_QA_PROMPT_VERSION,
                used_citation_ids=[],
                usage={
                    "prompt_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "thoughts_tokens": 0,
                },
                latency_ms=0.0,
            )

        valid_citation_ids = {chunk.citation_id.strip() for chunk in included_chunks}

        t0 = time.perf_counter()
        response = self._call_generate_content(
            model_name=self._chat_model,
            contents=contents,
            system_instruction=GROUNDED_QA_SYSTEM_INSTRUCTION,
            response_schema=GroundedAnswerOutput,
            temperature=self._temperature,
            max_output_tokens=self._max_output_tokens,
            operation_name="grounded_generation",
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        finish_reason = _check_safety_and_finish_reason(response)
        payload = _parse_json_object(
            response,
            finish_reason=finish_reason,
            api_key=self._api_key,
        )
        answer, used_ids = _validate_grounded_answer(
            payload,
            valid_citation_ids=valid_citation_ids,
        )

        usage = _extract_usage_metadata(response)
        logger.info(
            "Gemini grounded generation completed",
            extra={
                "extra_fields": {
                    "model": self._chat_model,
                    "prompt_version": GROUNDED_QA_PROMPT_VERSION,
                    "abstained": answer.abstained,
                    "citation_count": len(used_ids),
                    "context_chunks": len(included_chunks),
                    "latency_ms": latency_ms,
                    **usage,
                }
            },
        )
        return GenerationResult(
            answer=answer,
            model=self._chat_model,
            prompt_version=GROUNDED_QA_PROMPT_VERSION,
            used_citation_ids=used_ids,
            usage=usage,
            latency_ms=latency_ms,
        )
