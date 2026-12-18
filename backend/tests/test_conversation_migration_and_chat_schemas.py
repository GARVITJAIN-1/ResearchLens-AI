"""Phase 9.2 unit tests for Alembic migration 0004, Message defaults, and Pydantic chat schemas."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import uuid

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from pydantic import ValidationError
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database.session import build_engine, init_db_models
from app.models import Conversation, Message, MessageRole
from app.schemas import (
    AnswerSectionsResponse,
    ChatTurnRequest,
    ChatTurnResponse,
    CitationSourceMetadata,
    ConversationHistoryResponse,
    ConversationResponse,
    DirectEvidenceCitation,
    GroundedAnswerResponse,
    MessageResponse,
    RagMetadataSummary,
    RetrievalStrategy,
)

_BACKEND_DIR = Path(__file__).resolve().parents[1]


def _make_alembic_config(db_url: str) -> Config:
    # Avoid loading alembic.ini via fileConfig(), which disables existing module loggers in-process.
    cfg = Config()
    cfg.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def test_alembic_chain_and_upgrade_downgrade_preserves_existing_messages(tmp_path: Path) -> None:
    """Migration 0004 upgrades from 0003 with safe defaults, downgrades cleanly, and preserves rows."""
    db_path = tmp_path / "alembic_phase9_2.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    cfg = _make_alembic_config(db_url)

    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["20261217_0004"]
    rev_0004 = script.get_revision("20261217_0004")
    assert rev_0004 is not None
    assert rev_0004.down_revision == "20261217_0003"

    # Upgrade only to 0003 and seed pre-Phase-9.2 Conversation + Message rows.
    command.upgrade(cfg, "20261217_0003")
    engine = build_engine(db_url)
    try:
        cols_before = {col["name"] for col in inspect(engine).get_columns("messages")}
        assert "abstained" not in cols_before
        assert "rag_metadata_json" not in cols_before

        convo_id = uuid.uuid4().hex
        msg_id = uuid.uuid4().hex
        now_iso = datetime.now(timezone.utc).isoformat()
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO conversations (id, user_id, title, document_scope_ids, created_at, updated_at) "
                    "VALUES (:id, NULL, :title, :scope, :created_at, :updated_at)"
                ),
                {
                    "id": convo_id,
                    "title": "Existing Session",
                    "scope": json.dumps([]),
                    "created_at": now_iso,
                    "updated_at": now_iso,
                },
            )
            conn.execute(
                text(
                    "INSERT INTO messages (id, conversation_id, role, content, citations_json, created_at, updated_at) "
                    "VALUES (:id, :convo_id, :role, :content, :citations, :created_at, :updated_at)"
                ),
                {
                    "id": msg_id,
                    "convo_id": convo_id,
                    "role": "ASSISTANT",
                    "content": "Legacy persisted assistant message.",
                    "citations": json.dumps([{"page_number": 2}]),
                    "created_at": now_iso,
                    "updated_at": now_iso,
                },
            )

        # Upgrade to head (0004) and confirm existing row gets safe server defaults.
        command.upgrade(cfg, "head")
        cols_after = {col["name"]: col for col in inspect(engine).get_columns("messages")}
        assert "abstained" in cols_after
        assert "rag_metadata_json" in cols_after
        assert cols_after["abstained"]["nullable"] is False
        assert cols_after["rag_metadata_json"]["nullable"] is False

        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT role, content, citations_json, abstained, rag_metadata_json "
                    "FROM messages WHERE id = :id"
                ),
                {"id": msg_id},
            ).mappings().one()
            assert row["role"] == "ASSISTANT"
            assert row["content"] == "Legacy persisted assistant message."
            assert json.loads(row["citations_json"]) == [{"page_number": 2}]
            assert bool(row["abstained"]) is False
            assert json.loads(row["rag_metadata_json"]) == {}

        # Downgrade back to 0003 and verify existing message survives intact.
        command.downgrade(cfg, "20261217_0003")
        cols_downgraded = {col["name"] for col in inspect(engine).get_columns("messages")}
        assert "abstained" not in cols_downgraded
        assert "rag_metadata_json" not in cols_downgraded
        with engine.connect() as conn:
            preserved = conn.execute(
                text("SELECT content FROM messages WHERE id = :id"),
                {"id": msg_id},
            ).scalar_one()
            assert preserved == "Legacy persisted assistant message."

        # Re-upgrade cleanly to head.
        command.upgrade(cfg, "head")
    finally:
        engine.dispose()


def test_new_message_creation_defaults_and_backward_compatible_roles() -> None:
    """New ORM Messages receive safe abstained/rag_metadata_json defaults and preserve MessageRole."""
    engine = build_engine("sqlite+pysqlite:///:memory:")
    try:
        init_db_models(target_engine=engine)
        with Session(engine) as session:
            convo = Conversation(title="Phase 9.2 Test Session", document_scope_ids=[])
            session.add(convo)
            session.flush()

            user_msg = Message(
                conversation_id=convo.id,
                role=MessageRole.USER,
                content="What datasets are evaluated?",
            )
            assistant_msg = Message(
                conversation_id=convo.id,
                role=MessageRole.ASSISTANT,
                content="SWaT and WADI are evaluated.",
                citations_json=[{"citation_id": "C1", "page_number": 4}],
            )
            system_msg = Message(
                conversation_id=convo.id,
                role=MessageRole.SYSTEM,
                content="Session initialized.",
            )
            session.add_all([user_msg, assistant_msg, system_msg])
            session.commit()
            session.refresh(user_msg)
            session.refresh(assistant_msg)

            assert user_msg.abstained is False
            assert user_msg.rag_metadata_json == {}
            assert assistant_msg.abstained is False
            assert assistant_msg.rag_metadata_json == {}

            serialized_msg = MessageResponse.model_validate(assistant_msg)
            assert serialized_msg.role == MessageRole.ASSISTANT
            assert serialized_msg.abstained is False
            assert serialized_msg.rag_metadata_json == {}

            serialized_convo = ConversationResponse.model_validate(convo)
            assert len(serialized_convo.messages) == 3

            # Backward-compatible manual MessageResponse construction without new optional keys
            legacy_dto = MessageResponse(
                id=user_msg.id,
                conversation_id=convo.id,
                role=MessageRole.USER,
                content="Hello",
                citations_json=[],
                created_at=user_msg.created_at,
                updated_at=user_msg.updated_at,
            )
            assert legacy_dto.abstained is False
            assert legacy_dto.rag_metadata_json == {}
    finally:
        engine.dispose()


def test_chat_turn_request_validation_and_empty_scope_preservation() -> None:
    """Validate question bounds, strategy enum, top_k bounds, UUIDs, and empty scope [] vs None."""
    doc_a = uuid.uuid4()
    doc_b = uuid.uuid4()

    default_req = ChatTurnRequest(question="What threshold does Eq. (5) define?")
    assert default_req.document_ids is None
    assert default_req.retrieval_strategy is None
    assert default_req.top_k == 10

    # Length boundaries: 1 and 4000 succeed; empty, blank, and 4001 fail.
    min_req = ChatTurnRequest(question="?", top_k=1)
    assert min_req.question == "?"
    assert min_req.top_k == 1

    max_req = ChatTurnRequest(question="a" * 4000, top_k=50, retrieval_strategy="hybrid")
    assert len(max_req.question) == 4000
    assert max_req.retrieval_strategy == RetrievalStrategy.HYBRID
    assert max_req.top_k == 50

    for bad_q in ("", "   \n\t  ", "a" * 4001):
        with pytest.raises(ValidationError):
            ChatTurnRequest(question=bad_q)

    # Retrieval strategy validation
    for strategy in ("hybrid", "bm25", "dense"):
        req = ChatTurnRequest(question="Check strategy", retrieval_strategy=strategy)
        assert req.retrieval_strategy == RetrievalStrategy(strategy)

    with pytest.raises(ValidationError):
        ChatTurnRequest(question="Check strategy", retrieval_strategy="semantic_only")  # type: ignore[arg-type]

    # top_k bounds
    for bad_k in (0, -5, 51):
        with pytest.raises(ValidationError):
            ChatTurnRequest(question="Check top_k", top_k=bad_k)

    # UUID deduplication and explicit empty scope [] preserved (never coerced to None)
    dedup_req = ChatTurnRequest(
        question="Compare papers",
        document_ids=[str(doc_a), str(doc_b), str(doc_a)],  # type: ignore[list-item]
    )
    assert dedup_req.document_ids == [doc_a, doc_b]

    empty_scope_req = ChatTurnRequest(question="Search selected", document_ids=[])
    assert empty_scope_req.document_ids is not None
    assert empty_scope_req.document_ids == []

    with pytest.raises(ValidationError):
        ChatTurnRequest(question="Bad UUID", document_ids=["not-a-uuid"])  # type: ignore[list-item]


@pytest.mark.parametrize(
    ("field_name", "field_value"),
    [
        ("abstained", True),
        ("rag_metadata_json", {"generation_model": "override"}),
        ("generation_model", "gemini-2.5-pro"),
        ("citation_verification_status", "verified"),
        ("role", "assistant"),
        ("citations_json", [{"citation_id": "C99"}]),
    ],
)
def test_chat_turn_request_rejects_server_controlled_fields(
    field_name: str,
    field_value: object,
) -> None:
    """Clients cannot supply server-controlled grounding, telemetry, or verification fields."""
    payload = {"question": "What F1 score is reported?", field_name: field_value}
    with pytest.raises(ValidationError):
        ChatTurnRequest.model_validate(payload)


def test_chat_response_schemas_serialization() -> None:
    """Grounded chat turn, citation provenance, telemetry, and history schemas serialize cleanly."""
    convo_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    chunk_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    citation = CitationSourceMetadata(
        citation_id="C1",
        chunk_id=chunk_id,
        document_id=doc_id,
        document_title="CPS Causal Intrusion Detection",
        original_filename="cps_causal.pdf",
        authors=["A. Researcher"],
        publication_year=2025,
        page_number=7,
        section_name="3.4 Thresholding",
        chunk_index=14,
        excerpt="Eq. (5) compares the weighted score S_t against threshold tau.",
        retrieval_sources=["dense", "bm25"],
        dense_score=0.79,
        bm25_score=14.5,
        rrf_score=0.032,
        verified=True,
    )
    answer = GroundedAnswerResponse(
        abstained=False,
        abstention_reason=None,
        grounded=True,
        answer_sections=AnswerSectionsResponse(
            direct_evidence=[
                DirectEvidenceCitation(
                    statement="Eq. (5) uses threshold tau.",
                    citation_ids=["C1"],
                )
            ],
            explanation="The detection rule compares S_t against threshold tau [C1].",
            conflicts_or_gaps=None,
        ),
        citations=[citation],
    )
    telemetry = RagMetadataSummary(
        retrieval_strategy=RetrievalStrategy.HYBRID,
        embedding_model="gemini-embedding-001",
        generation_model="gemini-2.5-flash",
        contextualize_prompt_version="contextualize-v1.0.0",
        qa_prompt_version="grounded-qa-v1.0.0",
        rewritten_query="What threshold does Eq. (5) use?",
        retrieval_latency_ms=215.4,
        embed_latency_ms=110.2,
        dense_search_latency_ms=80.1,
        bm25_search_latency_ms=25.0,
        fusion_latency_ms=0.1,
        generation_latency_ms=780.0,
        retrieved_chunks_count=10,
        hydrated_chunks_count=10,
        context_chunks_used=8,
        context_chars_used=4200,
        prompt_tokens=1200,
        output_tokens=180,
        total_tokens=1380,
    )
    user_msg = MessageResponse(
        id=uuid.uuid4(),
        conversation_id=convo_id,
        role=MessageRole.USER,
        content="What threshold does Eq. (5) use?",
        citations_json=[],
        abstained=False,
        rag_metadata_json={},
        created_at=now,
        updated_at=now,
    )
    assistant_msg = MessageResponse(
        id=uuid.uuid4(),
        conversation_id=convo_id,
        role=MessageRole.ASSISTANT,
        content=answer.answer_sections.explanation,
        citations_json=[citation.model_dump(mode="json")],
        abstained=False,
        rag_metadata_json=telemetry.model_dump(mode="json"),
        created_at=now,
        updated_at=now,
    )
    turn = ChatTurnResponse(
        conversation_id=convo_id,
        user_message=user_msg,
        assistant_message=assistant_msg,
        answer=answer,
        telemetry=telemetry,
    )

    dumped = turn.model_dump(mode="json")
    assert dumped["conversation_id"] == str(convo_id)
    assert dumped["answer"]["citations"][0]["citation_id"] == "C1"
    assert dumped["answer"]["citations"][0]["verified"] is True
    assert dumped["telemetry"]["retrieval_strategy"] == "hybrid"
    assert dumped["assistant_message"]["abstained"] is False

    history = ConversationHistoryResponse(
        conversation_id=convo_id,
        title="Threshold Review",
        document_scope_ids=[str(doc_id)],
        messages=[user_msg, assistant_msg],
        total_messages=2,
    )
    assert history.total_messages == 2
    assert len(history.messages) == 2
