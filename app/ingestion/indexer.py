from pathlib import Path

from app.config import get_settings
from app.ingestion.chunker import chunk_text
from app.ingestion.embedder import EmbeddingService
from app.ingestion.loader import load_documents
from app.rag.vector_store import ChromaVectorStore


def collection_name(product: str) -> str:
    return f"{product.lower().replace(' ', '_').replace('-', '_')}_docs"


def index_documents(docs_path: str | None = None, chroma_path: str | None = None) -> int:
    settings = get_settings()
    docs_root = docs_path or settings.docs_path
    store = ChromaVectorStore(chroma_path or settings.chroma_path)
    embedder = EmbeddingService(settings.embedding_model)
    indexed = 0

    for doc in load_documents(docs_root):
        chunks = chunk_text(doc["text"])
        texts = [chunk["text"] for chunk in chunks]
        embeddings = embedder.embed(texts)
        collection = collection_name(doc["product"])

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
        indexed += len(records)

    return indexed


if __name__ == "__main__":
    count = index_documents()
    print(f"Indexed {count} chunks from {Path(get_settings().docs_path).resolve()}")

