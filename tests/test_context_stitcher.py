from app.rag.context_stitcher import ContextStitcher
from app.rag.vector_store import MemoryVectorStore


def test_stitcher_adds_neighboring_chunks():
    store = MemoryVectorStore()
    records = [
        _record(0, "before"),
        _record(1, "match"),
        _record(2, "after"),
    ]
    store.upsert("router_x_docs", records)

    stitched = ContextStitcher(store, window=1).stitch("router_x_docs", [{**records[1], "score": 0.9}])

    assert [record["text"] for record in stitched] == ["before", "match", "after"]


def _record(chunk_id: int, text: str) -> dict:
    return {
        "id": f"doc:{chunk_id}",
        "text": text,
        "embedding": [1.0, 0.0],
        "metadata": {
            "product": "router-x",
            "doc_name": "guide",
            "section": "VLAN",
            "chunk_id": chunk_id,
            "source": "guide.md",
        },
    }

