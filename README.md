# RAG_P1 — Document Question Answering

A document-based Retrieval-Augmented Generation (RAG) application built with **FastAPI**, **PostgreSQL + pgvector**, **BGE-M3**, **LangGraph**, and **Groq**.

Users can create an account, upload PDF or TXT documents, track document-processing status, and ask questions about an individual document or across their own completed documents. Retrieved passages are reranked before being supplied to the language model, and answers can reference the returned sources.

> **Implementation note:** This README reflects the code and project structure shared for this repository. The architecture screenshot supplied with the project still labels the LLM layer as Gemini; the current code shown uses Groq. This README documents Groq.

## Features

- User signup and login with JWT-based authentication.
- Password hashing using Argon2.
- PDF and plain-text (`.txt`) document uploads.
- Upload validation, including a 10 MB size limit.
- Background document processing with FastAPI `BackgroundTasks`.
- PDF/text extraction, text chunking, and local embedding generation.
- BGE-M3 embeddings generated locally (1024 dimensions).
- PostgreSQL storage with pgvector cosine-similarity search.
- User-scoped retrieval: searches are restricted to the authenticated user's completed documents.
- Two-stage retrieval: dense candidate retrieval followed by cross-encoder reranking.
- LangGraph workflow for retrieval, reranking, context construction, and answer generation.
- Groq-powered answer generation using the configured model.
- Document-specific and cross-document question-answering endpoints.
- Source metadata returned with answers, including document and page information.
- Alembic database migrations.
- A lightweight HTML, CSS, and JavaScript frontend.

## Architecture

```mermaid
flowchart TD
    A["Frontend<br/>HTML · CSS · JavaScript"] --> B["FastAPI REST API<br/>JWT authentication · Document APIs"]
    B --> C["Document processing<br/>PDF/TXT extraction · Chunking"]
    C --> D["BGE-M3 embeddings<br/>Local · 1024 dimensions"]
    D --> E[("PostgreSQL + pgvector<br/>Users · Documents · Chunks")]
    B --> F["Question"]
    F --> G["BGE-M3 query embedding"]
    G --> H["Dense vector retrieval<br/>Top candidate chunks"]
    E --> H
    H --> I["BGE reranker<br/>Reorder candidates by relevance"]
    I --> J["Context construction"]
    J --> K["LangGraph workflow"]
    K --> L["Groq API<br/>Answer generation"]
    L --> M["Answer + source metadata"]
```


### RAG question-answering flow

1. The authenticated user submits a question.
2. BGE-M3 converts the question into a 1024-dimensional embedding.
3. pgvector performs cosine-distance retrieval over eligible chunks.
4. The retrieval query filters by document ownership and completed processing status. Document-specific questions add a document filter.
5. The BGE cross-encoder reranks the retrieved candidates.
6. The highest-ranked chunks are assembled into a bounded context with source identifiers.
7. LangGraph coordinates the pipeline and calls the Groq service to generate a grounded answer.
8. The API returns the answer and source metadata.

The current settings default to retrieving 20 candidates and selecting up to 5 reranked chunks. The optional reranker threshold is unset by default. The sigmoid-transformed reranker score is a ranking/display score, not a calibrated probability.

## Technology stack

| Area | Technology |
|---|---|
| Language | Python 3.11+ |
| API | FastAPI |
| ASGI server | Uvicorn |
| Dependency management | uv |
| Validation and settings | Pydantic, pydantic-settings |
| Authentication | JWT (PyJWT) |
| Password hashing | Argon2 |
| Database | PostgreSQL |
| Vector search | pgvector |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| PDF extraction | pypdf |
| Embeddings | BAAI/bge-m3 |
| Reranking | BAAI/bge-reranker-v2-m3 |
| RAG orchestration | LangGraph |
| LLM API | Groq |
| Frontend | HTML, CSS, JavaScript |

## Project structure

