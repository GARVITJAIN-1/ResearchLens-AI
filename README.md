# ResearchLens AI

**Intelligent Multi-Document Research Analysis System using Hybrid Retrieval-Augmented Generation (RAG)**

ResearchLens AI upgrades the original **DocuMind-AI** conversational PDF prototype (`app3.py`) into a cloud-native, modular full-stack application built with **Next.js 15 (App Router + TypeScript + Tailwind CSS)**, **FastAPI**, **SQLAlchemy 2.0**, **Alembic**, **Neon PostgreSQL**, **PyMuPDF**, **Tigris Object Storage**, **Google Gemini (`google-genai`) Cloud Embeddings**, and **Qdrant Cloud**.

- **Phase 1 (Complete):** Full-stack project foundation, PostgreSQL models, Alembic migrations, `GET /api/health`, structured JSON logging, CORS, and 6-page workspace shell.
- **Phase 2 (Complete):** Multi-document PDF ingestion engine (`PyMuPDF` extraction, SHA-256 deduplication, conservative bibliographic metadata heuristics, page-aware recursive chunking, and Research Library UI).
- **Phase 3 (Complete):** Multi-model embedding registry, Qdrant per-model collections with dimension validation, deterministic point IDs, experiment configuration tracking, and Research Library / Settings UI integration.
- **Phase 5 (Complete):** Full cloud persistence on Neon PostgreSQL, Qdrant Cloud, and Tigris object storage (`researchlens-documents`).
- **Phase 6 (Complete):** Cloud-only Google Gemini embedding provider (`gemini-embedding-001`, `output_dimensionality=384`, `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` task types) with zero local model weights or local CPU/GPU inference.

> **Legacy Prototype Preserved:** `app3.py` and root `requirements.txt` remain intact at the repository root.

---

## Supported Embedding Models & Collections

| Model | Provider | Dimension | Qdrant Collection | API Task Types |
| --- | --- | --- | --- | --- |
| `gemini-embedding-001` | `gemini` (cloud API) | `384` | `researchlens_gemini_embedding_001_384` | `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` |
| `sentence-transformers/all-MiniLM-L6-v2` | `legacy_local` (disabled) | `384` | `researchlens_all_minilm_l6_v2` | Legacy collection preserved read-only |

---

## API Endpoints

### Health & Documents (Phase 1 & 2)
- `GET /api/health` — Service & PostgreSQL health check
- `POST /api/documents/upload` — Multi-PDF upload (`files`), optional `chunk_size` & `chunk_overlap`
- `GET /api/documents` — List documents (`limit`, `offset`, `status`, `search`)
- `GET /api/documents/{document_id}` — Document details & embedding metadata
- `GET /api/documents/{document_id}/chunks` — Page-aware chunks (`limit`, `offset`, `page_number`)
- `POST /api/documents/{document_id}/reprocess` — Re-run PDF extraction & chunking
- `DELETE /api/documents/{document_id}` — Delete document, cascade chunks, and remove Qdrant vectors

### Embeddings & Qdrant Collections (Phase 3)
- `GET /api/embeddings/models` — Supported embedding models, dimensions, prefixes, and collection names
- `GET /api/embeddings/status` — Qdrant connectivity, compute device, vector totals, and recent experiments
- `GET /api/embeddings/collections` — Qdrant collection status and dimension validation
- `POST /api/embeddings/documents/{document_id}/generate` — Generate & store chunk vectors (`{ "model_name": "..." }`)
- `POST /api/embeddings/documents/{document_id}/rebuild` — Re-embed with a selected model safely (preserves existing vectors on failure)
- `GET /api/embeddings/documents/{document_id}/status` — Per-document embedding status & Qdrant vector count

---

## Local Setup & Execution Instructions

### 1. Configure Environment Variables

```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```

Key cloud & embedding settings in `backend/.env`:
- `GEMINI_API_KEY=<your-gemini-api-key>`
- `EMBEDDING_PROVIDER=gemini`
- `EMBEDDING_MODEL=gemini-embedding-001`
- `EMBEDDING_DIMENSION=384`
- `EMBEDDING_BATCH_SIZE=32`
- `DATABASE_URL=<neon-postgresql-connection-string>`
- `QDRANT_URL=<qdrant-cloud-url>` & `QDRANT_API_KEY=<qdrant-cloud-api-key>`
- `QDRANT_COLLECTION_PREFIX=researchlens`
- `TIGRIS_ACCESS_KEY_ID`, `TIGRIS_SECRET_ACCESS_KEY`, `TIGRIS_ENDPOINT_URL`, `TIGRIS_BUCKET_NAME=researchlens-documents`

### 2. Start PostgreSQL & Qdrant (Docker Compose)

```powershell
docker compose up -d postgres qdrant
```

### 3. Apply Migrations & Start the FastAPI Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Run backend tests:

```powershell
cd backend
pytest
```

### 4. Start the Next.js Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000/library` to upload PDFs and generate embeddings, or `http://localhost:3000/settings` to inspect Qdrant collections, models, and experiment telemetry.

Production build check:

```powershell
cd frontend
npm run build
```

---

## Known Limitations

- **Storage Footprint for Real Model Weights:** Running actual `SentenceTransformer` model inference requires `torch` + `sentence-transformers` and local HuggingFace model weight cache space (~500 MB+ for packages plus model weights).
- **Phase 3 Scope Boundary:** BM25, hybrid retrieval, cross-encoder reranking, conversational RAG, and research gap analysis are intentionally deferred to later phases.
- Detailed architecture notes: [docs/architecture.md](docs/architecture.md).
