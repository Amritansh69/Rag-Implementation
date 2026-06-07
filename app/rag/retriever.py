from app.ingestion.embedder import EmbeddingService


class Retriever:
    def __init__(self, store, embedder: EmbeddingService) -> None:
        self.store = store
        self.embedder = embedder

    def search(self, query: str, collection: str, top_k: int) -> list[dict]:
        query_embedding = self.embedder.embed([query])[0]
        return self.store.query(collection, query_embedding, top_k)

