from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.rag.pipeline import RagPipeline
from app.rag.vector_store import ChromaVectorStore
from app.routers import chat, upload
from app.schemas.query import QueryRequest, QueryResponse


settings = get_settings()
app = FastAPI(title=settings.app_name)
store = ChromaVectorStore(settings.chroma_path)
pipeline = RagPipeline(store, settings)

# Register new routers
app.include_router(upload.router)
app.include_router(chat.router)

# Mount static assets (playground HTML, etc.)
_static_dir = Path(__file__).parent / "static"
_static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Redirect root URL to the playground UI."""
    return RedirectResponse(url="/playground")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "collections": store.list_collections()}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    result = pipeline.answer(
        query=request.query,
        collection=request.collection,
        top_k=request.top_k,
        use_llm=request.use_llm,
    )
    return QueryResponse(**result)


@app.get("/ask", response_model=QueryResponse)
def ask(query: str, collection: str | None = None, top_k: int | None = None, use_llm: bool = False) -> QueryResponse:
    result = pipeline.answer(query=query, collection=collection, top_k=top_k, use_llm=use_llm)
    return QueryResponse(**result)


@app.get("/playground", response_class=HTMLResponse)
def playground() -> str:
    """Serve the interactive playground UI."""
    # Re-read on every request so edits are reflected without server restart
    return (_static_dir / "playground.html").read_text(encoding="utf-8")

