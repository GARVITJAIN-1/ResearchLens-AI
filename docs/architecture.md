# ResearchLens AI — System Architecture & Embedding Blueprint

## Overview

**ResearchLens AI** upgrades the original **DocuMind-AI** Streamlit prototype (`app3.py`) into a production-oriented, full-stack multi-document research analysis platform.

- **Phase 1 (Complete):** Next.js 15 App Router frontend + FastAPI backend, PostgreSQL/SQLAlchemy 2.0 foundation, Alembic migrations, structured JSON logging, and standardized error handling.
- **Phase 2 (Complete):** Multi-document PDF ingestion engine with streaming upload validation, SHA-256 deduplication, PyMuPDF extraction, conservative bibliographic metadata heuristics, page-aware recursive chunking, and Research Library UI.
- **Phase 3 (Complete):** Multi-model embedding generation (`SentenceTransformer` lazy loading with CPU/CUDA support) and Qdrant vector storage with per-model collections, deterministic point IDs, experiment tracking, and Research Library / Settings UI integration.

---

## Supported Embedding Models & Preprocessing (`app/rag/models_registry.py`)

Model dimensions, normalization flags, and prompt prefixes are centralized in `SUPPORTED_EMBEDDING_MODELS`:

| Model Name | Dimension | Collection Name (`prefix=researchlens`) | Passage Prefix | Query Prefix / Instruction |
| --- | --- | --- | --- | --- |
| `sentence-transformers/all-MiniLM-L6-v2` | `384` | `researchlens_all_minilm_l6_v2` | None | None |
| `BAAI/bge-base-en-v1.5` | `768` | `researchlens_bge_base_en_v1_5` | None | `"Represent this sentence for searching relevant passages: "` |
| `intfloat/e5-base-v2` | `768` | `researchlens_e5_base_v2` | `"passage: "` | `"query: "` |

- All models output L2-normalized vectors (`normalize_embeddings=True`) using `Cosine` distance in Qdrant.
- Callers depend strictly on `EmbeddingProviderProtocol` (`app/rag/embeddings.py`), keeping ingestion, storage, and API layers decoupled from concrete model implementations.

---

## Qdrant Vector Storage Architecture (`app/rag/vector_store.py`)

- **Source-of-Truth Separation:** PostgreSQL stores full document and chunk text (`documents`, `document_chunks`). Qdrant stores only vectors and retrieval metadata (`point_id`, `document_id`, `chunk_id`, `chunk_index`, `page_number`, `title`, `section_name`, `embedding_model`, and compact `metadata`).
- **Collection-Per-Model Strategy:** Each model maps to a dedicated Qdrant collection validated against the model's exact dimension before any upsert or search. Dimension mismatches raise `409 COLLECTION_DIMENSION_MISMATCH`.
- **Deterministic Point IDs:** `uuid.uuid5(NAMESPACE_URL, f"{document_id}:{chunk_id}:{model_name}")` ensures idempotent upserts without duplicate vectors.
- **Safe Re-embedding (`rebuild`):** New embeddings are generated and upserted into the target collection **before** deleting any previous model's vectors. If generation or Qdrant upsert fails, existing vectors and `COMPLETED` metadata remain intact.
- **Deployment Modes:** Supports local Qdrant HTTP (`QDRANT_URL=http://localhost:6333`), Qdrant Cloud (`QDRANT_URL` + `QDRANT_API_KEY`), or local disk persistence (`QDRANT_LOCAL_PATH`).

---

## Database Schema & Alembic Migrations

- `20261217_0001`: Initial `users`, `documents`, `conversations`, `messages` tables.
- `20261217_0002`: Phase 2 `documents` extensions and `document_chunks` (`ON DELETE CASCADE`).
- `20261217_0003`: Phase 3 embedding state columns on `documents` (`embedding_status`, `embedding_model`, `embedding_collection`, `embedded_chunks_count`, `embedding_error`, `embedded_at`) and `embedding_experiments` table (`id`, `document_id`, `embedding_model`, `model_version`, `collection_name`, `chunking_config`, `num_documents`, `num_chunks`, `embedding_time_seconds`, `total_vector_count`, `hardware_info`, `status`, `error_message`, `created_at`).

---

## Known Limitations (Phase 3)

- **No Hybrid/RAG Retrieval Endpoints Yet:** BM25, hybrid fusion, cross-encoder reranking, conversational RAG, and gap analysis are deferred to Phase 4+.
- **Synchronous Request Execution:** Embedding endpoints execute via `EmbeddingWorkflowService` cleanly decoupled from routes so Phase 4+ can move execution onto a distributed worker queue.
- **Local Model Disk Requirements:** `sentence-transformers` and `torch` require ~500+ MB of disk space plus HuggingFace model cache space when running real local inference.
