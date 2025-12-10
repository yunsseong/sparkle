"""Pydantic schemas for RAGAS evaluation."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class RAGASResults(BaseModel):
    """RAGAS evaluation metrics."""

    faithfulness: float = Field(..., ge=0, le=1, description="Faithfulness score")
    answer_relevancy: float = Field(..., ge=0, le=1, description="Answer relevancy score")
    context_precision: float = Field(..., ge=0, le=1, description="Context precision score")
    context_recall: float = Field(..., ge=0, le=1, description="Context recall score")
    overall_score: float = Field(..., ge=0, le=1, description="Overall score")


class EvaluationResponse(BaseModel):
    """Response schema for evaluation initiation."""

    id: UUID
    status: Literal["running"] = "running"


class EvaluationDetailResponse(BaseModel):
    """Response schema for evaluation details."""

    id: UUID
    dataset_name: str | None = None
    status: Literal["running", "completed", "failed"]
    results: RAGASResults | None = None
    details: dict[str, Any] | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class EvaluationListResponse(BaseModel):
    """Response schema for evaluation listing."""

    evaluations: list[EvaluationDetailResponse]
    total: int
