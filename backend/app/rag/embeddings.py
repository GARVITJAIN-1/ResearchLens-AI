"""Common embedding interface and Google Gemini cloud embedding provider."""

from collections.abc import Callable, Sequence
import ctypes
import logging
import math
import os
import platform
import threading
import time
from typing import Any, Protocol

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, BadRequestError
from app.rag.gemini_client import (
    AUTH_HTTP_CODES as _AUTH_HTTP_CODES,
    RETRYABLE_HTTP_CODES as _RETRYABLE_HTTP_CODES,
    create_genai_client,
    execute_with_gemini_retry,
    extract_api_error_code as _extract_api_error_code,
    is_timeout_exception as _is_timeout_exception,
)
from app.rag.models_registry import (
    EmbeddingModelSpec,
    get_embedding_model_spec,
)

logger = logging.getLogger(__name__)


class EmbeddingProviderProtocol(Protocol):
    """Abstract embedding interface decoupling callers from model backends."""

    @property
    def spec(self) -> EmbeddingModelSpec:
        """Return centralized model specification."""
        ...

    @property
    def device(self) -> str:
        """Return execution target ('cloud' for remote API providers)."""
        ...

    def embed_passages(
        self, texts: Sequence[str], *, batch_size: int = 32
    ) -> list[list[float]]:
        """Generate passage embeddings for document chunks."""
        ...

    def embed_query(self, query: str) -> list[float]:
        """Generate a single query embedding using model-specific query settings."""
        ...


def _get_process_rss_mb() -> float | None:
    """Return current process resident set size (RSS) in MB without extra dependencies."""
    try:
        if os.name == "nt":
            from ctypes import wintypes

            class _ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            kernel32.K32GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_ProcessMemoryCounters),
                wintypes.DWORD,
            ]
            kernel32.K32GetProcessMemoryInfo.restype = wintypes.BOOL

            counters = _ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
            handle = kernel32.GetCurrentProcess()
            if kernel32.K32GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return round(counters.WorkingSetSize / (1024 * 1024), 2)
        else:
            import resource

            rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if platform.system() == "Darwin":
                return round(rss_kb / (1024 * 1024), 2)
            return round(rss_kb / 1024, 2)
    except Exception:
        return None
    return None


def collect_hardware_info(
    provider: str = "gemini",
    preferred_device: str = "cloud",
) -> dict[str, Any]:
    """Return cloud execution runtime and host process telemetry without local ML runtimes."""
    return {
        "provider": provider,
        "execution_mode": "cloud_api",
        "device": preferred_device or "cloud",
        "cuda_available": False,
        "gpu_name": None,
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "rss_memory_mb": _get_process_rss_mb(),
    }


def _normalize_text(text: str) -> str:
    return " ".join(text.split()).strip()


