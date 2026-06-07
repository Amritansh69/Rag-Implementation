from app.rag.collection_resolver import CollectionResolver
from app.rag.vector_store import MemoryVectorStore


def test_resolves_collection_from_product_terms():
    store = MemoryVectorStore()
    store.collections["router_x_docs"] = []
    store.collections["firewall_y_docs"] = []

    resolution = CollectionResolver(store).resolve("How do I configure VLAN on Router X?")

    assert resolution.collection == "router_x_docs"
    assert resolution.confidence > 0


def test_returns_none_for_ambiguous_multiple_collections():
    store = MemoryVectorStore()
    store.collections["router_x_docs"] = []
    store.collections["firewall_y_docs"] = []

    resolution = CollectionResolver(store).resolve("How do I configure VLAN?")

    assert resolution.collection is None

