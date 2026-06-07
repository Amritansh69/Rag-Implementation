from __future__ import annotations


class LlmSynthesizer:
    """Synthesizes a direct answer using either OpenAI or Google Gemini API.

    Priority: OpenAI (if openai_api_key set) → Gemini (if gemini_api_key set)
    """

    OPENAI_MODEL = "gpt-3.5-turbo"
    GEMINI_MODEL = "gemini-2.5-flash"

    SYSTEM_PROMPT = (
        "You are a helpful document assistant. "
        "Answer only from the provided context. "
        "If the context is insufficient, say that clearly. "
        "Be concise, accurate, and use Markdown formatting."
    )

    def __init__(self, api_key: str | None = None, openai_api_key: str | None = None) -> None:
        self.api_key = api_key                    # Gemini key
        self.openai_api_key = openai_api_key      # OpenAI key

    # ── Internal helpers ─────────────────────────────────────────────────────

    def _call_openai(self, prompt: str) -> str | None:
        """Call the OpenAI Chat Completions API."""
        try:
            from openai import OpenAI
        except ImportError:
            return "> ⚠️ **openai package not installed.** Run: `pip install openai`"

        try:
            client = OpenAI(api_key=self.openai_api_key)
            response = client.chat.completions.create(
                model=self.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user",   "content": prompt},
                ],
                temperature=0.2,
            )
            return response.choices[0].message.content
        except Exception as exc:
            error_msg = str(exc)
            if "401" in error_msg or "Incorrect API key" in error_msg or "invalid_api_key" in error_msg:
                return "> ⚠️ **Invalid OpenAI API key.** Check your `.env` file."
            if "429" in error_msg or "rate_limit" in error_msg.lower():
                return "> ⚠️ **OpenAI rate limit reached.** Please wait a moment and try again."
            if "insufficient_quota" in error_msg:
                return "> ⚠️ **OpenAI quota exceeded.** Check your billing at platform.openai.com."
            return None

    def _call_gemini(self, prompt: str) -> str | None:
        """Call the Google Gemini API."""
        try:
            from google import genai
            from google.genai import types
        except ImportError:
            return None

        try:
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.SYSTEM_PROMPT,
                    temperature=0.2,
                ),
            )
            return response.text
        except Exception as exc:
            error_msg = str(exc)
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                return "> ⚠️ **Gemini rate limit reached.** Please wait a moment and try again."
            if "401" in error_msg or "API_KEY" in error_msg.upper():
                return "> ⚠️ **Invalid or missing Gemini API key.** Check your `.env` file."
            return None

    def _call(self, prompt: str) -> str | None:
        """Route to OpenAI if key is set, otherwise fall back to Gemini."""
        if self.openai_api_key:
            return self._call_openai(prompt)
        if self.api_key:
            return self._call_gemini(prompt)
        return None

    # ── Public API ───────────────────────────────────────────────────────────

    def synthesize(self, query: str, records: list[dict]) -> str | None:
        """Synthesize an answer from retrieved chunk records (existing RAG pipeline)."""
        if not self.openai_api_key and not self.api_key:
            return None
        context = "\n\n".join(record["text"] for record in records)
        prompt = f"Question:\n{query}\n\nContext:\n{context}"
        return self._call(prompt)

    def synthesize_from_text(self, query: str, full_text: str) -> str | None:
        """Synthesize an answer from raw document text (used by /chat endpoint).

        Passes the entire document as context, leveraging the model's large
        context window instead of ChromaDB retrieval.
        """
        if not self.openai_api_key and not self.api_key:
            return None
        prompt = f"Question:\n{query}\n\nDocument Content:\n{full_text}"
        return self._call(prompt)
