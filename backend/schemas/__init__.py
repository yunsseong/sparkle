"""Pydantic schemas module."""

from schemas.chat import (
    ChatRequest,
    ChatStreamEvent,
    ConversationDetail,
    ConversationListItem,
    ConversationResponse,
    MessageResponse,
    SourceMetadata,
)
from schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from schemas.admin import (
    AdminAuthRequest,
    AdminAuthResponse,
    ApiKeyTestRequest,
    ApiKeyTestResponse,
    ApiKeyUpdateRequest,
)
from schemas.evaluation import (
    EvaluationDetailResponse,
    EvaluationResponse,
    RAGASResults,
)

__all__ = [
    # Chat
    "ChatRequest",
    "ChatStreamEvent",
    "ConversationDetail",
    "ConversationListItem",
    "ConversationResponse",
    "MessageResponse",
    "SourceMetadata",
    # Document
    "DocumentListResponse",
    "DocumentResponse",
    "DocumentUploadResponse",
    # Admin
    "AdminAuthRequest",
    "AdminAuthResponse",
    "ApiKeyTestRequest",
    "ApiKeyTestResponse",
    "ApiKeyUpdateRequest",
    # Evaluation
    "EvaluationDetailResponse",
    "EvaluationResponse",
    "RAGASResults",
]