```text
RAG_P1/
├── alembic/
│   └── versions/              # Database migration revisions
├── app/
│   ├── api/
│   │   └── v1/                # Authentication, document, and health routes
│   ├── core/                  # Application configuration
│   ├── db/                    # Database engine, sessions, and base
│   ├── models/                # SQLAlchemy database models
│   ├── schemas/               # Pydantic request/response schemas
│   ├── services/
│   │   ├── embedding_service.py
│   │   ├── text_chunker.py
│   │   ├── document_extracter.py
│   │   ├── document_processing.py
│   │   ├── retrieval_service.py
│   │   ├── reranker_service.py
│   │   ├── context_builder.py
│   │   ├── rag_graph.py
│   │   └── groq_service.py
│   ├── utils/                 # Authentication, password, and token utilities
│   ├── download.py            # Downloads the BGE-M3 embedding model
│   └── main.py                # FastAPI application entry point
├── frondend/                  # HTML, CSS, JavaScript, and Nginx configuration
├── uploads/                   # Runtime document uploads (not committed)
├── alembic.ini
├── pyproject.toml
├── uv.lock
├── .env                       # Local secrets (not committed)
├── .env.example               # Safe template to create locally, if maintained
├── .gitignore
└── README.md
```

The frontend directory is named `frondend` in the current repository. Rename it only if you also update any tooling or deployment configuration that refers to that path.

## Prerequisites

Install or prepare:

