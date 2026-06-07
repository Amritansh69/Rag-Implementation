from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=2)
    collection: str | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)
    use_llm: bool = False


class Source(BaseModel):
    product: str | None = None
    doc_name: str | None = None
    section: str | None = None
    chunk_id: int | None = None
    source: str | None = None
    score: float | None = None


class QueryResponse(BaseModel):
    answer: str
    collection: str | None
    confidence: float
    sources: list[Source]

