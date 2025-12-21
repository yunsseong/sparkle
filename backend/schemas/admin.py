"""Pydantic schemas for admin endpoints."""

from typing import Literal

from pydantic import BaseModel, Field


class AdminAuthRequest(BaseModel):
    """Request schema for admin authentication."""

    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=100)


class AdminAuthResponse(BaseModel):
    """Response schema for admin authentication."""

    token: str
    token_type: str = "bearer"


class ApiKeyUpdateRequest(BaseModel):
    """Request schema for API key update."""

    provider: Literal["openai", "google", "cohere"] = Field(
        ..., description="API provider"
    )
    api_key: str = Field(..., min_length=1, description="API key value")


class ApiKeyTestRequest(BaseModel):
    """Request schema for API key testing."""

    provider: Literal["openai", "google", "cohere"] = Field(
        ..., description="API provider"
    )
    api_key: str = Field(..., min_length=1, description="API key to test")


class ApiKeyTestResponse(BaseModel):
    """Response schema for API key testing."""

    valid: bool
    models: list[str] | None = None
    error: str | None = None


class ApiKeyStatusResponse(BaseModel):
    """Response schema for API key status."""

    openai: bool = Field(False, description="Whether OpenAI API key is configured")
    google: bool = Field(False, description="Whether Google API key is configured")
    cohere: bool = Field(False, description="Whether Cohere API key is configured")
    default_model: str = Field("gpt-5.2", description="Default model for chat")


class DefaultModelUpdateRequest(BaseModel):
    """Request schema for updating default model."""

    model: Literal["gpt-5.2", "gemini-3-pro-preview"] = Field(
        ..., description="Default model to use"
    )


class RAGSettingsResponse(BaseModel):
    """Response schema for RAG settings."""

    chunk_size: int = Field(800, description="Chunk size for document processing")
    chunk_overlap: int = Field(150, description="Overlap between chunks")
    top_k_retrieval: int = Field(30, description="Number of documents to retrieve")
    top_k_rerank: int = Field(8, description="Number of documents after reranking")


class RAGSettingsUpdateRequest(BaseModel):
    """Request schema for updating RAG settings."""

    chunk_size: int = Field(..., ge=100, le=4000, description="Chunk size (100-4000)")
    chunk_overlap: int = Field(..., ge=0, le=1000, description="Chunk overlap (0-1000)")
    top_k_retrieval: int = Field(..., ge=5, le=100, description="Retrieval count (5-100)")
    top_k_rerank: int = Field(..., ge=1, le=20, description="Rerank count (1-20)")


class PasswordChangeRequest(BaseModel):
    """Request schema for password change."""

    current_password: str = Field(..., min_length=1, max_length=100)
    new_password: str = Field(..., min_length=8, max_length=100)
