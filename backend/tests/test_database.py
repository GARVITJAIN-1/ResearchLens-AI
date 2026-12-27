"""Unit tests for PostgreSQL configuration, SQLAlchemy models, and session management."""

import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.base import Base
from app.database.session import (
    build_engine,
    build_postgres_connect_args,
    check_database_health,
    get_db,
    get_engine,
    init_db_models,
    redact_database_credentials,
    reset_engine,
)
from app.models import (
    Conversation,
    Document,
    DocumentChunk,
    DocumentStatus,
    Message,
    MessageRole,
    ProcessingStatus,
    User,
)


def test_settings_assembles_postgresql_url_from_components() -> None:
    """Settings constructs a psycopg PostgreSQL URL when DATABASE_URL is omitted."""
    settings = Settings(
        _env_file=None,
        POSTGRES_USER="alice",
        POSTGRES_PASSWORD="secret",
        POSTGRES_HOST="db.internal",
        POSTGRES_PORT=5433,
        POSTGRES_DB="research_db",
        DATABASE_URL=None,
    )

    assert settings.DATABASE_URL == "postgresql+psycopg://alice:secret@db.internal:5433/research_db"


def test_settings_parses_comma_separated_cors_origins() -> None:
    """CORS_ORIGINS accepts both JSON lists and comma-separated strings and strips trailing slashes."""
    settings = Settings(
        _env_file=None,
        CORS_ORIGINS="http://localhost:3000/, https://researchlens.example.com/",
    )

    assert settings.CORS_ORIGINS == [
        "http://localhost:3000",
        "https://researchlens.example.com",
    ]


def test_settings_rejects_invalid_log_level() -> None:
    """Invalid log levels raise a validation error at startup."""
    with pytest.raises(ValueError, match="LOG_LEVEL"):
        Settings(_env_file=None, LOG_LEVEL="VERBOSE")


def test_build_engine_configures_postgresql_dialect_without_connecting() -> None:
    """build_engine creates a valid PostgreSQL engine configuration."""
    engine = build_engine(
        "postgresql+psycopg://user:pass@localhost:5432/researchlens",
        pool_size=3,
        max_overflow=6,
    )
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.url.database == "researchlens"
        assert engine.url.port == 5432
    finally:
        engine.dispose()


def test_init_db_models_creates_expected_tables_and_crud() -> None:
    """SQLAlchemy metadata creates users, documents, conversations, and messages tables."""
    engine = build_engine("sqlite+pysqlite:///:memory:")
    try:
        init_db_models(target_engine=engine)
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())

        assert {
            "users",
            "documents",
            "document_chunks",
            "embedding_experiments",
            "conversations",
            "messages",
        }.issubset(tables)

        health = check_database_health(target_engine=engine)
        assert health.connected is True
        assert health.dialect == "sqlite"

        with Session(engine) as session:
            user = User(email="researcher@university.edu", full_name="Ada Lovelace")
            session.add(user)
            session.flush()

            doc = Document(
                owner_id=user.id,
                title="Attention Is All You Need",
                filename="stored-attention.pdf",
                original_filename="attention.pdf",
                file_hash="a" * 64,
                file_size=1024,
                storage_path="/tmp/stored-attention.pdf",
                processing_status=DocumentStatus.UPLOADED,
            )
            convo = Conversation(
                user_id=user.id,
                title="Transformer Architecture Review",
                document_scope_ids=[str(doc.id)],
            )
            session.add_all([doc, convo])
            session.flush()

            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=0,
                page_number=1,
                section_name="Abstract",
                content="We propose a new simple network architecture, the Transformer.",
                character_count=62,
                token_count=12,
                chunk_metadata={"page_number": 1},
            )
            msg = Message(
                conversation_id=convo.id,
                role=MessageRole.USER,
                content="Summarize the multi-head attention equation.",
            )
            session.add_all([chunk, msg])
            session.commit()

            assert session.query(Document).count() == 1
            assert session.query(DocumentChunk).count() == 1
            assert session.query(Conversation).count() == 1
            assert session.query(Message).count() == 1
    finally:
        engine.dispose()