class GeminiEmbeddingProvider:
    """Remote Google Gemini embedding provider using the official google-genai SDK."""

    def __init__(
        self,
        spec: EmbeddingModelSpec,
        *,
        api_key: str | None,
        output_dimensionality: int | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        retry_base_delay: float = 1.0,
        client: Any = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self._spec = spec
        self._api_key = (api_key or "").strip()
        self._output_dimensionality = output_dimensionality or spec.dimension
        if self._output_dimensionality != spec.dimension:
            raise BadRequestError(
                f"Configured embedding dimension {self._output_dimensionality} does not match "
                f"model '{spec.model_name}' expected dimension {spec.dimension}.",
                code="EMBEDDING_DIMENSION_MISMATCH",
            )
        self._timeout_seconds = max(1.0, float(timeout_seconds))
        self._max_retries = max(0, int(max_retries))
        self._retry_base_delay = max(0.0, float(retry_base_delay))
        self._client = client
        self._sleep_fn = sleep_fn
        self._client_lock = threading.Lock()
        self.last_load_time_seconds: float | None = 0.0

    @property
    def spec(self) -> EmbeddingModelSpec:
        return self._spec

    @property
    def device(self) -> str:
        return "cloud"

    @property
    def provider_name(self) -> str:
        return "gemini"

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
                    "to use Gemini cloud embeddings."
                ),
            )
            return self._client

    def _call_embed_api(
        self,
        *,
        contents: list[str],
        task_type: str,
    ) -> Any:
        from google.genai import types

        client = self._get_client()
        config = types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=self._output_dimensionality,
        )

        return execute_with_gemini_retry(
            lambda: client.models.embed_content(
                model=self._spec.model_name,
                contents=contents,
                config=config,
            ),
            model_name=self._spec.model_name,
            operation_name="embedding",
            timeout_seconds=self._timeout_seconds,
            max_retries=self._max_retries,
            retry_base_delay=self._retry_base_delay,
            sleep_fn=self._sleep_fn,
            api_key=self._api_key,
        )

    def _validate_and_extract_vectors(
        self,
        response: Any,
        *,
        expected_count: int,
    ) -> tuple[list[list[float]], dict[str, int]]:
        embeddings = getattr(response, "embeddings", None)
        if embeddings is None:
            raise AppError(
                "Gemini API returned an empty response with no embeddings payload.",
                code="EMBEDDING_EMPTY_RESPONSE",
                status_code=502,
            )
        if len(embeddings) != expected_count:
            raise AppError(
                f"Gemini embedding response count mismatch: expected {expected_count}, got {len(embeddings)}.",
                code="EMBEDDING_COUNT_MISMATCH",
                status_code=502,
            )

        batch_vectors: list[list[float]] = []
        token_sum = 0
        truncated_count = 0

        for idx, item in enumerate(embeddings):
            raw_values = getattr(item, "values", None)
            if raw_values is None:
                raise AppError(
                    f"Gemini embedding item {idx} has missing vector values.",
                    code="EMBEDDING_INVALID_VECTOR",
                    status_code=502,
                )
            vec = [float(v) for v in raw_values]
            if len(vec) != self._output_dimensionality:
                raise AppError(
                    f"Embedding dimension mismatch for '{self._spec.model_name}': "
                    f"expected {self._output_dimensionality}, got {len(vec)}.",
                    code="EMBEDDING_DIMENSION_MISMATCH",
                    status_code=502,
                )
            if not all(math.isfinite(v) for v in vec):
                raise AppError(
                    f"Gemini embedding vector at index {idx} contains non-finite values.",
                    code="EMBEDDING_INVALID_VECTOR",
                    status_code=502,
                )
            norm = math.sqrt(sum(v * v for v in vec))
            if norm <= 0.0:
                raise AppError(
                    f"Gemini embedding vector at index {idx} has zero L2 norm.",
                    code="EMBEDDING_INVALID_VECTOR",
                    status_code=502,
                )
            if self._spec.normalize_embeddings:
                vec = [v / norm for v in vec]
            batch_vectors.append(vec)

            stats = getattr(item, "statistics", None)
            if stats is not None:
                item_tokens = getattr(stats, "token_count", None)
                if isinstance(item_tokens, (int, float)):
                    token_sum += int(item_tokens)
                if getattr(stats, "truncated", False):
                    truncated_count += 1

        meta = getattr(response, "metadata", None)
        billable_chars = 0
        if meta is not None:
            raw_chars = getattr(meta, "billable_character_count", None)
            if isinstance(raw_chars, (int, float)):
                billable_chars = int(raw_chars)

        return batch_vectors, {
            "token_count": token_sum,
            "billable_character_count": billable_chars,
            "truncated_chunks": truncated_count,
        }

    def embed_passages_with_telemetry(
        self,
        texts: Sequence[str],
        *,
        batch_size: int = 32,
    ) -> tuple[list[list[float]], dict[str, Any]]:
        """Encode document passages via Gemini RETRIEVAL_DOCUMENT and return vectors + usage telemetry."""
        raw_list = list(texts)
        if not raw_list:
            return [], {
                "provider": "gemini",
                "model": self._spec.model_name,
                "dimension": self._output_dimensionality,
                "api_latency_seconds": 0.0,
                "batches": 0,
                "token_count": 0,
                "billable_character_count": 0,
                "truncated_chunks": 0,
            }

        cleaned = [_normalize_text(text) for text in raw_list if _normalize_text(text)]
        if not cleaned:
            return [], {
                "provider": "gemini",
                "model": self._spec.model_name,
                "dimension": self._output_dimensionality,
                "api_latency_seconds": 0.0,
                "batches": 0,
                "token_count": 0,
                "billable_character_count": 0,
                "truncated_chunks": 0,
            }

        effective_batch = max(1, min(int(batch_size), 100))
        all_vectors: list[list[float]] = []
        total_tokens = 0
        total_chars = 0
        total_truncated = 0
        batches = 0

        t0 = time.perf_counter()
        client = self._get_client()
        for start in range(0, len(cleaned), effective_batch):
            batch = cleaned[start : start + effective_batch]
            response = self._call_embed_api(
                contents=batch,
                task_type="RETRIEVAL_DOCUMENT",
            )
            vectors, batch_usage = self._validate_and_extract_vectors(
                response,
                expected_count=len(batch),
            )
            batch_tokens = batch_usage["token_count"]
            if batch_tokens == 0 and hasattr(getattr(client, "models", None), "count_tokens"):
                try:
                    ct_resp = client.models.count_tokens(
                        model=self._spec.model_name,
                        contents=batch,
                    )
                    ct_total = getattr(ct_resp, "total_tokens", None)
                    if isinstance(ct_total, (int, float)):
                        batch_tokens = int(ct_total)
                except Exception:
                    batch_tokens = 0
            all_vectors.extend(vectors)
            total_tokens += batch_tokens
            total_chars += batch_usage["billable_character_count"] or sum(len(t) for t in batch)
            total_truncated += batch_usage["truncated_chunks"]
            batches += 1

        api_latency = round(time.perf_counter() - t0, 4)
        telemetry: dict[str, Any] = {
            "provider": "gemini",
            "model": self._spec.model_name,
            "dimension": self._output_dimensionality,
            "api_latency_seconds": api_latency,
            "batches": batches,
            "token_count": total_tokens,
            "billable_character_count": total_chars,
            "truncated_chunks": total_truncated,
        }
        return all_vectors, telemetry

    def embed_passages(
        self, texts: Sequence[str], *, batch_size: int = 32
    ) -> list[list[float]]:
        """Encode passage texts in batches using Gemini RETRIEVAL_DOCUMENT."""
        vectors, _ = self.embed_passages_with_telemetry(texts, batch_size=batch_size)
        return vectors

    def embed_query(self, query: str) -> list[float]:
        """Encode a single search query remotely using Gemini RETRIEVAL_QUERY."""
        cleaned = _normalize_text(query)
        if not cleaned:
            raise BadRequestError("Query text cannot be empty.", code="EMPTY_EMBEDDING_INPUT")

        response = self._call_embed_api(
            contents=[cleaned],
            task_type="RETRIEVAL_QUERY",
        )
        vectors, _ = self._validate_and_extract_vectors(response, expected_count=1)
        return vectors[0]


