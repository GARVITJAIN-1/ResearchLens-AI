"""Phase 9.4 offline API integration tests for conversations and grounded RAG chat endpoints."""

from __future__ import annotations

from collections.abc import Generator
import json
from pathlib import Path
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.api.routes.conversations import (
    get_bm25_retriever,
    get_current_actor_id,
    get_generation_provider,
)
from app.api.routes.embeddings import get_embedding_service, get_vector_store
from app.core.config import Settings
from app.database.base import Base
from app.database.session import build_engine, get_db, reset_engine
from app.main import create_app
from app.models import (
    Document,
    DocumentChunk,
    EmbeddingStatus,
    ProcessingStatus,
    User,
)
from app.rag.bm25 import BM25Retriever
from app.rag.embeddings import EmbeddingService, GeminiEmbeddingProvider
from app.rag.llm import GeminiGenerationProvider
from app.rag.models_registry import get_embedding_model_spec
from app.rag.vector_store import QdrantVectorStore


class _ControllableGenAIClient:
    """Fake google-genai client supporting both embed_content and generate_content."""

    def __init__(self, generate_handler) -> None:
        self._generate_handler = generate_handler
        self.generate_calls: list[dict] = []
        self.embed_calls: list[dict] = []
        self.models = self

    def embed_content(self, *, model: str, contents: list[str], config: object):
        self.embed_calls.append({"model": model, "contents": list(contents)})
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[1.0] + [0.0] * 383, statistics=None)
                for _ in contents
            ]
        )

    def generate_content(self, *, model: str, contents: str, config: object):
        idx = len(self.generate_calls)
        self.generate_calls.append({"model": model, "contents": contents, "config": config})
        return self._generate_handler(idx, model, contents, config)


class _FakeQdrantClient:
    """Fake Qdrant client with controllable search results and outage simulation."""

    def __init__(self, hits_provider) -> None:
        self._hits_provider = hits_provider
        self.calls: list[dict] = []
        self.should_fail = False

    def collection_exists(self, _name: str) -> bool:
        if self.should_fail:
            raise RuntimeError("Qdrant Cloud cluster unreachable")
        return True

    def get_collection(self, _name: str):
        return SimpleNamespace(
            config=SimpleNamespace(params=SimpleNamespace(vectors=SimpleNamespace(size=384)))
        )

    def query_points(self, *, collection_name, query, query_filter, limit, with_payload):
        if self.should_fail:
            raise RuntimeError("Qdrant Cloud timeout")
        filter_doc_ids = None
        if query_filter and getattr(query_filter, "must", None):
            cond = query_filter.must[0]
            filter_doc_ids = list(getattr(cond.match, "any", []) or [])
        self.calls.append({"filter_doc_ids": filter_doc_ids, "limit": limit})
        rows = self._hits_provider(filter_doc_ids, limit)
        points = [
            SimpleNamespace(
                id=str(uuid.uuid4()),
                score=score,
                payload={
                    "document_id": did,
                    "chunk_id": cid,
                    "chunk_index": 0,
                    "page_number": page,
                    "title": "Qdrant Payload Title",
                    "section_name": "Section",
                    "embedding_model": "gemini-embedding-001",
                    "metadata": {},
                },
            )
            for cid, did, page, score in rows
        ]
        return SimpleNamespace(points=points)


def _gen_response(payload: dict | str, *, finish_reason: str = "STOP") -> SimpleNamespace:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return SimpleNamespace(
        text=text,
        candidates=[
            SimpleNamespace(
                finish_reason=finish_reason,
                content=SimpleNamespace(parts=[SimpleNamespace(text=text)]),
            )
        ],
        prompt_feedback=None,
        usage_metadata=SimpleNamespace(
            prompt_token_count=180,
            candidates_token_count=55,
            total_token_count=235,
            thoughts_token_count=0,
        ),
    )


def _seed_doc(
    db,
    *,
    title: str,
    text: str,
    owner_id: uuid.UUID | None = None,
    page_number: int = 4,
) -> tuple[Document, DocumentChunk]:
    doc = Document(
        owner_id=owner_id,
        filename=f"{uuid.uuid4()}.pdf",
        original_filename=f"{title.lower().replace(' ', '_')}.pdf",
        file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
        file_size=4096,
        title=title,
        authors=["J. Researcher"],
        publication_year=2025,
        total_pages=12,
        total_chunks=1,
        processing_status=ProcessingStatus.COMPLETED,
        embedding_status=EmbeddingStatus.COMPLETED,
        storage_path=f"pdfs/{uuid.uuid4()}.pdf",
    )
    db.add(doc)
    db.flush()

    chunk = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        page_number=page_number,
        section_name="4.1 Results",
        content=text,
        character_count=len(text),
        token_count=max(1, len(text.split())),
        chunk_metadata={"page_number": page_number},
    )
    db.add(chunk)
    db.commit()
    return doc, chunk


