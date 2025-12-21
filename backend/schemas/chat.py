"""Pydantic schemas for chat endpoints."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class SourceMetadata(BaseModel):
    """Source metadata for RAG responses."""

    document_name: str = Field(..., description="Name of the source document")
    page_numbers: list[int] | None = Field(None, description="Page numbers if applicable")
    chunk_id: str = Field(..., description="Unique identifier of the chunk")
    relevance_score: float = Field(..., ge=0, le=1, description="Relevance score 0-1")
    snippet: str = Field(..., description="Text snippet from the source")


class ChatRequest(BaseModel):
    """Request schema for chat endpoint."""

    conversation_id: UUID | None = Field(None, description="ID of existing conversation")
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    model: Literal["gpt-5.2", "gemini-3-pro-preview"] = Field(
        "gpt-5.2", description="LLM model to use"
    )


class ChatStreamEvent(BaseModel):
    """SSE event for streaming chat responses."""

    type: Literal["token", "sources", "done", "error"] = Field(
        ..., description="Event type"
    )
    data: str | list[SourceMetadata] | None = Field(None, description="Event data")


class MessageResponse(BaseModel):
    """Response schema for a single message."""

    id: UUID
    conversation_id: UUID
    role: Literal["user", "assistant"]
    content: str
    sources: list[SourceMetadata] | None = None
    model: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """Response schema for a conversation."""

    id: UUID
    title: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConversationListItem(BaseModel):
    """List item for conversation listing."""

    id: UUID
    title: str | None = None
    last_message: str | None = None
    updated_at: datetime


class ConversationDetail(BaseModel):
    """Detailed conversation with messages."""

    id: UUID
    title: str | None = None
    messages: list[MessageResponse]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
