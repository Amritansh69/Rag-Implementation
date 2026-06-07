# Docs Execution Agent

> A production-oriented **Retrieval-Augmented Generation (RAG)** service for answering natural-language questions against networking product configuration documentation.

Built with **FastAPI** + **ChromaDB**, the agent ingests Markdown/text docs, embeds them into a vector store, resolves queries to the right product collection, retrieves and stitches neighbouring chunks for richer context, and returns structured Markdown answers — with an optional **Google Gemini** LLM synthesis step (free API key, no billing required).

---

## 🚀 How to Run

> **Fastest path from clone to running UI — five commands.**

### Step 1 — Create & activate a virtual environment

```bat
python -m venv .venv
.venv\Scripts\activate
```

### Step 2 — Install dependencies

```bat
pip install -r requirements-dev.txt
```

> **Want better semantic search?** Install transformer embeddings (optional, ~90 MB download):
> ```bat
> pip install -r requirements-ml.txt
> ```

### Step 3 — Configure environment

```bat
copy .env.example .env
```

Open `.env` and optionally set your `GEMINI_API_KEY` to enable LLM synthesis (get a free key at https://aistudio.google.com/apikey).

### Step 4 — Index your documentation

```bat
python -m app.ingestion.indexer
```

Expected output: `Indexed N chunks from ...\data\raw_docs`

### Step 5 — Start the server

**Windows CMD / PowerShell** (run from the project root `DocRrtrival\`):

```powershell
# Option A – helper script (activates venv automatically)
scripts\run_server.cmd

# Option B – directly with the venv's uvicorn
.venv\Scripts\uvicorn app.main:app --reload

# Option C – via python -m (also works)
python -m uvicorn app.main:app --reload
```

> ⚠️ **Never run `python app/main.py` directly.** FastAPI apps must be
> launched through **uvicorn** from the **project root**, otherwise Python
> cannot find the `app` package and you'll get:
> `ModuleNotFoundError: No module named 'app'`

### Step 6 — Open the Playground UI

Open your browser and go to:

```
http://localhost:8000/playground
```

Type a question (e.g. *"How do I configure VLAN on Router X?"*), choose options, and click **Ask**.

| URL | What's there |
|---|---|
| `http://localhost:8000/playground` | ✨ Interactive Tailwind UI |
| `http://localhost:8000/docs` | Swagger / OpenAPI explorer |
| `http://localhost:8000/health` | API health + collection list |

---

## Table of Contents

1. [How to Run](#-how-to-run)
2. [Features](#features)
3. [Architecture Overview](#architecture-overview)
4. [Project Structure](#project-structure)
5. [Prerequisites](#prerequisites)
6. [Quick Start (Local)](#quick-start-local)
7. [Configuration Reference](#configuration-reference)
8. [Adding Your Own Documentation](#adding-your-own-documentation)
9. [API Reference](#api-reference)
10. [Playground UI](#playground-ui)
11. [Docker Deployment](#docker-deployment)
12. [Running Tests](#running-tests)
13. [Troubleshooting](#troubleshooting)
14. [How the RAG Pipeline Works](#how-the-rag-pipeline-works)
15. [Embedding Strategy](#embedding-strategy)
16. [Contributing](#contributing)

---

## Features

| Feature | Details |
|---|---|
| **Multi-product routing** | Automatically detects which product collection to search based on query keywords |
| **Semantic search** | Cosine-similarity retrieval over dense vector embeddings in ChromaDB |
| **Chunk stitching** | Expands retrieved chunks with their neighbours for richer context windows |
| **Structured Markdown output** | Responses include a direct answer, search context, relevant doc sections, and a source list |
| **Optional LLM synthesis** | Pass `use_llm=true` to get a synthesised direct answer via **Gemini `gemini-2.0-flash-lite`** (free tier) |
| **Zero-config embeddings** | Ships with a fast deterministic hash-based embedder; swap to `sentence-transformers` with one `pip install` |
| **REST + browser UI** | Swagger docs at `/docs`, interactive playground at `/playground` |
| **Docker-ready** | Single-command container start with volume-mounted ChromaDB and docs |
| **Fully tested** | Unit tests for every pipeline component plus integration tests against the live FastAPI app |

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                        │
│                                                                  │
│   POST /query   GET /ask   GET /playground   GET /health         │
└─────────────────────────┬────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│                         RAG Pipeline                              │
│                                                                  │
│  1. CollectionResolver  ──► Keyword-match query → product coll.  │
│  2. Retriever           ──► Embed query → cosine search in Chroma│
│  3. ContextStitcher     ──► Fetch chunk neighbours (window ±N)   │
│  4. LlmSynthesizer      ──► (optional) OpenAI GPT answer         │
│  5. MarkdownFormatter   ──► Build structured Markdown response   │
└──────────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│               Ingestion Pipeline (run once / on update)           │
│                                                                  │
│  Loader → Chunker → EmbeddingService → ChromaVectorStore.upsert  │
└──────────────────────────────────────────────────────────────────┘
                          │
                          ▼
            ┌─────────────────────────┐
            │   ChromaDB (persistent) │
            │   ./chroma_db/          │
            └─────────────────────────┘
```

---

## Project Structure

```
DocRrtrival/
├── app/
│   ├── config.py                  # Pydantic-settings configuration (env-driven)
│   ├── main.py                    # FastAPI app – routes: /health, /query, /ask, /playground
│   ├── ingestion/
│   │   ├── loader.py              # Walks data/raw_docs, reads .md / .txt files
│   │   ├── chunker.py             # Section-aware Markdown splitter + sliding-window chunker
│   │   ├── embedder.py            # EmbeddingService: sentence-transformers or hash fallback
│   │   └── indexer.py             # Orchestrates load → chunk → embed → upsert; CLI entry-point
│   ├── rag/
│   │   ├── collection_resolver.py # Maps query keywords → best ChromaDB collection
│   │   ├── retriever.py           # Encodes query and calls vector store search
│   │   ├── context_stitcher.py    # Expands hits with neighbouring chunks
│   │   ├── formatter.py           # Renders Markdown answer with sources
│   │   ├── synthesizer.py         # Optional Gemini direct-answer synthesis
│   │   ├── pipeline.py            # Composes all RAG steps into one RagPipeline.answer()
│   │   └── vector_store.py        # ChromaVectorStore + in-memory MemoryVectorStore (tests)
│   └── schemas/
│       └── query.py               # Pydantic models: QueryRequest, QueryResponse, Source
├── data/
│   └── raw_docs/
│       ├── router-x/              # One sub-folder per product
│       ├── firewall-y/
│       └── switch-z/
├── tests/
│   ├── test_api.py                # FastAPI TestClient integration tests
│   ├── test_chunker.py            # Unit tests for the chunker
│   ├── test_collection_resolver.py
│   ├── test_context_stitcher.py
│   ├── test_formatter.py
│   └── test_pipeline.py           # End-to-end in-memory pipeline test
├── scripts/
│   └── run_server.cmd             # Windows helper – activates venv and starts uvicorn
├── chroma_db/                     # Auto-created after first indexer run (git-ignored)
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml                 # PEP 517 project metadata and optional dependency groups
├── requirements.txt               # Core runtime dependencies
├── requirements-dev.txt           # Core + dev (httpx, pytest)
├── requirements-ml.txt            # Core + sentence-transformers (optional)
└── .env.example                   # Annotated environment variable template
```

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | ≥ 3.10 |
| pip | latest |
| Docker & Docker Compose | optional – only for containerised deployment |

---

## Quick Start (Local)

### 1. Clone & create a virtual environment

```bash
git clone <repo-url>
cd DocRrtrival

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
# Core runtime + dev/test tools
pip install -r requirements-dev.txt
```

> **Optional – transformer embeddings**
> For higher-quality semantic search install the ML extras:
> ```bash
> pip install -r requirements-ml.txt
> ```
> The `sentence-transformers/all-MiniLM-L6-v2` model will be downloaded automatically on first use.

### 3. Configure environment

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # macOS / Linux
```

Edit `.env` and (optionally) set `GEMINI_API_KEY` for LLM synthesis (free key at https://aistudio.google.com/apikey).

### 4. Index your documentation

```bash
python -m app.ingestion.indexer
```

Output: `Indexed N chunks from <absolute-path-to>/data/raw_docs`

### 5. Start the API server

```bash
uvicorn app.main:app --reload
```

Or on Windows with the helper script:

```bat
scripts\run_server.cmd
```

The API is now available at:

| URL | Purpose |
|---|---|
| `http://localhost:8000/docs` | Swagger / OpenAPI UI |
| `http://localhost:8000/health` | Health check + collection list |
| `http://localhost:8000/playground` | Browser-friendly query UI |

---

## Configuration Reference

All settings are loaded from environment variables (or the `.env` file via `python-dotenv`).

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `Docs Execution Agent` | Application title shown in Swagger |
| `CHROMA_PATH` | `./chroma_db` | Path where ChromaDB persists its data |
| `DOCS_PATH` | `./data/raw_docs` | Root directory the indexer scans for `.md` / `.txt` files |
| `DEFAULT_TOP_K` | `5` | Number of chunks returned per query (1–20) |
| `STITCH_WINDOW` | `1` | Number of neighbouring chunks to include either side of each hit (0–3) |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Model name passed to `EmbeddingService`; any HuggingFace SentenceTransformer works |
| `GEMINI_API_KEY` | _(empty)_ | If set, enables the optional LLM synthesis step using **Gemini `gemini-2.0-flash-lite`** (free tier — get key at https://aistudio.google.com/apikey) |

---

## Adding Your Own Documentation

1. Create a sub-folder inside `data/raw_docs/` named after your product (e.g. `data/raw_docs/my-product/`).
2. Place `.md` or `.txt` files inside that folder. Sub-folders are also scanned recursively.
3. Re-run the indexer:

   ```bash
   python -m app.ingestion.indexer
   ```

The folder name becomes the product identifier. ChromaDB will store the chunks in a collection named `<product-folder>_docs` (spaces and hyphens replaced with underscores).

**Example directory layout:**

```
data/raw_docs/
├── router-x/
│   └── configuration-guide.md
├── firewall-y/
│   └── configuration-guide.md
└── switch-z/
    └── configuration-guide.md
```

This creates three ChromaDB collections: `router_x_docs`, `firewall_y_docs`, `switch_z_docs`.

---

## API Reference

### `GET /health`

Returns server status and a list of indexed collections.

**Response:**
```json
{
  "status": "ok",
  "collections": ["firewall_y_docs", "router_x_docs", "switch_z_docs"]
}
```

---

### `POST /query`

Submit a natural-language question and receive a structured Markdown answer.

**Request body:**

```json
{
  "query": "How do I configure VLAN on Router X?",
  "collection": null,
  "top_k": 3,
  "use_llm": false
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `query` | `string` (≥ 2 chars) | ✅ | The natural-language question |
| `collection` | `string \| null` | ❌ | Pin to a specific ChromaDB collection; auto-resolved if omitted |
| `top_k` | `int` (1–20) | ❌ | Override the default number of retrieved chunks |
| `use_llm` | `bool` | ❌ | Set `true` to get a Gemini-synthesised answer (requires `GEMINI_API_KEY`) |

**Response:**

```json
{
  "answer": "## Answer\n\nI found relevant documentation in `router_x_docs`...",
  "collection": "router_x_docs",
  "confidence": 0.8571,
  "sources": [
    {
      "product": "router-x",
      "doc_name": "configuration-guide",
      "section": "VLAN Configuration",
      "chunk_id": 2,
      "source": "data/raw_docs/router-x/configuration-guide.md",
      "score": 0.8571
    }
  ]
}
```

**cURL example:**

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d "{\"query\":\"How do I configure VLAN on Router X?\",\"top_k\":3}"
```

> **Windows cmd:**
> ```bat
> curl -X POST http://localhost:8000/query ^
>   -H "Content-Type: application/json" ^
>   -d "{\"query\":\"How do I configure VLAN on Router X?\",\"top_k\":3}"
> ```

---

### `GET /ask`

Convenience GET endpoint – identical response shape to `POST /query`.

```
GET /ask?query=How+do+I+configure+VLAN+on+Router+X?&top_k=3&use_llm=false
```

| Parameter | Type | Required | Description |
|---|---|---|---|
| `query` | `string` | ✅ | The question |
| `collection` | `string` | ❌ | Target collection |
| `top_k` | `int` | ❌ | Override chunk count |
| `use_llm` | `bool` | ❌ | Enable LLM synthesis |

---

### `GET /playground`

Browser-friendly HTML query page. Navigate to `http://localhost:8000/playground` to submit queries and view results without any tooling.

---

## Playground UI

Open `http://localhost:8000/playground` in your browser.

The playground is a modern, dark-themed single-page UI built with **Tailwind CSS** and served directly by FastAPI. It communicates with the `/query` API in the background — no page reloads.

### Features

| Element | Description |
|---|---|
| **Query textarea** | Type any natural-language question |
| **Collection dropdown** | Auto-populated from `/health`; choose a product or leave on *Auto-detect* |
| **Top-K slider** | Choose 1–20 chunks to retrieve |
| **LLM Synthesis toggle** | Enable Gemini `gemini-2.0-flash-lite` synthesis (requires `GEMINI_API_KEY`, free) |
| **Demo chips** | One-click sample questions to get started |
| **Confidence bar** | Animated bar showing retrieval confidence |
| **Markdown answer** | Answer rendered as formatted Markdown (headers, code, lists) |
| **Source cards** | Per-chunk cards showing product, section, score, chunk ID, and file path |
| **Copy button** | Copies the raw answer text to clipboard |
| **API status indicator** | Live green/red dot showing whether the backend is reachable |

### Demo questions to try

- `How do I configure VLAN on Router X?`
- `What are the NAT policy steps for Firewall Y?`
- `Show me interface configuration for Switch Z.`

> **Keyboard shortcut:** Press `Ctrl + Enter` inside the textarea to submit instantly.

---

## Docker Deployment

### Build and start

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # macOS / Linux

docker compose up --build
```

### Index documents inside the container

In a second terminal:

```bash
docker compose exec docs-agent python -m app.ingestion.indexer
```

### Access the API

`http://localhost:8000/docs`

### Volume mounts

The `docker-compose.yml` mounts:

| Host path | Container path | Purpose |
|---|---|---|
| `./chroma_db` | `/app/chroma_db` | Persist the vector index between container restarts |
| `./data/raw_docs` | `/app/data/raw_docs` | Allows adding new docs without rebuilding the image |

---

## Running Tests

```bash
# From the project root with the venv active
pytest
```

Run with verbose output:

```bash
pytest -v
```

### Test coverage

| Test file | What it tests |
|---|---|
| `test_chunker.py` | Markdown section splitting and sliding-window chunking |
| `test_collection_resolver.py` | Keyword-based collection resolution logic |
| `test_context_stitcher.py` | Neighbour expansion and deduplication |
| `test_formatter.py` | Markdown response formatting |
| `test_pipeline.py` | End-to-end in-memory pipeline: embed → retrieve → stitch → format |
| `test_api.py` | FastAPI `/ask` and `/playground` endpoints via `TestClient` |

All tests use the in-memory `MemoryVectorStore` — no ChromaDB instance required.

---

## How the RAG Pipeline Works

### Ingestion (offline, run once)

```
load_documents()      Scans data/raw_docs/**/*.md and *.txt
      │               Each file → { text, product, doc_name, source }
      ▼
chunk_text()          Splits by Markdown heading (##, ###, …), then
                      slides a 180-word window with 35-word overlap.
                      Each chunk → { text, section }
      │
      ▼
EmbeddingService      Encodes each chunk text into a 384-dim vector.
  .embed()            Uses sentence-transformers if installed,
                      otherwise falls back to a deterministic hash embedder.
      │
      ▼
ChromaVectorStore     Upserts records into a per-product collection.
  .upsert()           ID format: "<product>:<doc_name>:<chunk_id>"
```

### Query (online, per request)

```
CollectionResolver    Tokenises the query, scores each collection
  .resolve()          by overlap with its product keywords.
                      Returns the best collection + confidence + reason.
      │               Falls back to the only collection if just one exists.
      ▼
Retriever             Embeds the query, calls ChromaDB cosine search,
  .search()           returns top-K scored records.
      │
      ▼
ContextStitcher       For each hit, fetches chunk_id ± stitch_window
  .stitch()           neighbours from the same source file.
                      Deduplicates and sorts by (source, chunk_id).
      │
      ▼
LlmSynthesizer        (optional, use_llm=true)
  .synthesize()       Sends concatenated chunk text to Gemini gemini-2.0-flash-lite
                      with a system prompt constraining it to context-only answers.
      │
      ▼
MarkdownFormatter     Builds a structured Markdown string:
  .format()             ## Answer
                        ## Search Context
                        ## Relevant Documentation  (one ### per chunk)
                        ## Sources
```

---

## Embedding Strategy

The `EmbeddingService` uses a **two-tier approach**:

| Mode | Trigger | Quality | Speed |
|---|---|---|---|
| **`sentence-transformers`** | `sentence-transformers` installed (`requirements-ml.txt`) | High — real semantic similarity | Slower on first load (model download) |
| **Hash embedder** | `sentence-transformers` not installed (default) | Deterministic, keyword-level | Instant — no model download |

The hash embedder converts each token to a SHA-256 digest, accumulates a 384-dimensional sparse vector, and L2-normalises it. This is sufficient for getting started and running tests without GPU/internet access.

To switch to transformer embeddings:

```bash
pip install -r requirements-ml.txt
```

The model (`all-MiniLM-L6-v2`) is downloaded once and cached by HuggingFace.

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'app'`

**Cause:** You ran `python app/main.py` directly. Python only adds the current
directory to `sys.path`, so it cannot find the top-level `app` package when you
execute a file *inside* it.

**Fix:** Always launch with **uvicorn** from the **project root**:

```powershell
# Make sure you are in DocRrtrival\, then:
.venv\Scripts\uvicorn app.main:app --reload
```

Or use the module flag so Python resolves paths correctly:

```powershell
python -m uvicorn app.main:app --reload
```

### `uvicorn: command not found` (or similar)

The venv is not active. Either activate it first or call uvicorn through the
venv explicitly:

```powershell
# Activate (CMD)
.venv\Scripts\activate

# Or call directly without activating
.venv\Scripts\uvicorn app.main:app --reload
```

### Chroma collection list is empty after `/health`

You haven't indexed any documents yet. Run the indexer:

```powershell
python -m app.ingestion.indexer
```

---

## Contributing

1. Fork the repository and create a feature branch.
2. Install dev dependencies: `pip install -r requirements-dev.txt`
3. Make changes and add or update tests under `tests/`.
4. Run `pytest` and ensure all tests pass.
5. Open a pull request with a clear description of your changes.

---

*Docs Execution Agent — version 0.1.0 — Python ≥ 3.10*
