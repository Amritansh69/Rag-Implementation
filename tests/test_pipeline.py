from app.config import Settings
from app.rag.pipeline import RagPipeline
from app.rag.vector_store import MemoryVectorStore


def test_pipeline_retrieves_and_formats_answer():
    store = MemoryVectorStore()
    store.upsert(
        "router_x_docs",
        [
            {
                "id": "router-x:guide:0",
                "text": "Router X VLAN setup uses vlan 10 and switchport access vlan 10.",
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
    settings = Settings(embedding_model="local-hash", default_top_k=1, stitch_window=0)

    result = RagPipeline(store, settings).answer("How do I configure VLAN on Router X?")

    assert result["collection"] == "router_x_docs"
    assert "VLAN Setup" in result["answer"]
    assert result["sources"]