@pytest.fixture
def chat_api_env(tmp_path: Path) -> Generator[dict[str, object], None, None]:
    """Isolated FastAPI TestClient wired to SQLite and controllable fake cloud clients."""
    reset_engine()
    db_file = tmp_path / "phase94_chat_api.db"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"
    secret_api_key = "secret-gemini-api-key-phase94"

    settings = Settings(
        _env_file=None,
        APP_NAME="ResearchLens Phase 9.4 Test",
        APP_ENV="test",
        LOG_LEVEL="WARNING",
        DATABASE_URL=db_url,
        GEMINI_API_KEY=secret_api_key,
        GEMINI_MAX_RETRIES=0,
        CORS_ORIGINS=["http://localhost:3000"],
    )

    engine = build_engine(db_url)
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    state: dict[str, object] = {
        "actor_user_id": None,
        "qdrant_rows": [],
        "mode": "grounded",
    }

    def generate_handler(_idx, _model, contents, _config):
        mode = state["mode"]
        if mode == "rate_limit":
            raise genai_errors.APIError(429, {"error": {"message": "Quota exceeded"}})
        if mode == "timeout":
            raise TimeoutError("Gemini upstream timeout")
        if mode == "auth_error":
            raise genai_errors.APIError(
                403,
                {"error": {"message": f"Invalid key {secret_api_key}"}},
            )
        if mode == "bad_citations":
            return _gen_response(
                {
                    "abstained": False,
                    "abstention_reason": None,
                    "direct_evidence": [{"statement": "Claim.", "citation_ids": ["C99"]}],
                    "explanation": "Fabricated citation [C99].",
                    "conflicts_or_gaps": None,
                }
            )
        if mode == "abstain":
            return _gen_response(
                {
                    "abstained": True,
                    "abstention_reason": "Retrieved papers do not report training carbon emissions.",
                    "direct_evidence": [],
                    "explanation": "The selected papers do not mention training carbon emissions.",
                    "conflicts_or_gaps": None,
                }
            )
        if "was_rewritten" in str(getattr(_config, "response_schema", "")) or "ContextualizedQueryOutput" in str(getattr(_config, "response_schema", "")):
            return _gen_response(
                {
                    "standalone_query": "What ROC-AUC does Table 4 report?",
                    "was_rewritten": True,
                }
            )
        return _gen_response(
            {
                "abstained": False,
                "abstention_reason": None,
                "direct_evidence": [
                    {
                        "statement": "Evidence extracted from source C1.",
                        "citation_ids": ["C1"],
                    }
                ],
                "explanation": "Based on the retrieved study, the metric is reported cleanly [C1].",
                "conflicts_or_gaps": None,
            }
        )

    fake_genai = _ControllableGenAIClient(generate_handler)
    fake_qdrant = _FakeQdrantClient(
        lambda filter_ids, _limit: [
            r for r in state["qdrant_rows"] if filter_ids is None or r[1] in filter_ids
        ]
    )

    spec = get_embedding_model_spec("gemini-embedding-001")
    emb_service = EmbeddingService(settings)
    emb_service.register_provider(
        "gemini-embedding-001",
        GeminiEmbeddingProvider(spec, api_key=secret_api_key, client=fake_genai),
    )
    vector_store = QdrantVectorStore(settings, client=fake_qdrant)
    bm25_retriever = BM25Retriever(settings)
    gen_provider = GeminiGenerationProvider(settings, client=fake_genai)

    app = create_app(settings_override=settings)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_actor_id] = lambda: state["actor_user_id"]
    app.dependency_overrides[get_embedding_service] = lambda: emb_service
    app.dependency_overrides[get_vector_store] = lambda: vector_store
    app.dependency_overrides[get_bm25_retriever] = lambda: bm25_retriever
    app.dependency_overrides[get_generation_provider] = lambda: gen_provider

    with TestClient(app) as client:
        yield {
            "client": client,
            "Session": TestingSession,
            "state": state,
            "fake_genai": fake_genai,
            "fake_qdrant": fake_qdrant,
            "secret_key": secret_api_key,
        }

    engine.dispose()
    reset_engine()


