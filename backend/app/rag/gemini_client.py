"""Shared Google Gemini cloud SDK client, retry/backoff, and error classification."""

from __future__ import annotations

from collections.abc import Callable
import logging
import re
import time
from typing import Any, TypeVar

from app.core.exceptions import AppError

logger = logging.getLogger(__name__)

T = TypeVar("T")

RETRYABLE_HTTP_CODES = frozenset({408, 429, 500, 502, 503, 504})
AUTH_HTTP_CODES = frozenset({401, 403})

_URL_KEY_PARAM_RE = re.compile(r"([?&]key=)([^&\s]+)", re.IGNORECASE)


def sanitize_gemini_error_text(text: str, *, api_key: str | None = None) -> str:
    """Redact API keys and URL key query parameters from error/log strings."""
    cleaned = str(text or "")
    if api_key:
        stripped_key = api_key.strip()
        if stripped_key:
            cleaned = cleaned.replace(stripped_key, "***")
    return _URL_KEY_PARAM_RE.sub(r"\1***", cleaned)


def is_timeout_exception(exc: Exception) -> bool:
    """Return True if an exception represents a request or transport timeout."""
    name = type(exc).__name__.lower()
    if isinstance(exc, TimeoutError) or "timeout" in name:
        return True
    try:
        import httpx

        if isinstance(exc, httpx.TimeoutException):
            return True
    except Exception:
        pass
    return False


def extract_api_error_code(exc: Exception) -> int | None:
    """Extract numeric HTTP status code from a google-genai APIError if present."""
    code = getattr(exc, "code", None)
    if isinstance(code, int):
        return code
    return None


def create_genai_client(
    *,
    api_key: str | None,
    timeout_seconds: float,
    missing_key_message: str = (
        "GEMINI_API_KEY is missing. Configure GEMINI_API_KEY in backend/.env "
        "to use Gemini cloud services."
    ),
) -> Any:
    """Initialize a Google GenAI SDK client with an explicit HTTP timeout."""
    cleaned_key = (api_key or "").strip()
    if not cleaned_key:
        raise AppError(
            missing_key_message,
            code="GEMINI_API_KEY_MISSING",
            status_code=503,
        )

    from google import genai
    from google.genai import types

    timeout_ms = int(max(1.0, float(timeout_seconds)) * 1000)
    return genai.Client(
        api_key=cleaned_key,
        http_options=types.HttpOptions(timeout=timeout_ms),
    )


def execute_with_gemini_retry(
    operation: Callable[[], T],
    *,
    model_name: str,
    operation_name: str,
    timeout_seconds: float,
    max_retries: int = 3,
    retry_base_delay: float = 1.0,
    sleep_fn: Callable[[float], None] = time.sleep,
    api_key: str | None = None,
) -> T:
    """Execute a Gemini SDK call with exponential backoff and structured AppError mapping."""
    from google.genai import errors as genai_errors

    resolved_max_retries = max(0, int(max_retries))
    resolved_base_delay = max(0.0, float(retry_base_delay))
    last_exc: Exception | None = None

    for attempt in range(resolved_max_retries + 1):
        try:
            return operation()
        except AppError:
            raise
        except genai_errors.APIError as exc:
            last_exc = exc
            status_code = extract_api_error_code(exc)
            safe_detail = sanitize_gemini_error_text(str(exc), api_key=api_key)

            if status_code in AUTH_HTTP_CODES:
                raise AppError(
                    "Gemini API authentication or permission failed. Verify GEMINI_API_KEY.",
                    code="GEMINI_AUTH_ERROR",
                    status_code=503,
                ) from exc

            if status_code is not None and status_code not in RETRYABLE_HTTP_CODES:
                raise AppError(
                    f"Gemini {operation_name} request rejected (HTTP {status_code}): {safe_detail}",
                    code="GEMINI_BAD_REQUEST" if 400 <= status_code < 500 else "GEMINI_API_ERROR",
                    status_code=400 if 400 <= status_code < 500 else 502,
                ) from exc

            if attempt < resolved_max_retries:
                delay = resolved_base_delay * (2**attempt)
                logger.warning(
                    "Transient Gemini API error; retrying request",
                    extra={
                        "extra_fields": {
                            "operation": operation_name,
                            "model": model_name,
                            "attempt": attempt + 1,
                            "max_retries": resolved_max_retries,
                            "http_code": status_code,
                            "backoff_seconds": delay,
                        }
                    },
                )
                if delay > 0:
                    sleep_fn(delay)
                continue

            if status_code == 429:
                raise AppError(
                    "Gemini API rate limit exceeded after retries.",
                    code="GEMINI_RATE_LIMIT_EXCEEDED",
                    status_code=429,
                ) from exc
            if status_code == 408:
                raise AppError(
                    f"Gemini {operation_name} request timed out (HTTP 408).",
                    code="GEMINI_TIMEOUT",
                    status_code=504,
                ) from exc
            raise AppError(
                f"Gemini API failed after retries (HTTP {status_code}): {safe_detail}",
                code="GEMINI_API_ERROR",
                status_code=502,
            ) from exc
        except Exception as exc:
            last_exc = exc
            is_timeout = is_timeout_exception(exc)
            is_transient = is_timeout or isinstance(exc, (ConnectionError, OSError))
            safe_detail = sanitize_gemini_error_text(str(exc), api_key=api_key)

            if is_transient and attempt < resolved_max_retries:
                delay = resolved_base_delay * (2**attempt)
                logger.warning(
                    "Transient Gemini transport error; retrying request",
                    extra={
                        "extra_fields": {
                            "operation": operation_name,
                            "model": model_name,
                            "attempt": attempt + 1,
                            "max_retries": resolved_max_retries,
                            "error_type": type(exc).__name__,
                            "backoff_seconds": delay,
                        }
                    },
                )
                if delay > 0:
                    sleep_fn(delay)
                continue

            if is_timeout:
                raise AppError(
                    f"Gemini {operation_name} request timed out after {timeout_seconds}s.",
                    code="GEMINI_TIMEOUT",
                    status_code=504,
                ) from exc
            raise AppError(
                f"Gemini {operation_name} request failed: {safe_detail}",
                code="GEMINI_API_ERROR",
                status_code=502,
            ) from exc

    safe_last = sanitize_gemini_error_text(str(last_exc), api_key=api_key)
    raise AppError(
        f"Gemini {operation_name} request failed: {safe_last}",
        code="GEMINI_API_ERROR",
        status_code=502,
    )
