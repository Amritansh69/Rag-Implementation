"""upload.py — POST /upload endpoint.

Accepts one or more files (PDF, .txt, .md), extracts their text,
chunks → embeds → upserts into ChromaDB, and returns the collection
name + chunk count so the UI can immediately query the new collection.

Also maintains a lightweight in-memory session store so the /chat
endpoint can retrieve the raw document text without re-reading files.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.ingestion.chunker import chunk_text
from app.ingestion.embedder import EmbeddingService
from app.ingestion.loader import SUPPORTED_EXTENSIONS, load_from_bytes
from app.rag.vector_store import ChromaVectorStore

router = APIRouter()

# ---------------------------------------------------------------------------
# In-memory session store  {session_id: {"text": str, "files": list[str]}}
# ---------------------------------------------------------------------------
_SESSIONS: dict[str, dict[str, Any]] = {}


def get_session(session_id: str) -> dict[str, Any] | None:
    """Return the session dict for *session_id*, or None if not found."""
    return _SESSIONS.get(session_id)


def _store_session(files: list[str], combined_text: str) -> str:
    """Persist combined text under a new session ID and return it."""
    session_id = str(uuid.uuid4())
    _SESSIONS[session_id] = {"text": combined_text, "files": files}
    return session_id


def _collection_name(stem: str) -> str:
    return f"{stem.lower().replace(' ', '_').replace('-', '_')}_docs"


@router.post("/upload")
async def upload_files(files: list[UploadFile]) -> JSONResponse:
    """Ingest uploaded files into ChromaDB and return collection info."""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    settings = get_settings()
    store = ChromaVectorStore(settings.chroma_path)
    embedder = EmbeddingService(settings.embedding_model)

    results = []

    for upload in files:
        filename = upload.filename or "unknown"
        suffix = Path(filename).suffix.lower()

        if suffix not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=415,
                detail=(
                    f"Unsupported file type '{suffix}'. "
                    f"Allowed: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
                ),
            )

        content = await upload.read()
        if not content:
            raise HTTPException(status_code=400, detail=f"File '{filename}' is empty.")

        doc = load_from_bytes(filename, content)
        chunks = chunk_text(doc["text"])

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail=f"Could not extract any text from '{filename}'.",
            )

        texts = [c["text"] for c in chunks]
        embeddings = embedder.embed(texts)
        collection = _collection_name(doc["product"])

        records = []
        for chunk_id, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            records.append(
                {
                    "id": f"{doc['product']}:{doc['doc_name']}:{chunk_id}",
                    "text": chunk["text"],
                    "embedding": embedding,
                    "metadata": {
                        "product": doc["product"],
                        "doc_name": doc["doc_name"],
                        "section": chunk["section"],
                        "chunk_id": chunk_id,
                        "source": doc["source"],
                    },
                }
            )

        store.upsert(collection, records)
        results.append(
            {
                "filename": filename,
                "collection": collection,
                "chunks": len(records),
                "text": doc["text"],
            }
        )

    # Build a session so /chat can reference the raw text
    all_filenames = [r["filename"] for r in results]
    combined_text = "\n\n".join(r["text"] for r in results)
    session_id = _store_session(all_filenames, combined_text)

    # Strip internal "text" field before returning to client
    for r in results:
        r.pop("text", None)

    return JSONResponse({"session_id": session_id, "uploads": results})


@router.get("/collections")
def list_collections() -> JSONResponse:
    """Return all available ChromaDB collection names."""
    settings = get_settings()
    store = ChromaVectorStore(settings.chroma_path)
    return JSONResponse({"collections": store.list_collections()})
