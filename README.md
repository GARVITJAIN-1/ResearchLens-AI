# ResearchLens AI 🔬

### Intelligent Multi-Document Research Analysis System using Hybrid Retrieval-Augmented Generation (RAG)

ResearchLens AI is a cloud-native AI research assistant that helps users understand, explore, and compare multiple research papers using Generative AI and Hybrid Retrieval-Augmented Generation.

Upload research PDFs, ask natural-language questions across documents, receive evidence-grounded answers with citations, and compare research methodologies, datasets, experimental results, and limitations.

<p align="center">
  <a href="https://researchlens-ai-zbkv.onrender.com">
    <strong>🚀 Open Live Application</strong>
  </a>
</p>

<p align="center">
  <a href="https://researchlens-backend-x18h.onrender.com/api/health">
    Backend Health Check
  </a>
</p>

> **Deployment:** The frontend automatically sends a health-check request to wake up the Render backend when the application loads. Users do not need to manually open or start the deployed backend. The initial request may take some time while the backend starts.

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Problem Statement](#-problem-statement)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Technology Stack](#-technology-stack)
- [Document Ingestion Pipeline](#-document-ingestion-pipeline)
- [Hybrid RAG Pipeline](#-hybrid-rag-pipeline)
- [AI Generation and Citation Validation](#-ai-generation-and-citation-validation)
- [Research Paper Comparison](#-research-paper-comparison)
- [Evaluation and Results](#-evaluation-and-results)
- [API Endpoints](#-api-endpoints)
- [Project Structure](#-project-structure)
- [Local Setup](#-local-setup)
- [Environment Variables](#-environment-variables)
- [Cloud Deployment](#-cloud-deployment)
- [Known Limitations](#-known-limitations)
- [Future Improvements](#-future-improvements)
- [Author](#-author)

---

## 🚀 Overview

ResearchLens AI upgrades the original **DocuMind-AI** conversational PDF prototype (`app3.py`) into a modular, cloud-native, full-stack research analysis application.

The application uses a Hybrid RAG architecture combining dense semantic retrieval and BM25 keyword retrieval to identify relevant information from uploaded research papers.

The retrieved passages are supplied to Gemini for contextual answer generation. Citation provenance validation and evidence-based abstention help improve answer reliability.

The platform includes:

- Multi-document PDF ingestion and processing.
- Cloud-based embedding generation.
- Semantic and keyword-based retrieval.
- Hybrid retrieval using Reciprocal Rank Fusion.
- Conversational research question-answering.
- Evidence-grounded answers with citations.
- Multi-paper comparison.
- RAG evaluation and analytics.
- Cloud-based document, vector, and relational storage.

---

## 🎯 Problem Statement

Traditional research workflows require manually reading lengthy research papers to identify methodologies, datasets, experimental findings, and limitations.

General-purpose LLMs may also generate unsupported information when answering questions about documents they have not been provided as context.

ResearchLens AI addresses these challenges through:

1. Document-aware information retrieval.
2. Dense semantic search.
3. BM25 keyword-based retrieval.
4. Reciprocal Rank Fusion.
5. Context-grounded LLM generation.
6. Citation provenance validation.
7. Evidence-based answer abstention.

---

## ✨ Key Features

### 1. Intelligent PDF Processing

- Multi-document PDF upload.
- File validation and SHA-256 duplicate detection.
- Page-wise text extraction using PyMuPDF.
- Configurable chunking presets.
- Overlapping chunks for contextual continuity.
- Page and document metadata preservation.
- Document processing status tracking.

### 2. Cloud-Based Embedding Generation

- Gemini Embedding 001 integration.
- 384-dimensional embedding vectors.
- Separate document and query retrieval task types.
- Embedding validation and normalization.
- Cloud-based vector storage in Qdrant.
- Embedding experiment tracking and telemetry.

### 3. Hybrid Information Retrieval

- Dense semantic retrieval using Qdrant.
- BM25 keyword-based retrieval.
- Reciprocal Rank Fusion for combining retrieval rankings.
- Authoritative chunk hydration from PostgreSQL.
- Configurable retrieval strategies and top-k results.

### 4. AI Research Assistant

- Natural-language question-answering.
- Multi-document question-answering.
- Document-specific retrieval scope.
- Persistent conversations and chat history.
- Context-grounded Gemini generation.
- Insufficient-evidence handling and abstention.

### 5. Evidence-Grounded Citations

- Citation references associated with retrieved chunks.
- Document and page-level provenance.
- Backend citation validation.
- RAG metadata persistence.
- Explicit handling of unsupported answers.

### 6. Research Paper Comparison

Compare selected research papers across:

- Research objectives.
- Datasets.
- Methodologies.
- Evaluation metrics.
- Experimental findings.
- Research limitations.

### 7. Analytics and Evaluation

- Retrieval performance analytics.
- RAG evaluation reports.
- Citation validation metrics.
- Faithfulness and answer-quality proxies.
- Abstention evaluation.
- Pipeline latency measurements.

### 8. Automatic Backend Wake-Up

- Automatic backend health check when the frontend loads.
- Cold-start detection.
- `Waking up backend...` status.
- Automatic transition to `Online` after successful health checks.
- Retry handling and background polling.
- No manual backend wake-up required from visitors.

---

## 🏗️ System Architecture

```text
                         USER
                           |
                           v
                  NEXT.JS FRONTEND
                   (Render Hosting)
                           |
                           | HTTP Requests
                           v
                   FASTAPI BACKEND
                   (Render Hosting)
                           |
              +------------+------------+
              |            |            |
              v            v            v
         NEON DB        QDRANT       TIGRIS
       PostgreSQL       CLOUD      OBJECT STORAGE
              |            |            |
              v            v            v
         Document      Embedding      Original
          Chunks        Vectors         PDFs
              |
              v
         HYBRID RETRIEVAL
              |
        +-----+-----+
        |           |
        v           v
      DENSE        BM25
     RETRIEVAL   RETRIEVAL
        |           |
        +-----+-----+
              |
              v
       RECIPROCAL RANK
          FUSION
              |
              v
        CHUNK HYDRATION
              |
              v
       GEMINI GENERATION
              |
              v
      CITATION VALIDATION
              |
              v
       GROUNDED RESPONSE
              |
              v
           FRONTEND
```

### Architecture Components

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js 15, React, TypeScript, Tailwind CSS | User interface |
| Backend | Python, FastAPI | APIs and application orchestration |
| ORM | SQLAlchemy 2.0 | Relational database operations |
| Migrations | Alembic | Database schema versioning |
| Relational Database | Neon PostgreSQL | Documents, chunks, conversations and messages |
| Vector Database | Qdrant Cloud | Embedding storage and similarity search |
| Object Storage | Tigris | Original PDF storage |
| PDF Processing | PyMuPDF | PDF text extraction |
| Embedding Model | Gemini Embedding 001 | Text-to-vector conversion |
| Generation Model | Gemini 3.5 Flash Lite | Context-grounded answer generation |
| Keyword Retrieval | BM25 | Lexical information retrieval |
| Deployment | Render | Frontend and backend hosting |

---

## 📄 Document Ingestion Pipeline

When a user uploads a PDF, the following operations take place:

1. The frontend sends the PDF to the FastAPI backend.
2. The backend validates the uploaded file.
3. SHA-256 hashing is used for content-based duplicate detection.
4. The original PDF is uploaded to private Tigris object storage.
5. Document metadata is persisted in Neon PostgreSQL.
6. PyMuPDF extracts text page by page.
7. Extracted text is divided into overlapping chunks.
8. Each chunk retains document and page metadata.
9. Chunks are converted into embedding vectors using Gemini.
10. Generated vectors are stored in Qdrant Cloud.
11. Document processing and embedding statuses are updated.

### Chunking Configuration

| Parameter | Supported Configuration |
|---|---|
| Chunk sizes | 300, 500 and 800 tokens |
| Overlap | Configurable |
| Extraction | Page-wise |
| Metadata | Document ID, chunk ID and page information |

Chunk overlap helps preserve contextual continuity when information spans multiple chunks.

---

## 🧠 Embedding Models and Vector Collections

The active embedding provider uses Google's Gemini cloud embedding API.

| Model | Provider | Dimension | Qdrant Collection |
|---|---|---:|---|
| `gemini-embedding-001` | Gemini Cloud API | 384 | `researchlens_gemini_embedding_001_384` |
| `sentence-transformers/all-MiniLM-L6-v2` | Legacy local provider | 384 | `researchlens_all_minilm_l6_v2` |

### Active Embedding Configuration

```env
EMBEDDING_PROVIDER=gemini
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=384
```

The implementation uses:

- `RETRIEVAL_DOCUMENT` for document embeddings.
- `RETRIEVAL_QUERY` for query embeddings.
- L2 normalization and vector validation.
- Separate Qdrant collections to prevent incompatible embedding spaces from being mixed.

**Cloud-only inference:** The active embedding pipeline uses Gemini API inference rather than downloading or running local embedding model weights.

The legacy MiniLM collection is preserved separately and is not used by the active Gemini retrieval pipeline.

---

## 🔎 Hybrid RAG Pipeline

The central component of ResearchLens AI is its Hybrid Retrieval-Augmented Generation pipeline.

### 1. Dense Semantic Retrieval

Dense retrieval uses embedding vectors to identify passages with similar meanings, even when the query and source use different wording.

**Technology:** Gemini Embedding 001 + Qdrant Cloud.

### 2. BM25 Keyword Retrieval

BM25 is a keyword-based ranking algorithm that identifies passages based on query-term relevance.

It is useful for:

- Technical terminology.
- Dataset identifiers.
- Exact keywords.
- Numerical expressions.
- Research-specific terms.

The BM25 implementation builds an in-memory Okapi index from document text stored in PostgreSQL.

### 3. Reciprocal Rank Fusion

Dense and BM25 retrieval results are combined using Reciprocal Rank Fusion (RRF).

\[
RRF(d)=\sum_{r\in R}\frac{w_r}{k+rank_r(d)}
\]

Where:

- \(d\) represents a retrieved chunk.
- \(R\) represents retrieval systems.
- \(rank_r(d)\) is the rank of the chunk in a retrieval system.
- \(w_r\) is the retrieval-system weight.
- \(k\) is the RRF smoothing constant.

RRF combines ranking positions instead of directly adding raw vector similarity and BM25 scores.

### 4. Chunk Hydration

Qdrant identifies relevant vector matches and returns their identifiers and metadata.

The backend uses these identifiers to retrieve authoritative original chunk text and document metadata from Neon PostgreSQL.

This ensures that the LLM context is built using the stored source text.

### 5. Context Construction

The retrieved chunks are assembled into a context within the configured context budget.

The selected document scope and available evidence are respected during retrieval and context construction.

---

## 🤖 AI Generation and Citation Validation

**Generation Model:** Gemini 3.5 Flash Lite

The retrieved passages and user question are passed to Gemini for structured answer generation.

The generation pipeline includes:

- Context-grounded prompt construction.
- Structured response generation.
- Citation reference validation.
- Source provenance checks.
- Insufficient-evidence handling.
- Abstention support.
- Response and RAG metadata persistence.

### Evidence-Based Abstention

If the retrieved context does not provide sufficient evidence, the system can return an explicit insufficient-evidence response instead of inventing an answer.

An explicitly empty document scope also results in abstention rather than an unrestricted search.

### Citation Validation

The backend verifies that generated citation references map to actual retrieved source chunks.

Citation validity and semantic claim support are treated as separate evaluation dimensions.

---

## 📚 Research Paper Comparison

ResearchLens AI supports comparisons across selected research papers.

The comparison workflow retrieves evidence from the selected documents and generates structured comparative insights.

Comparison dimensions include:

- Research objective.
- Dataset selection.
- Proposed methodology.
- Experimental setup.
- Evaluation metrics.
- Results.
- Limitations.

**API:** `POST /api/compare`

---

## 📊 Evaluation and Results

A manually reviewed benchmark was created using five research papers.

### Benchmark Composition

| Property | Value |
|---|---:|
| Research papers | 5 |
| Total benchmark questions | 40 |
| Answerable questions | 35 |
| Unanswerable questions | 5 |
| Question categories | 8 |
| Relevance grades | 0–3 |

Question categories include factual, dataset identification, methodology identification, numerical results, limitations, cross-paper comparison, multi-hop, and unanswerable questions.

### Retrieval Evaluation

The full end-to-end evaluation used hybrid retrieval with top-10 results.

| Metric | Result |
|---|---:|
| Recall@10 | 74.87% |
| HitRate@10 | 91.18% |
| MRR@10 | 70.15% |
| nDCG@10 | 64.15% |
| Document Recall@10 | 97.45% |

### Generation and Reliability Evaluation

| Metric | Result |
|---|---:|
| Factual Key-Term Recall Proxy | 64.08% |
| Completeness Proxy | 63.93% |
| Question Relevance Proxy | 69.06% |
| Expected Token F1 Proxy | 32.79% |
| Numeric Match Rate Proxy | 61.91% |
| Micro Faithfulness Proxy | 98.58% |
| Citation Validity | 100% |
| Citation-to-Claim Support | 69.48% |
| Correct Abstention on Unanswerable Questions | 100% |

### Latency Evaluation

| Pipeline Stage | Average Latency |
|---|---:|
| Query Embedding | 0.92 seconds |
| Retrieval + Hydration | 2.45 seconds |
| Generation | 6.56 seconds |
| End-to-End | 9.54 seconds |

### Evaluation Notes

- 39 of 40 benchmark executions completed successfully.
- One execution failed due to an upstream Gemini HTTP 503 error.
- Retrieval metrics were calculated on 34 successfully evaluated answerable questions.
- Generation-quality measurements are automated evaluation proxies, not complete human judgments.
- Citation validity represents deterministic provenance validation and does not guarantee semantic support for every claim.
- Results are specific to the five-paper benchmark and tested configuration.

---

## 🔌 API Endpoints

### Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Backend and PostgreSQL health check |

### Documents

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/documents/upload` | Upload multiple PDF files |
| GET | `/api/documents` | List documents |
| GET | `/api/documents/{document_id}` | Retrieve document details |
| GET | `/api/documents/{document_id}/chunks` | Retrieve document chunks |
| POST | `/api/documents/{document_id}/reprocess` | Reprocess a document |
| DELETE | `/api/documents/{document_id}` | Delete document and associated data |

### Embeddings

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/embeddings/models` | Retrieve supported embedding models |
| GET | `/api/embeddings/status` | Retrieve embedding and Qdrant status |
| GET | `/api/embeddings/collections` | Retrieve Qdrant collection information |
| POST | `/api/embeddings/documents/{document_id}/generate` | Generate and store embeddings |
| POST | `/api/embeddings/documents/{document_id}/rebuild` | Rebuild document embeddings |
| GET | `/api/embeddings/documents/{document_id}/status` | Retrieve document embedding status |

### Conversations

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/conversations` | Create a conversation |
| GET | `/api/conversations` | List conversations |
| GET | `/api/conversations/{id}` | Retrieve a conversation |
| PATCH | `/api/conversations/{id}` | Update conversation details |
| DELETE | `/api/conversations/{id}` | Delete a conversation |
| POST | `/api/conversations/{id}/messages` | Send a message and generate an AI response |

### Analytics and Comparison

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/analytics` | Retrieve analytics |
| POST | `/api/compare` | Compare selected research papers |

---

## 📁 Project Structure

```text
ResearchLens-AI/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── alembic/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   ├── public/
│   ├── package.json
│   └── .env.example
│
├── evaluation/
│   ├── datasets/
│   ├── results/
│   └── ...
│
├── docs/
│
├── app3.py
├── requirements.txt
└── README.md
```

*This represents the main logical areas of the repository. Individual filenames may vary.*

---

## 💻 Local Setup

### Prerequisites

- Python 3.11+
- Node.js 22+
- npm
- Git

Cloud service credentials are required for:

- Neon PostgreSQL.
- Qdrant Cloud.
- Tigris Object Storage.
- Google Gemini API.

### 1. Clone the Repository

```bash
git clone https://github.com/GARVITJAIN-1/ResearchLens-AI.git

cd ResearchLens-AI
```

### 2. Configure Environment Variables

Create the environment files:

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```

Configure the cloud credentials in `backend/.env`.

Configure the frontend backend URL in `frontend/.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

### 3. Backend Setup

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Apply database migrations:

```powershell
alembic upgrade head
```

Start the FastAPI backend:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

```text
http://127.0.0.1:8000
```

### 4. Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend:

```text
http://localhost:3000
```

### 5. Run Backend Tests

```powershell
cd backend

pytest
```

### 6. Run Frontend Checks

```powershell
cd frontend

npx tsc --noEmit

npm run lint

npm run build
```

**Local development note:** Both frontend and backend development servers must be running locally. Automatic backend wake-up is designed for the deployed Render application; it does not start a local backend process.

---

## 🔐 Environment Variables

### Backend: `backend/.env`

```env
DATABASE_URL=your_neon_postgresql_connection_string

GEMINI_API_KEY=your_gemini_api_key
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite

EMBEDDING_PROVIDER=gemini
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=384

QDRANT_URL=your_qdrant_cloud_url
QDRANT_API_KEY=your_qdrant_api_key

TIGRIS_ACCESS_KEY_ID=your_tigris_access_key
TIGRIS_SECRET_ACCESS_KEY=your_tigris_secret_key
TIGRIS_ENDPOINT_URL=your_tigris_endpoint
TIGRIS_REGION=auto
TIGRIS_BUCKET_NAME=researchlens-documents

CORS_ORIGINS=http://localhost:3000
```

### Frontend: `frontend/.env.local`

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

**Security:** Never commit `.env`, `.env.local`, API keys, database passwords, or cloud credentials to GitHub.

---

## ☁️ Cloud Deployment

ResearchLens AI uses Render and managed cloud services.

### Live Services

| Service | Platform | URL |
|---|---|---|
| Frontend | Render | [Open Application](https://researchlens-ai-zbkv.onrender.com) |
| Backend | Render | [Backend Service](https://researchlens-backend-x18h.onrender.com) |
| Backend Health | Render | [Health Endpoint](https://researchlens-backend-x18h.onrender.com/api/health) |
| Relational Database | Neon | Cloud PostgreSQL |
| Vector Database | Qdrant Cloud | Cloud Vector Storage |
| Object Storage | Tigris | Cloud PDF Storage |
| AI Services | Google Gemini | Embeddings and Generation |

### Automatic Backend Wake-Up

The deployed frontend automatically initiates a backend health check when the application loads.

The connection flow is:

1. A visitor opens the frontend URL.
2. The frontend sends a request to the backend health endpoint.
3. Render starts the sleeping backend if necessary.
4. The frontend displays `Waking up backend...` while waiting.
5. Once the backend becomes healthy, the status changes to `Online`.

Visitors do not need to manually open the backend URL.

### Production Environment Configuration

**Frontend Render environment variable:**

```env
NEXT_PUBLIC_API_BASE_URL=https://researchlens-backend-x18h.onrender.com
```

**Backend Render environment variable:**

```env
CORS_ORIGINS=https://researchlens-ai-zbkv.onrender.com
```

The configured frontend origin should not contain a trailing slash.

> Render cold-start latency depends on the hosting plan and service state. Automatic health checks initiate the wake-up process but cannot eliminate startup time.

---

## ⚠️ Known Limitations

- Authentication and user-level authorization are not implemented.
- The current deployment is intended for private demonstration, not unrestricted public multi-user usage.
- OCR for scanned PDFs is not implemented.
- Extraction quality can vary for complex PDF layouts, tables, and image-based documents.
- Automated evaluation proxies do not replace human evaluation.
- Citation provenance validation does not guarantee semantic support for every claim.
- External Gemini API availability and rate limits can affect response times.

**Please do not upload confidential or sensitive documents to the current demo.**

---

## 🔮 Future Improvements

- Implement secure authentication and user-level authorization.
- Add OCR support for scanned research papers.
- Improve table and figure extraction.
- Expand the evaluation benchmark with more research papers and questions.
- Perform larger-scale human evaluation of answer correctness and citation support.
- Improve multi-hop and cross-paper retrieval.
- Optimize retrieval and generation latency.
- Introduce caching and request-level usage limits.
- Add advanced research comparison and summarization capabilities.

---

## 👨‍💻 Author

**Garvit Jain**

Computer Science Undergraduate |