- Python 3.11 or newer.
- [uv](https://docs.astral.sh/uv/).
- PostgreSQL with the [pgvector extension](https://github.com/pgvector/pgvector) installed and enabled.
- A Groq API key.
- Enough disk space and memory for the local embedding and reranker models.

The database connection is configured in `app/db/database.py`. Set the connection details using the exact environment variable or configuration mechanism implemented there. The database connection variable name was not present in the supplied configuration excerpt, so it is intentionally not guessed here.

## Setup

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd RAG_P1
```

### 2. Create and activate a virtual environment

```bash
uv sync
```

On Windows PowerShell, if you prefer to activate it manually:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Configure environment variables

Create a local `.env` file in the project root. At minimum, the supplied `app/core/config.py` requires:

```env
JWT_SECRET_KEY=replace_with_a_long_random_secret
GROQ_API_KEY=replace_with_your_groq_api_key

# Optional: defaults shown in app/core/config.py
GROQ_MODEL=openai/gpt-oss-120b
RAG_CANDIDATE_K=20
RAG_FINAL_K=5
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
MAX_QUESTION_LENGTH=4000
MAX_CONTEXT_CHARACTERS=16000
```

`JWT_SECRET_KEY` and `GROQ_API_KEY` are required by the current settings class. Do not commit `.env`, publish credentials, or put API keys in frontend JavaScript.

Configure the PostgreSQL connection according to `app/db/database.py`; the database settings were not included in the supplied code excerpt.

### 4. Prepare PostgreSQL

Create a PostgreSQL database and make sure pgvector is installed on the server. The database must have the vector extension available for the `Vector(1024)` column and vector operations used by the application.

Then apply the project's migrations:

```bash
uv run alembic upgrade head
```

If the migration does not create the pgvector extension, enable it in the database before running the migrations:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 5. Download the BGE-M3 embedding model

The embedding service loads the model from `app/models/bge-m3` and uses `local_files_only=True`. Download it before processing documents or asking questions:

```bash
uv run python app/download.py
```

The download script imports `huggingface_hub` directly. If it is not available in your environment as a declared project dependency, add it explicitly:

```bash
uv add huggingface-hub
```

The reranker is configured with the model ID `BAAI/bge-reranker-v2-m3`. The Sentence Transformers `CrossEncoder` may download that model from Hugging Face the first time reranking is used. Ensure the runtime can access the model or pre-download/cache it before running offline.

### 6. Run the API

```bash
uv run uvicorn app.main:app --reload
```

The API should be available at:

- API base: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health check: `http://127.0.0.1:8000/health`

### 7. Run the frontend

The frontend is a static HTML/CSS/JavaScript application in `frondend/`. The FastAPI CORS configuration currently allows:

```text
http://127.0.0.1:5500
```

Serve the frontend from that origin (for example, with the VS Code Live Server extension configured for port 5500). If you use a different frontend origin, update `allow_origins` in `app/main.py` to match it.

## API endpoints

All routes are registered through `app/api/v1/router.py`. The endpoints visible in the supplied implementation are:

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| GET | `/health` | Health check | No |
| POST | `/signup` | Create a user account | No |
| POST | `/login` | Authenticate and receive a JWT | No |
| POST | `/documents` | Upload a PDF or TXT document | Yes |
| GET | `/documents` | List the current user's documents | Yes |
| GET | `/documents/status/{document_id}` | Check a document's processing status | Yes |
| POST | `/documents/{document_id}/ask` | Ask a question about one document | Yes |
| POST | `/documents/ask` | Ask across the current user's completed documents | Yes |

Authenticated endpoints expect the access token in the HTTP bearer authorization header:

```http
Authorization: Bearer <access_token>
```

### Example: upload a document

```bash
curl -X POST "http://127.0.0.1:8000/documents" \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@sample.pdf"
```

The current upload service accepts `.pdf` and `.txt` files and enforces a 10 MB maximum upload size. Processing is scheduled as a FastAPI background task; poll the status endpoint until processing finishes.

### Example: list documents

```bash
curl "http://127.0.0.1:8000/documents?limit=20&offset=0" \
  -H "Authorization: Bearer <access_token>"
```

### Example: ask across all completed documents

```bash
curl -X POST "http://127.0.0.1:8000/documents/ask" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"What are the main topics covered in my documents?\"}"
```

### Example: ask about one document

```bash
curl -X POST "http://127.0.0.1:8000/documents/12/ask" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"Summarize the main argument.\"}"
```

For exact request and response schemas, use the interactive Swagger documentation at `/docs`.

## Configuration reference

The following settings are defined in the supplied `app/core/config.py`:

| Variable | Required | Default / purpose |
|---|---:|---|
| `JWT_SECRET_KEY` | Yes | Secret used for JWT signing |
| `JWT_ALGORITHM` | No | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` |
| `GROQ_API_KEY` | Yes | Groq API credential |
| `GROQ_MODEL` | No | `openai/gpt-oss-120b` |
| `RAG_CANDIDATE_K` | No | `20` dense-retrieval candidates |
| `RAG_FINAL_K` | No | `5` reranked chunks |
| `RAG_MIN_RELEVANCE_SCORE` | No | `None` (no score threshold) |
| `RERANKER_MODEL` | No | `BAAI/bge-reranker-v2-m3` |
| `MAX_QUESTION_LENGTH` | No | `4000` |
| `MAX_CONTEXT_CHARACTERS` | No | `16000` |

The database connection configuration is separate and must be checked in `app/db/database.py`.

## Important implementation notes

- **Model files are not source code.** The BGE-M3 model directory is excluded from Git and must be downloaded locally.
- **Uploads are runtime data.** Files under `uploads/` are excluded from Git.
- **Background processing:** FastAPI `BackgroundTasks` is used for document processing. It is convenient for this project, but a durable worker/queue is more appropriate if processing must survive application restarts.
- **Reranker scores:** The current service applies a sigmoid to raw reranker scores for a 0–1 display/ranking value. This does not make them calibrated probabilities. Evaluate a threshold on representative questions before enabling one.
- **Retrieval scale:** The current global search retrieves the nearest candidates across all completed documents owned by the user. Evaluate retrieval quality and consider indexing and diversity strategies as the collection grows.
- **Citations:** Source identifiers are provided to the LLM in context. Validate citations against the retrieved source IDs if strict citation correctness is required.
- **Secrets:** Never commit `.env`, API keys, database passwords, or signing secrets.

## Development

Install dependencies from the lockfile:

```bash
uv sync
```

Run the API with reload:

```bash
uv run uvicorn app.main:app --reload
```

Create a new Alembic migration after changing database models:

```bash
uv run alembic revision --autogenerate -m "describe the schema change"
uv run alembic upgrade head
```

Commit both `pyproject.toml` and `uv.lock` when dependencies change so other developers can reproduce the environment.

## Roadmap

Potential next improvements:

- Automated unit and integration tests for authentication, uploads, retrieval, and ownership isolation.
- A small retrieval evaluation dataset to measure candidate recall and reranking quality.
- Citation validation and answer-quality evaluation.
- PostgreSQL/pgvector index tuning for larger document collections.
- Durable background workers for document processing.
- Deployment configuration and production CORS settings.
- Frontend screenshots and a demo walkthrough.

### frontend

<img width="1900" height="872" alt="Screenshot 2026-12-01 230115" src="https://github.com/user-attachments/assets/d2582a9a-6116-4425-a4a8-bedf43087a82" />


## License

No license has been specified yet. Add a `LICENSE` file before presenting the repository as open source.
