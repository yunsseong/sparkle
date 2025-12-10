"""RAGAS evaluation endpoints."""

import uuid
from typing import Literal

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from sqlalchemy import func, select

from api.deps import AdminDep, DbSessionDep
from db.models import Evaluation
from schemas.evaluation import (
    EvaluationDetailResponse,
    EvaluationListResponse,
    EvaluationResponse,
    RAGASResults,
)

router = APIRouter()


@router.post("", response_model=EvaluationResponse)
async def create_evaluation(
    file: UploadFile = File(...),
    db: DbSessionDep = None,
    _admin: AdminDep = None,
):
    """
    Start a new RAGAS evaluation.

    Args:
        file: Evaluation dataset JSON file
        db: Database session
        _admin: Admin authentication

    Returns:
        Evaluation ID and status
    """
    # Validate file type
    if not file.filename or not file.filename.endswith(".json"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a JSON file",
        )

    # Read file content
    content = await file.read()

    # Create evaluation record
    evaluation = Evaluation(
        dataset_name=file.filename,
        details={"status": "running", "dataset_content": content.decode("utf-8")},
    )
    db.add(evaluation)
    await db.commit()
    await db.refresh(evaluation)

    # TODO: Trigger Celery task for evaluation
    # run_ragas_evaluation.delay(str(evaluation.id))

    return EvaluationResponse(id=evaluation.id)


@router.get("", response_model=EvaluationListResponse)
async def list_evaluations(
    db: DbSessionDep,
    _admin: AdminDep,
    skip: int = 0,
    limit: int = 20,
):
    """
    List all evaluations.

    Args:
        db: Database session
        _admin: Admin authentication
        skip: Number of records to skip
        limit: Maximum records to return

    Returns:
        List of evaluations with total count
    """
    # Get total count
    count_result = await db.execute(select(func.count(Evaluation.id)))
    total = count_result.scalar() or 0

    # Get evaluations
    result = await db.execute(
        select(Evaluation)
        .order_by(Evaluation.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    evaluations = result.scalars().all()

    items = []
    for eval_record in evaluations:
        status_value: Literal["running", "completed", "failed"] = "running"
        if eval_record.details:
            status_value = eval_record.details.get("status", "running")

        results = None
        if eval_record.overall_score is not None:
            results = RAGASResults(
                faithfulness=float(eval_record.faithfulness or 0),
                answer_relevancy=float(eval_record.answer_relevancy or 0),
                context_precision=float(eval_record.context_precision or 0),
                context_recall=float(eval_record.context_recall or 0),
                overall_score=float(eval_record.overall_score or 0),
            )

        items.append(
            EvaluationDetailResponse(
                id=eval_record.id,
                dataset_name=eval_record.dataset_name,
                status=status_value,
                results=results,
                details=eval_record.details,
                created_at=eval_record.created_at,
            )
        )

    return EvaluationListResponse(evaluations=items, total=total)


@router.get("/{evaluation_id}", response_model=EvaluationDetailResponse)
async def get_evaluation(
    evaluation_id: uuid.UUID,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Get evaluation details.

    Args:
        evaluation_id: Evaluation UUID
        db: Database session
        _admin: Admin authentication

    Returns:
        Evaluation details with metrics

    Raises:
        HTTPException: If evaluation not found
    """
    result = await db.execute(
        select(Evaluation).where(Evaluation.id == evaluation_id)
    )
    eval_record = result.scalar_one_or_none()

    if not eval_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation not found",
        )

    status_value: Literal["running", "completed", "failed"] = "running"
    if eval_record.details:
        status_value = eval_record.details.get("status", "running")

    results = None
    if eval_record.overall_score is not None:
        results = RAGASResults(
            faithfulness=float(eval_record.faithfulness or 0),
            answer_relevancy=float(eval_record.answer_relevancy or 0),
            context_precision=float(eval_record.context_precision or 0),
            context_recall=float(eval_record.context_recall or 0),
            overall_score=float(eval_record.overall_score or 0),
        )

    return EvaluationDetailResponse(
        id=eval_record.id,
        dataset_name=eval_record.dataset_name,
        status=status_value,
        results=results,
        details=eval_record.details,
        created_at=eval_record.created_at,
    )


@router.delete("/{evaluation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_evaluation(
    evaluation_id: uuid.UUID,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Delete an evaluation.

    Args:
        evaluation_id: Evaluation UUID
        db: Database session
        _admin: Admin authentication

    Raises:
        HTTPException: If evaluation not found
    """
    result = await db.execute(
        select(Evaluation).where(Evaluation.id == evaluation_id)
    )
    eval_record = result.scalar_one_or_none()

    if not eval_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation not found",
        )

    await db.delete(eval_record)
    await db.commit()