def test_conversation_crud_endpoints(chat_api_env: dict[str, object]) -> None:
    """Test POST, GET list, GET detail, PATCH update, and DELETE cascade for conversations."""
    client: TestClient = chat_api_env["client"]  # type: ignore[assignment]
    Session = chat_api_env["Session"]  # type: ignore[assignment]

    with Session() as db:
        doc_a, _ = _seed_doc(db, title="Doc A", text="Content A.")
        doc_b, _ = _seed_doc(db, title="Doc B", text="Content B.")

    # Create (spoofed user_id in request body must be ignored)
    spoof_uid = str(uuid.uuid4())
    create_resp = client.post(
        "/api/conversations",
        json={
            "title": "CPS Intrusion Session",
            "user_id": spoof_uid,
            "document_scope_ids": [str(doc_a.id)],
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    convo_id = created["id"]
    assert created["user_id"] is None
    assert created["title"] == "CPS Intrusion Session"
    assert created["document_scope_ids"] == [str(doc_a.id)]
    assert created["messages"] == []

    # List
    list_resp = client.get("/api/conversations?limit=10&offset=0")
    assert list_resp.status_code == 200
    assert list_resp.json()["pagination"]["total"] == 1
    assert list_resp.json()["items"][0]["id"] == convo_id

    # Detail
    detail_resp = client.get(f"/api/conversations/{convo_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == convo_id

    # Patch title & scope
    patch_resp = client.patch(
        f"/api/conversations/{convo_id}",
        json={"title": "Updated Scope Session", "document_scope_ids": [str(doc_b.id)]},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == "Updated Scope Session"
    assert patch_resp.json()["document_scope_ids"] == [str(doc_b.id)]

    # Reject unknown field on PATCH
    bad_patch = client.patch(f"/api/conversations/{convo_id}", json={"user_id": spoof_uid})
    assert bad_patch.status_code == 422

    # Delete
    del_resp = client.delete(f"/api/conversations/{convo_id}")
    assert del_resp.status_code == 200
    assert del_resp.json() == {"deleted": True, "conversation_id": convo_id}

    # Missing after deletion
    assert client.get(f"/api/conversations/{convo_id}").status_code == 404


def test_chat_endpoint_grounded_citations_history_override_and_empty_scope(
    chat_api_env: dict[str, object],
) -> None:
    """Verify grounded RAG turn, citations, multi-turn history, explicit override, and [] empty scope."""
    client: TestClient = chat_api_env["client"]  # type: ignore[assignment]
    Session = chat_api_env["Session"]  # type: ignore[assignment]
    state: dict[str, object] = chat_api_env["state"]  # type: ignore[assignment]
    fake_genai: _ControllableGenAIClient = chat_api_env["fake_genai"]  # type: ignore[assignment]

    with Session() as db:
        doc_a, chunk_a = _seed_doc(
            db,
            title="Causal SWaT Study",
            text="SWaT detects 23 of 26 attack scenarios with DPIT-301 threshold tau=0.49.",
            page_number=7,
        )
        doc_b, chunk_b = _seed_doc(
            db,
            title="Hybrid Ensemble Study",
            text="Table 4 reports weighted ensemble ROC-AUC 0.9725 and F1 0.9690.",
            page_number=13,
        )

    state["qdrant_rows"] = [
        (str(chunk_a.id), str(doc_a.id), 7, 0.88),
        (str(chunk_b.id), str(doc_b.id), 13, 0.91),
    ]

    convo_id = client.post(
        "/api/conversations",
        json={"title": "Grounded QA Thread", "document_scope_ids": [str(doc_a.id)]},
    ).json()["id"]

    # 1. Grounded turn inheriting conversation scope [doc_a]
    resp1 = client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"question": "What threshold tau is used on SWaT?"},
    )
    assert resp1.status_code == 200
    body1 = resp1.json()
    assert body1["conversation_id"] == convo_id
    assert body1["user_message"]["content"] == "What threshold tau is used on SWaT?"
    assert body1["answer"]["grounded"] is True
    assert body1["answer"]["abstained"] is False
    assert len(body1["answer"]["answer_sections"]["direct_evidence"]) == 1
    assert len(body1["answer"]["citations"]) == 1
    cit1 = body1["answer"]["citations"][0]
    assert cit1["document_id"] == str(doc_a.id)
    assert cit1["document_title"] == "Causal SWaT Study"
    assert cit1["page_number"] == 7
    assert "DPIT-301" in cit1["excerpt"]
    assert body1["telemetry"]["retrieval_strategy"] == "hybrid"

    # 2. Follow-up with explicit document_ids=[doc_b] override (contextualized query + preserves history)
    resp2 = client.post(
        f"/api/conversations/{convo_id}/messages",
        json={
            "question": "What ROC-AUC does it report in Table 4?",
            "document_ids": [str(doc_b.id)],
            "retrieval_strategy": "bm25",
            "top_k": 5,
        },
    )
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["answer"]["citations"][0]["document_id"] == str(doc_b.id)
    assert body2["answer"]["citations"][0]["document_title"] == "Hybrid Ensemble Study"
    assert body2["answer"]["citations"][0]["page_number"] == 13
    assert body2["telemetry"]["retrieval_strategy"] == "bm25"
    assert body2["telemetry"]["rewritten_query"] == "What ROC-AUC does Table 4 report?"

    # History persisted in chronological order (2 user + 2 assistant)
    convo_detail = client.get(f"/api/conversations/{convo_id}").json()
    assert len(convo_detail["messages"]) == 4

    # 3. Explicit empty document_ids=[] must NEVER perform unrestricted retrieval
    gen_calls_before = len(fake_genai.generate_calls)
    resp_empty = client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"question": "Does it search all papers?", "document_ids": []},
    )
    assert resp_empty.status_code == 200
    empty_body = resp_empty.json()
    assert empty_body["answer"]["abstained"] is True
    assert empty_body["answer"]["grounded"] is False
    assert empty_body["answer"]["citations"] == []
    assert len(fake_genai.generate_calls) == gen_calls_before

    # 4. Model Gate 2 abstention
    state["mode"] = "abstain"
    resp_abstain = client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"question": "What carbon emissions did training produce?"},
    )
    assert resp_abstain.status_code == 200
    abstain_body = resp_abstain.json()
    assert abstain_body["answer"]["abstained"] is True
    assert abstain_body["answer"]["citations"] == []
    assert "carbon emissions" in abstain_body["answer"]["abstention_reason"].lower()