class EmbeddingService:
    """Registry-backed manager enforcing cloud-only embedding execution."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._providers: dict[str, EmbeddingProviderProtocol] = {}
        self._lock = threading.Lock()

    def get_provider(self, model_name: str | None = None) -> EmbeddingProviderProtocol:
        """Return configured cloud Gemini provider; never initializes local SentenceTransformers."""
        target_name = (model_name or self._settings.resolved_embedding_model).strip()
        spec = get_embedding_model_spec(target_name)
        with self._lock:
            existing = self._providers.get(spec.model_name)
            if existing is not None:
                return existing

            configured_provider = (self._settings.EMBEDDING_PROVIDER or "").strip().lower()
            if configured_provider != "gemini":
                raise AppError(
                    f"Unsupported embedding provider '{self._settings.EMBEDDING_PROVIDER}'. "
                    "Only cloud provider 'gemini' is enabled; local inference is disabled.",
                    code="UNSUPPORTED_EMBEDDING_PROVIDER",
                    status_code=503,
                )

            if spec.provider != "gemini" or not spec.is_active:
                raise BadRequestError(
                    f"Model '{spec.model_name}' requires local SentenceTransformer inference, which is disabled. "
                    f"Use cloud model '{self._settings.resolved_embedding_model}'.",
                    code="LOCAL_INFERENCE_DISABLED",
                    details={"active_model": self._settings.resolved_embedding_model},
                )

            if not (self._settings.GEMINI_API_KEY or "").strip():
                raise AppError(
                    "GEMINI_API_KEY is not configured. Add GEMINI_API_KEY to backend/.env before generating embeddings.",
                    code="GEMINI_API_KEY_MISSING",
                    status_code=503,
                )

            provider = GeminiEmbeddingProvider(
                spec,
                api_key=self._settings.GEMINI_API_KEY,
                output_dimensionality=self._settings.EMBEDDING_DIMENSION,
                timeout_seconds=self._settings.GEMINI_TIMEOUT_SECONDS,
                max_retries=self._settings.GEMINI_MAX_RETRIES,
            )
            self._providers[spec.model_name] = provider
            return provider

    def register_provider(self, model_name: str, provider: EmbeddingProviderProtocol) -> None:
        """Inject a custom or mock provider (useful for testing)."""
        spec = get_embedding_model_spec(model_name)
        with self._lock:
            self._providers[spec.model_name] = provider

    def get_hardware_info(self) -> dict[str, Any]:
        """Return cloud execution runtime details."""
        return collect_hardware_info(
            provider=self._settings.EMBEDDING_PROVIDER,
            preferred_device=self._settings.EMBEDDING_DEVICE,
        )
