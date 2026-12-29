from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Multilingual Enterprise RAG"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://rag_user:rag_pass@localhost:5432/rag_db"
    database_url_sync: str = "postgresql://rag_user:rag_pass@localhost:5432/rag_db"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen2.5:7b"
    ollama_embed_model: str = "bge-m3"

    # Groq fallback (free tier)
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"

    # Google Gemini fallback (free tier)
    google_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"

    # RAG parameters
    chunk_size: int = 512
    chunk_overlap: int = 64
    top_k_bm25: int = 10
    top_k_dense: int = 10
    top_k_rerank: int = 5
    embed_dim: int = 1024

    # Reranker
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # CORS
    allowed_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