def test_validation_missing_and_cross_user_isolation(chat_api_env: dict[str, object]) -> None:
    """Verify 422 validation errors, 404 missing conversations, and cross-user isolation."""
    client: TestClient = chat_api_env["client"]  # type: ignore[assignment]
    Session = chat_api_env["Session"]  # type: ignore[assignment]
    state: dict[str, object] = chat_api_env["state"]  # type: ignore[assignment]

    with Session() as db:
        alice = User(email="alice@lab.edu", full_name="Alice")
        bob = User(email="bob@lab.edu", full_name="Bob")
        db.add_all([alice, bob])
        db.flush()
        doc_alice, chunk_alice = _seed_doc(db, title="Alice Paper", text="Alice text.", owner_id=alice.id)

    state["qdrant_rows"] = [(str(chunk_alice.id), str(doc_alice.id), 4, 0.9)]
    state["actor_user_id"] = alice.id

    convo_id = client.post(
        "/api/conversations",
        json={"title": "Alice Private Thread", "document_scope_ids": [str(doc_alice.id)]},
    ).json()["id"]

    # Invalid request payloads -> 422
    for bad_payload in [
        {"question": "   "},
        {"question": "x" * 4001},
        {"question": "Valid?", "retrieval_strategy": "vector_only"},
        {"question": "Valid?", "top_k": 0},
        {"question": "Valid?", "top_k": 51},
        {"question": "Valid?", "abstained": True},
        {"question": "Valid?", "rag_metadata_json": {"generation_model": "override"}},
    ]:
        resp = client.post(f"/api/conversations/{convo_id}/messages", json=bad_payload)
        assert resp.status_code == 422
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    # Missing conversation -> 404 across endpoints
    missing_id = str(uuid.uuid4())
    assert client.get(f"/api/conversations/{missing_id}").status_code == 404
    assert client.patch(f"/api/conversations/{missing_id}", json={"title": "X"}).status_code == 404
    assert client.delete(f"/api/conversations/{missing_id}").status_code == 404
    assert (
        client.post(f"/api/conversations/{missing_id}/messages", json={"question": "Hello?"}).status_code
        == 404
    )

    # Cross-user isolation: Bob cannot see, modify, delete, or ask in Alice's conversation
    state["actor_user_id"] = bob.id
    assert client.get("/api/conversations").json()["pagination"]["total"] == 0
    assert client.get(f"/api/conversations/{convo_id}").status_code == 404
    assert client.patch(f"/api/conversations/{convo_id}", json={"title": "Hijack"}).status_code == 404
    assert client.delete(f"/api/conversations/{convo_id}").status_code == 404
    assert (
        client.post(f"/api/conversations/{convo_id}/messages", json={"question": "Leak?"}).status_code
        == 404
    )


