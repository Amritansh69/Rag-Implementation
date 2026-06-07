"""chat.py — POST /chat endpoint.

Receives a user query + a session_id (from /upload) and uses the
configured LLM (OpenAI or Gemini) to answer from the uploaded documents.
No ChromaDB, no embeddings — the model's large context window handles everything.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.config import get_settings
from app.rag.synthesizer import LlmSynthesizer
from app.routers.upload import get_session

router = APIRouter()


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=2, description="The question to ask about the uploaded documents.")
    session_id: str = Field(..., description="Session ID returned by POST /upload.")


@router.post("/chat")
async def chat(request: ChatRequest) -> JSONResponse:
    """Answer a question using the configured LLM over the uploaded document text."""
    session = get_session(request.session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Please upload your files first.",
        )

    settings = get_settings()
    if not settings.openai_api_key and not settings.gemini_api_key:
        raise HTTPException(
            status_code=503,
            detail=(
                "No LLM API key configured. "
                "Set OPENAI_API_KEY or GEMINI_API_KEY in your .env file."
            ),
        )

    synthesizer = LlmSynthesizer(
        api_key=settings.gemini_api_key,
        openai_api_key=settings.openai_api_key,
    )
    answer = synthesizer.synthesize_from_text(request.query, session["text"])

    if answer is None:
        answer = (
            "> ⚠️ **No answer could be generated.** "
            "The LLM returned an empty response. Please try again."
        )

    return JSONResponse(
        {
            "answer": answer,
            "files": session["files"],
        }
    )

