from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    app_env: str = Field("development", alias="APP_ENV")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    database_url: str = Field("sqlite:///./regintel_rag.db", alias="DATABASE_URL")
    chroma_db_dir: Path = Field(Path("./chroma_db"), alias="CHROMA_DB_DIR")
    chroma_host: str | None = Field(None, alias="CHROMA_HOST")
    chroma_port: int = Field(8000, alias="CHROMA_PORT")
    groq_model_name: str = Field("llama-3.3-70b-versatile", alias="GROQ_MODEL_NAME")
    groq_api_key: str = Field("", alias="GROQ_API_KEY")
    gemini_model_name: str = Field("gemini-1.5-flash", alias="GEMINI_MODEL_NAME")
    gemini_api_key: str = Field("", alias="GEMINI_API_KEY")
    embedding_model_name: str = Field("BAAI/bge-small-en-v1.5", alias="EMBEDDING_MODEL_NAME")
    flashrank_model_name: str = Field("ms-marco-MiniLM-L-12-v2", alias="FLASHRANK_MODEL_NAME")
    langfuse_public_key: str = Field("", alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str = Field("", alias="LANGFUSE_SECRET_KEY")
    langfuse_host: str = Field("https://cloud.langfuse.com", alias="LANGFUSE_HOST")
    langfuse_project: str = Field("regintel-rag", alias="LANGFUSE_PROJECT")
    self_rag_confidence_threshold: float = Field(0.65, alias="SELF_RAG_CONFIDENCE_THRESHOLD")
    self_rag_max_retries: int = Field(2, alias="SELF_RAG_MAX_RETRIES")
    api_host: str = Field("0.0.0.0", alias="API_HOST")
    api_port: int = Field(8080, alias="API_PORT")
    streamlit_port: int = Field(8501, alias="STREAMLIT_PORT")
    redis_url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")
    admin_api_key: str | None = Field(None, alias="ADMIN_API_KEY")
    max_upload_bytes: int = Field(25 * 1024 * 1024, alias="MAX_UPLOAD_BYTES")
    llm_timeout_seconds: int = Field(60, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(3, alias="LLM_MAX_RETRIES")
    virus_scan_fail_closed: bool = Field(False, alias="VIRUS_SCAN_FAIL_CLOSED")
    s3_bucket: str | None = Field(None, alias="S3_BUCKET")
    s3_region: str = Field("us-east-1", alias="S3_REGION")
    parent_chunk_size: int = Field(2000, alias="PARENT_CHUNK_SIZE")
    child_chunk_size: int = Field(400, alias="CHILD_CHUNK_SIZE")
    child_chunk_overlap: int = Field(60, alias="CHILD_CHUNK_OVERLAP")
    retrieval_top_k: int = Field(12, alias="RETRIEVAL_TOP_K")
    rerank_top_k: int = Field(8, alias="RERANK_TOP_K")
    query_cache_ttl_seconds: int = Field(900, alias="QUERY_CACHE_TTL_SECONDS")


settings = Settings()


def validate_production_settings() -> None:
    """Fail fast if critical secrets are missing in production."""
    if settings.app_env.lower() != "production":
        return
    missing: list[str] = []
    required = [
        ("GROQ_API_KEY", settings.groq_api_key),
        ("GEMINI_API_KEY", settings.gemini_api_key),
        ("LANGFUSE_PUBLIC_KEY", settings.langfuse_public_key),
        ("LANGFUSE_SECRET_KEY", settings.langfuse_secret_key),
    ]
    for name, value in required:
        if not value:
            missing.append(name)
    if not settings.admin_api_key:
        missing.append("ADMIN_API_KEY")
    if missing:
        raise RuntimeError(f"Missing required production env vars: {', '.join(missing)}")