def test_upstream_failures_atomic_rollback_and_sanitized_errors(
    chat_api_env: dict[str, object],
    monkeypatch,
) -> None:
    """Verify upstream 429/504/503/502/DB errors preserve atomicity and leak no secrets/excerpts."""
    client: TestClient = chat_api_env["client"]  # type: ignore[assignment]
    Session = chat_api_env["Session"]  # type: ignore[assignment]
    state: dict[str, object] = chat_api_env["state"]  # type: ignore[assignment]
    fake_qdrant: _FakeQdrantClient = chat_api_env["fake_qdrant"]  # type: ignore[assignment]
    secret_key: str = chat_api_env["secret_key"]  # type: ignore[assignment]

    secret_excerpt = "CONFIDENTIAL_EXCERPT_TOKEN_DO_NOT_LEAK"
    with Session() as db:
        doc, chunk = _seed_doc(db, title="Failure Test Paper", text=secret_excerpt)

    state["qdrant_rows"] = [(str(chunk.id), str(doc.id), 4, 0.9)]
    convo_id = client.post(
        "/api/conversations",
        json={"title": "Failure Atomicity", "document_scope_ids": [str(doc.id)]},
    ).json()["id"]

    # 1. Gemini 429 / 504 / 403 auth / invalid citations -> safe HTTP codes & zero orphan messages
    for mode, expected_status, expected_code in [
        ("rate_limit", 429, "GEMINI_RATE_LIMIT_EXCEEDED"),
        ("timeout", 504, "GEMINI_TIMEOUT"),
        ("auth_error", 503, "GEMINI_AUTH_ERROR"),
        ("bad_citations", 502, "GEMINI_INVALID_CITATIONS"),
    ]:
        state["mode"] = mode
        resp = client.post(
            f"/api/conversations/{convo_id}/messages",
            json={"question": "Check upstream failure?"},
        )
        assert resp.status_code == expected_status
        body_text = resp.text
        assert resp.json()["error"]["code"] == expected_code
        assert secret_key not in body_text
        assert secret_excerpt not in body_text

    # 2. Qdrant outage -> 503 QDRANT_UNAVAILABLE
    state["mode"] = "grounded"
    fake_qdrant.should_fail = True
    q_resp = client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"question": "Check Qdrant failure?"},
    )
    assert q_resp.status_code == 503
    assert q_resp.json()["error"]["code"] == "QDRANT_UNAVAILABLE"
    assert secret_excerpt not in q_resp.text
    fake_qdrant.should_fail = False

    # 3. DB failure on persist_chat_turn -> 503 DATABASE_CONNECTION_ERROR (rolls back USER & ASSISTANT)
    import sqlalchemy.orm

    orig_flush = sqlalchemy.orm.Session.flush

    def selective_fail_flush(self, objects=None):
        if any(obj.__class__.__name__ == "Message" for obj in self.new):
            raise SQLAlchemyError("postgresql+psycopg://neondb_owner:pw@host/db failed")
        return orig_flush(self, objects)

    monkeypatch.setattr(sqlalchemy.orm.Session, "flush", selective_fail_flush)
    db_resp = client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"question": "Check DB commit rollback?"},
    )
    monkeypatch.undo()
    assert db_resp.status_code == 503
    assert db_resp.json()["error"]["code"] == "DATABASE_CONNECTION_ERROR"
    assert secret_key not in db_resp.text
    assert secret_excerpt not in db_resp.text

    # Verify zero orphan USER/ASSISTANT messages were persisted across all 6 failures
    detail = client.get(f"/api/conversations/{convo_id}").json()
    assert detail["messages"] == []


def test_shared_bm25_retriever_initialization_does_not_deadlock() -> None:
    """Calling get_shared_bm25_retriever() returns a singleton without self-deadlock."""
    from app.rag.bm25 import get_shared_bm25_retriever

    first = get_shared_bm25_retriever()
    second = get_shared_bm25_retriever()
    assert first is second
