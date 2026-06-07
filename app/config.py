from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Docs Execution Agent"
    chroma_path: str = "./chroma_db"
    docs_path: str = "./data/raw_docs"
    default_top_k: int = Field(default=5, ge=1, le=20)
    stitch_window: int = Field(default=1, ge=0, le=3)
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    gemini_api_key: str | None = None
    openai_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()

