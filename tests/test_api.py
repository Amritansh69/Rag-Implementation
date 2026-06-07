from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.rag.pipeline import RagPipeline
from app.rag.vector_store import MemoryVectorStore


def test_ask_endpoint_returns_query_response(monkeypatch):
    store = MemoryVectorStore()
    store.upsert(
        "router_x_docs",
        [
            {
                "id": "router-x:guide:0",
                "text": "Router X VLAN setup uses switchport access vlan 10.",
                "embedding": [1.0, 0.0, 0.0],
                "metadata": {
                    "product": "router-x",
                    "doc_name": "guide",
                    "section": "VLAN Setup",
                    "chunk_id": 0,
                    "source": "guide.md",
                },
            }
        ],
    )
    monkeypatch.setattr("app.main.pipeline", RagPipeline(store, Settings(embedding_model="local-hash", stitch_window=0)))

    response = TestClient(app).get("/ask", params={"query": "How do I configure VLAN on Router X?", "top_k": 1})

    assert response.status_code == 200
    assert response.json()["collection"] == "router_x_docs"


def test_playground_renders_html_response(monkeypatch):
    store = MemoryVectorStore()
    store.upsert(
        "router_x_docs",
        [
            {
                "id": "router-x:guide:0",
                "text": "Router X VLAN setup uses switchport access vlan 10.",
                "embedding": [1.0, 0.0, 0.0],
                "metadata": {
                    "product": "router-x",
                    "doc_name": "guide",
                    "section": "VLAN Setup",
                    "chunk_id": 0,
                    "source": "guide.md",
                },
            }
        ],
    )
    monkeypatch.setattr("app.main.pipeline", RagPipeline(store, Settings(embedding_model="local-hash", stitch_window=0)))

    response = TestClient(app).get("/playground", params={"query": "How do I configure VLAN on Router X?"})

    assert response.status_code == 200
    assert "DocChat" in response.text
    assert "Ask Your Documents" in response.text
