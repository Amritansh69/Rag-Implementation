from app.config import Settings
from app.ingestion.embedder import EmbeddingService
from app.rag.collection_resolver import CollectionResolver
from app.rag.context_stitcher import ContextStitcher
from app.rag.formatter import MarkdownFormatter
from app.rag.retriever import Retriever
from app.rag.synthesizer import LlmSynthesizer
from app.schemas.query import Source


class RagPipeline:
    def __init__(self, store, settings: Settings) -> None:
        self.store = store
        self.settings = settings
        self.resolver = CollectionResolver(store)
        self.retriever = Retriever(store, EmbeddingService(settings.embedding_model))
        self.stitcher = ContextStitcher(store, settings.stitch_window)
        self.formatter = MarkdownFormatter()
        self.synthesizer = LlmSynthesizer(
            api_key=settings.gemini_api_key,
            openai_api_key=settings.openai_api_key,
        )

    def answer(self, query: str, collection: str | None = None, top_k: int | None = None, use_llm: bool = False) -> dict:
        resolution = self.resolver.resolve(query, collection)
        if not resolution.collection:
            answer = self.formatter.format(query, None, resolution.reason, [])
            return {"answer": answer, "collection": None, "confidence": 0.0, "sources": []}

        hits = self.retriever.search(query, resolution.collection, top_k or self.settings.default_top_k)
        records = self.stitcher.stitch(resolution.collection, hits)
        direct_answer = self.synthesizer.synthesize(query, records) if use_llm else None
        answer = self.formatter.format(query, resolution.collection, resolution.reason, records, direct_answer)
        confidence = max([resolution.confidence, *[float(hit.get("score", 0.0)) for hit in hits]], default=resolution.confidence)
        return {
            "answer": answer,
            "collection": resolution.collection,
            "confidence": round(confidence, 4),
            "sources": [Source(**record["metadata"], score=record.get("score")).model_dump() for record in records],
        }

