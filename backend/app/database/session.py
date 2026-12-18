"""SQLAlchemy engine construction, Neon-compatible pooling, SSL, and health checks."""

from collections.abc import Generator
from dataclasses import dataclass
import logging
import re
import time
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings, normalize_postgres_url
from app.core.exceptions import DatabaseConnectionError
from app.database.base import Base

logger = logging.getLogger(__name__)

_LOCAL_POSTGRES_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "postgres"})
_URL_CREDENTIALS_PATTERN = re.compile(r"(postgres(?:ql)?(?:\+\w+)?://[^:/@\s]+:)([^@\s]+)(@)")


@dataclass(frozen=True)
class DatabaseHealthResult:
    """Result of a PostgreSQL / database connectivity probe."""

    connected: bool
    dialect: str
    latency_ms: float | None = None
    error: str | None = None


def redact_database_credentials(message: str) -> str:
    """Mask any PostgreSQL password embedded in exception strings or URLs."""
    return _URL_CREDENTIALS_PATTERN.sub(r"\1***\3", message)


def build_postgres_connect_args(
    database_url: str,
    *,
    connect_timeout: int = 15,
    ssl_mode: str | None = None,
) -> dict[str, Any]:
    """Build psycopg v3 connect_args enforcing SSL for remote/Neon hosts."""
    connect_args: dict[str, Any] = {"connect_timeout": connect_timeout}
    parsed = make_url(database_url)
    query_ssl = parsed.query.get("sslmode")

    if ssl_mode:
        connect_args["sslmode"] = ssl_mode
    elif not query_ssl:
        host = (parsed.host or "").strip().lower()
        if host and host not in _LOCAL_POSTGRES_HOSTS:
            connect_args["sslmode"] = "require"

    return connect_args


def build_engine(
    database_url: str,
    *,
    echo: bool = False,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_timeout: int = 30,
    pool_recycle: int = 300,
    connect_timeout: int = 15,
    ssl_mode: str | None = None,
) -> Engine:
    """Create a configured SQLAlchemy Engine supporting Neon pooled PostgreSQL."""
    normalized_url = normalize_postgres_url(database_url)
    if normalized_url.startswith("sqlite"):
        engine = create_engine(
            normalized_url,
            echo=echo,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

        @event.listens_for(engine, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    connect_args = build_postgres_connect_args(
        normalized_url,
        connect_timeout=connect_timeout,
        ssl_mode=ssl_mode,
    )

    return create_engine(
        normalized_url,
        echo=echo,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=pool_timeout,
        pool_recycle=pool_recycle,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def _create_default_engine(settings: Settings | None = None) -> Engine:
    cfg = settings or get_settings()
    if not cfg.DATABASE_URL:
        raise DatabaseConnectionError(
            "DATABASE_URL is not configured. Set the Neon PostgreSQL connection string in backend/.env."
        )
    return build_engine(
        cfg.DATABASE_URL,
        echo=cfg.DB_ECHO,
        pool_size=cfg.DB_POOL_SIZE,
        max_overflow=cfg.DB_MAX_OVERFLOW,
        pool_timeout=cfg.DB_POOL_TIMEOUT,
        pool_recycle=cfg.DB_POOL_RECYCLE,
        connect_timeout=cfg.DB_CONNECT_TIMEOUT,
        ssl_mode=cfg.DB_SSL_MODE,
    )


_engine: Engine | None = None
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False)


def get_engine(settings: Settings | None = None) -> Engine:
    """Return the singleton SQLAlchemy Engine, initializing it lazily."""
    global _engine
    if _engine is None:
        _engine = _create_default_engine(settings)
        SessionLocal.configure(bind=_engine)
    return _engine


def reset_engine() -> None:
    """Dispose and clear the cached engine (primarily for testing)."""
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy Session."""
    get_engine()
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db_models(target_engine: Engine | None = None) -> None:
    """Create database tables from registered SQLAlchemy metadata."""
    import app.models  # noqa: F401 - ensure all ORM models are registered on Base.metadata

    engine = target_engine or get_engine()
    Base.metadata.create_all(bind=engine)


def check_database_health(target_engine: Engine | None = None) -> DatabaseHealthResult:
    """Execute a lightweight SELECT 1 query to verify database connectivity."""
    try:
        engine = target_engine or get_engine()
    except DatabaseConnectionError as exc:
        return DatabaseHealthResult(
            connected=False,
            dialect="postgresql",
            error=exc.code,
        )
    dialect = engine.dialect.name
    start = time.perf_counter()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return DatabaseHealthResult(
            connected=True,
            dialect=dialect,
            latency_ms=elapsed_ms,
        )
    except SQLAlchemyError as exc:
        logger.warning(
            "Database health check failed",
            extra={
                "extra_fields": {
                    "dialect": dialect,
                    "error": redact_database_credentials(str(exc)),
                }
            },
        )
        return DatabaseHealthResult(
            connected=False,
            dialect=dialect,
            error=exc.__class__.__name__,
        )
