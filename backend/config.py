"""Application configuration using Pydantic Settings."""

import secrets
from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    app_name: str = "RAG Chatbot"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://raguser:ragpassword@localhost:5432/ragchatbot"

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "documents"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Security - REQUIRED (no defaults for security)
    encryption_key: str  # Must be 32 bytes, REQUIRED
    jwt_secret: str  # REQUIRED
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # 24 hours

    # Admin credentials - REQUIRED (no insecure defaults)
    admin_username: str  # REQUIRED
    admin_password_hash: str  # REQUIRED - bcrypt hash of password

    @field_validator("encryption_key")
    @classmethod
    def validate_encryption_key(cls, v: str) -> str:
        """Ensure encryption key is exactly 32 bytes."""
        if len(v.encode()) != 32:
            raise ValueError("encryption_key must be exactly 32 bytes")
        if v == "your-32-byte-secret-key-here!!":
            raise ValueError("encryption_key must be changed from default value")
        return v

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """Ensure JWT secret is strong enough."""
        if len(v) < 32:
            raise ValueError("jwt_secret must be at least 32 characters")
        if v == "your-jwt-secret-key-here":
            raise ValueError("jwt_secret must be changed from default value")
        return v

    @field_validator("admin_password_hash")
    @classmethod
    def validate_admin_password_hash(cls, v: str) -> str:
        """Ensure admin password is a bcrypt hash."""
        if not v.startswith("$2b$") and not v.startswith("$2a$"):
            raise ValueError("admin_password_hash must be a bcrypt hash (use: python -c \"from passlib.hash import bcrypt; print(bcrypt.hash('your-password'))\")")
        return v

    # LLM Providers (loaded from DB, these are fallbacks)
    openai_api_key: str | None = None
    google_api_key: str | None = None
    cohere_api_key: str | None = None

    # Local Model Settings (MLX/LM Studio)
    local_llm_enabled: bool = False
    local_llm_base_url: str = "http://host.docker.internal:1234/v1"  # LM Studio default
    local_llm_model: str = "qwen3-8b-4bit"  # Model name in LM Studio
    local_embedding_enabled: bool = False
    local_embedding_base_url: str = "http://host.docker.internal:1234/v1"
    local_embedding_model: str = "bge-m3"

    # RAG Settings
    embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = 1536  # OpenAI: 1536, BGE-M3: 1024
    chunk_size: int = 800  # 검색 정확도 향상 (1000 → 800)
    chunk_overlap: int = 150  # 청크 크기에 비례 조정
    max_context_tokens: int = 8000
    top_k_retrieval: int = 30  # 더 많은 후보 검색 (20 → 30)
    top_k_rerank: int = 8  # LLM에 더 많은 컨텍스트 (5 → 8)
    rrf_k: int = 60

    # Default LLM model
    default_model: Literal["gpt-4o", "gemini-2.0-flash", "local"] = "gpt-4o"

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds

    # File upload
    max_upload_size: int = 50 * 1024 * 1024  # 50MB
    allowed_extensions: list[str] = ["pdf", "docx", "pptx", "txt", "md"]
    upload_dir: str = "/app/uploads"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
