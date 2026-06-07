from __future__ import annotations

import math
from collections import defaultdict
from typing import Any


class MemoryVectorStore:
    def __init__(self) -> None:
        self.collections: dict[str, list[dict[str, Any]]] = defaultdict(list)

    def list_collections(self) -> list[str]:
        return sorted(self.collections)

    def upsert(self, collection: str, records: list[dict[str, Any]]) -> None:
        existing = {record["id"]: record for record in self.collections[collection]}
        for record in records:
            existing[record["id"]] = record
        self.collections[collection] = list(existing.values())

    def query(self, collection: str, embedding: list[float], top_k: int) -> list[dict[str, Any]]:
        results = []
        for record in self.collections.get(collection, []):
            score = _cosine(embedding, record["embedding"])
            results.append({**record, "score": score})
        return sorted(results, key=lambda item: item["score"], reverse=True)[:top_k]

    def get_neighbors(self, collection: str, metadata: dict[str, Any], window: int) -> list[dict[str, Any]]:
        chunk_id = metadata.get("chunk_id")
        source = metadata.get("source")
        if chunk_id is None or source is None:
            return []
        low, high = int(chunk_id) - window, int(chunk_id) + window
        neighbors = [
            record
            for record in self.collections.get(collection, [])
            if record["metadata"].get("source") == source
            and low <= int(record["metadata"].get("chunk_id", -9999)) <= high
        ]
        return sorted(neighbors, key=lambda item: int(item["metadata"].get("chunk_id", 0)))


class ChromaVectorStore:
    def __init__(self, path: str) -> None:
        import chromadb

        self.client = chromadb.PersistentClient(path=path)

    def list_collections(self) -> list[str]:
        return sorted(collection.name for collection in self.client.list_collections())

    def upsert(self, collection: str, records: list[dict[str, Any]]) -> None:
        if not records:
            return
        chroma_collection = self.client.get_or_create_collection(name=collection)
        chroma_collection.upsert(
            ids=[record["id"] for record in records],
            documents=[record["text"] for record in records],
            embeddings=[record["embedding"] for record in records],
            metadatas=[record["metadata"] for record in records],
        )

    def query(self, collection: str, embedding: list[float], top_k: int) -> list[dict[str, Any]]:
        chroma_collection = self.client.get_or_create_collection(name=collection)
        # Cap n_results to the actual document count — ChromaDB raises an error
        # if n_results exceeds the number of stored embeddings.
        actual_count = chroma_collection.count()
        if actual_count == 0:
            return []
        safe_top_k = min(top_k, actual_count)
        raw = chroma_collection.query(query_embeddings=[embedding], n_results=safe_top_k)
        results = []
        for idx, record_id in enumerate(raw.get("ids", [[]])[0]):
            distance = raw.get("distances", [[]])[0][idx]
            results.append(
                {
                    "id": record_id,
                    "text": raw.get("documents", [[]])[0][idx],
                    "metadata": raw.get("metadatas", [[]])[0][idx],
                    "score": 1 / (1 + float(distance)),
                }
            )
        return results

    def get_neighbors(self, collection: str, metadata: dict[str, Any], window: int) -> list[dict[str, Any]]:
        chunk_id = metadata.get("chunk_id")
        source = metadata.get("source")
        if chunk_id is None or source is None:
            return []
        chroma_collection = self.client.get_or_create_collection(name=collection)
        raw = chroma_collection.get(
            where={
                "$and": [
                    {"source": {"$eq": source}},
                    {"chunk_id": {"$gte": int(chunk_id) - window}},
                    {"chunk_id": {"$lte": int(chunk_id) + window}},
                ]
            },
            include=["documents", "metadatas"],
        )
        records = [
            {"id": record_id, "text": doc, "metadata": meta}
            for record_id, doc, meta in zip(raw.get("ids", []), raw.get("documents", []), raw.get("metadatas", []))
        ]
        return sorted(records, key=lambda item: int(item["metadata"].get("chunk_id", 0)))


def _cosine(left: list[float], right: list[float]) -> float:
    numerator = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left)) or 1.0
    right_norm = math.sqrt(sum(b * b for b in right)) or 1.0
    return numerator / (left_norm * right_norm)

