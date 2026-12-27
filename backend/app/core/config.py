"""Application configuration loaded securely from environment variables."""

from functools import lru_cache
import json
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent


def normalize_postgres_url(url: str) -> str:
    """Ensure PostgreSQL URLs explicitly use the installed psycopg v3 driver."""
    stripped = url.strip()
    if stripped.startswith("postgres://"):
        return "postgresql+psycopg://" + stripped[len("postgres://") :]
    if stripped.startswith("postgresql://"):
        return "postgresql+psycopg://" + stripped[len("postgresql://") :]
    return stripped


class Settings(BaseSettings):
    """Typed runtime configuration for ResearchLens AI (cloud services only)."""

    model_config = SettingsConfigDict(
        env_file=(str(_BACKEND_DIR / ".env"), str(_ROOT_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "ResearchLens AI"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    # Neon PostgreSQL (no silent localhost fallback)
    POSTGRES_HOST: str | None = None
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str | None = None
    POSTGRES_USER: str | None = None
    POSTGRES_PASSWORD: str | None = None
    DATABASE_URL: str | None = None

    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 300
    DB_CONNECT_TIMEOUT: int = 15
    DB_SSL_MODE: str | None = None
    DB_ECHO: bool = False

    # Phase 2: Document Ingestion & Chunking limits
    MAX_UPLOAD_SIZE_MB: int = 25
    MAX_PDF_PAGES: int = 200
    MAX_FILES_PER_UPLOAD: int = 10
    DEFAULT_CHUNK_SIZE: int = 500
    DEFAULT_CHUNK_OVERLAP: int = 50

    # Phase 3 & 6: Cloud Embeddings (Google Gemini) & Qdrant Cloud
    GEMINI_API_KEY: str | None = None
    EMBEDDING_PROVIDER: str = "gemini"
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSION: int = 384
    GEMINI_TIMEOUT_SECONDS: float = 30.0
    GEMINI_MAX_RETRIES: int = 3

    # Phase 9.1: Cloud LLM Generation (Google Gemini)
    GEMINI_CHAT_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_QUERY_REWRITE_MODEL: str | None = None
    GEMINI_GENERATION_TEMPERATURE: float = Field(default=0.1, ge=0.0, le=2.0)
    GEMINI_MAX_OUTPUT_TOKENS: int = Field(default=1500, ge=64, le=8192)
    GEMINI_GENERATION_TIMEOUT_SECONDS: float = Field(default=45.0, ge=1.0)
    RAG_MAX_HISTORY_TURNS: int = Field(default=6, ge=0, le=50)
    RAG_MAX_CONTEXT_CHUNKS: int = Field(default=10, ge=1, le=50)
    RAG_MAX_CONTEXT_CHARS: int = Field(default=24000, ge=500, le=200000)

    DEFAULT_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_BATCH_SIZE: int = 32
    EMBEDDING_DEVICE: str = "cloud"
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION_PREFIX: str = "researchlens"
    QDRANT_TIMEOUT_SECONDS: float = 15.0

    # Phase 5: Tigris S3-compatible Object Storage
    TIGRIS_ACCESS_KEY_ID: str | None = None
    TIGRIS_SECRET_ACCESS_KEY: str | None = None
    TIGRIS_ENDPOINT_URL: str | None = None
    TIGRIS_REGION: str = "auto"
    TIGRIS_BUCKET_NAME: str = "researchlens-documents"
    TIGRIS_PRESIGNED_URL_TTL_SECONDS: int = 300

    # Phase 8.3: In-Memory Okapi BM25 & Hybrid Retrieval (RRF)
    BM25_K1: float = Field(default=1.5, ge=0.0)
    BM25_B: float = Field(default=0.75, ge=0.0, le=1.0)
    RRF_K: int = Field(default=60, ge=1)
    HYBRID_CANDIDATE_K: int = Field(default=25, ge=1)
    RETRIEVAL_TOP_K: int = Field(default=10, ge=1)

    @property
    def max_upload_size_bytes(self) -> int:
        """Maximum permitted PDF upload size in bytes."""
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def resolved_embedding_model(self) -> str:
        """Active configured cloud embedding model name."""
        return (self.EMBEDDING_MODEL or self.DEFAULT_EMBEDDING_MODEL).strip()

    @property
    def resolved_chat_model(self) -> str:
        """Active configured cloud chat generation model name."""
        return self.GEMINI_CHAT_MODEL.strip()

    @property
    def resolved_query_rewrite_model(self) -> str:
        """Model used for query contextualization, defaulting to GEMINI_CHAT_MODEL."""
        if self.GEMINI_QUERY_REWRITE_MODEL and self.GEMINI_QUERY_REWRITE_MODEL.strip():
            return self.GEMINI_QUERY_REWRITE_MODEL.strip()
        return self.resolved_chat_model

    @field_validator("GEMINI_CHAT_MODEL")
    @classmethod
    def validate_chat_model(cls, value: str) -> str:
        """Ensure GEMINI_CHAT_MODEL is a non-empty model identifier."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("GEMINI_CHAT_MODEL must not be empty.")
        return cleaned

    @field_validator("GEMINI_QUERY_REWRITE_MODEL", mode="before")
    @classmethod
    def normalize_query_rewrite_model(cls, value: object) -> str | None:
        """Normalize empty query rewrite model strings to None so chat model is used."""
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        """Support either JSON array strings or comma-separated origin lists."""
        if isinstance(value, list):
            return [str(origin).strip().rstrip("/") for origin in value if str(origin).strip().rstrip("/")]
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [
                        str(origin).strip().rstrip("/")
                        for origin in parsed
                        if str(origin).strip().rstrip("/")
                    ]
            return [
                origin.strip().rstrip("/")
                for origin in stripped.split(",")
                if origin.strip().rstrip("/")
            ]
        raise ValueError("CORS_ORIGINS must be a list or comma-separated string.")

    @field_validator("LOG_LEVEL")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        """Normalize and validate log level strings."""
        normalized = value.strip().upper()
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if normalized not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of {sorted(valid_levels)}")
        return normalized

    @model_validator(mode="after")
    def assemble_database_url(self) -> "Settings":
        """Normalize DATABASE_URL or build from explicit Postgres components without localhost fallback."""
        if self.DATABASE_URL:
            self.DATABASE_URL = normalize_postgres_url(self.DATABASE_URL)
        elif self.POSTGRES_HOST and self.POSTGRES_USER and self.POSTGRES_DB:
            password = self.POSTGRES_PASSWORD or ""
            self.DATABASE_URL = (
                f"postgresql+psycopg://{self.POSTGRES_USER}:{password}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