def test_get_db_dependency_yields_and_closes_session(monkeypatch) -> None:
    """get_db yields an active Session and handles exceptions safely."""
    reset_engine()
    engine = build_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr("app.database.session._engine", engine)

    from app.database import session as session_module

    session_module.SessionLocal.configure(bind=engine)
    gen = get_db()
    db = next(gen)
    assert isinstance(db, Session)
    assert db.is_active

    with pytest.raises(StopIteration):
        next(gen)

    engine.dispose()
    reset_engine()


def test_relationship_cascade_and_set_null_behavior() -> None:
    """Deleting User sets nullable FKs to NULL; deleting Conversation cascades Messages."""
    engine = build_engine("sqlite+pysqlite:///:memory:")
    try:
        init_db_models(target_engine=engine)
        with Session(engine) as session:
            user = User(email="cascade@university.edu", full_name="Grace Hopper")
            session.add(user)
            session.flush()

            doc = Document(
                owner_id=user.id,
                title="Compiler Foundations",
                filename="stored-compilers.pdf",
                original_filename="compilers.pdf",
                file_hash="b" * 64,
                file_size=2048,
                storage_path="/tmp/stored-compilers.pdf",
                processing_status=ProcessingStatus.COMPLETED,
            )
            convo = Conversation(user_id=user.id, title="Compiler Discussion")
            session.add_all([doc, convo])
            session.flush()

            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=0,
                page_number=1,
                content="Linkers resolve symbolic references across object modules.",
                character_count=58,
                token_count=10,
            )
            msg = Message(
                conversation_id=convo.id,
                role=MessageRole.USER,
                content="Explain linker design.",
            )
            session.add_all([chunk, msg])
            session.commit()
            chunk_id = chunk.id
            msg_id = msg.id

            session.delete(user)
            session.commit()

            preserved_doc = session.get(Document, doc.id)
            preserved_convo = session.get(Conversation, convo.id)
            assert preserved_doc is not None
            assert preserved_doc.owner_id is None
            assert preserved_convo is not None
            assert preserved_convo.user_id is None

            session.delete(preserved_doc)
            session.delete(preserved_convo)
            session.commit()
            assert session.get(DocumentChunk, chunk_id) is None
            assert session.get(Message, msg_id) is None
    finally:
        engine.dispose()


def test_check_database_health_handles_unreachable_connection() -> None:
    """check_database_health reports connected=False cleanly when DB is unreachable."""
    unreachable_engine = build_engine(
        "postgresql+psycopg://user:pass@127.0.0.1:59999/nonexistent",
        pool_timeout=1,
    )
    try:
        result = check_database_health(target_engine=unreachable_engine)
        assert result.connected is False
        assert result.dialect == "postgresql"
        assert result.error is not None
    finally:
        unreachable_engine.dispose()


def test_neon_postgresql_url_normalization_ssl_and_credential_redaction() -> None:
    """Neon postgresql:// URLs normalize to psycopg v3, enforce SSL, and redact passwords."""
    settings = Settings(
        _env_file=None,
        DATABASE_URL="postgresql://neondb_owner:supersecret123@ep-cool-mode-123456-pooler.us-east-2.aws.neon.tech/neondb",
        DB_POOL_RECYCLE=300,
        DB_CONNECT_TIMEOUT=10,
    )
    assert settings.DATABASE_URL is not None
    assert settings.DATABASE_URL.startswith("postgresql+psycopg://")

    connect_args = build_postgres_connect_args(
        settings.DATABASE_URL,
        connect_timeout=settings.DB_CONNECT_TIMEOUT,
        ssl_mode=settings.DB_SSL_MODE,
    )
    assert connect_args["sslmode"] == "require"
    assert connect_args["connect_timeout"] == 10

    engine = build_engine(
        settings.DATABASE_URL,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=settings.DB_POOL_RECYCLE,
        connect_timeout=settings.DB_CONNECT_TIMEOUT,
    )
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.driver == "psycopg"
        assert engine.pool._recycle == 300
    finally:
        engine.dispose()

    raw_err = (
        "connection failed for "
        "postgresql+psycopg://neondb_owner:supersecret123@ep-cool-mode.aws.neon.tech/neondb"
    )
    masked = redact_database_credentials(raw_err)
    assert "supersecret123" not in masked
    assert "neondb_owner:***@ep-cool-mode.aws.neon.tech/neondb" in masked
