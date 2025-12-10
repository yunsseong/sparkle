"""Pydantic schemas for document management."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    """Response schema for document upload."""

    id: UUID
    status: Literal["pending"] = "pending"


class DocumentResponse(BaseModel):
    """Response schema for a single document."""

    id: UUID
    filename: str
    original_name: str
    file_type: str
    file_size: int
    status: Literal["pending", "processing", "completed", "failed"]
    chunk_count: int
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    # Progress fields (optional, from Redis)
    progress: int | None = None
    progress_stage: str | None = None
    progress_message: str | None = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Response schema for document listing."""

    documents: list[DocumentResponse]
    total: int


class DocumentProgressResponse(BaseModel):
    """Response schema for document processing progress."""

    document_id: UUID
    progress: int = 0
    stage: str = "pending"
    message: str = ""
