import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Resolution:
    collection: str | None
    confidence: float
    reason: str


class CollectionResolver:
    def __init__(self, store) -> None:
        self.store = store

    def resolve(self, query: str, requested_collection: str | None = None) -> Resolution:
        collections = self.store.list_collections()
        if requested_collection:
            if requested_collection in collections:
                return Resolution(requested_collection, 1.0, "Requested collection exists")
            return Resolution(None, 0.0, f"Requested collection '{requested_collection}' was not found")

        normalized_query = _normalize(query)
        best_collection = None
        best_score = 0.0

        for collection in collections:
            product_terms = _collection_terms(collection)
            score = sum(1 for term in product_terms if term in normalized_query)
            weighted = min(0.95, score / max(1, len(product_terms)))
            if weighted > best_score:
                best_score = weighted
                best_collection = collection

        if best_collection and best_score >= 0.3:
            return Resolution(best_collection, best_score, "Matched product terms in query")
        if len(collections) == 1:
            return Resolution(collections[0], 0.6, "Only one collection is available")
        return Resolution(None, 0.0, "No product collection could be resolved confidently")


def _collection_terms(collection: str) -> set[str]:
    base = collection.removesuffix("_docs")
    return {term for term in re.split(r"[_\W]+", base.lower()) if term and term not in {"docs", "doc"}}


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))

