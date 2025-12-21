"""Document management endpoints."""

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from sqlalchemy import func, select

from api.deps import AdminDep, DbSessionDep, SettingsDep
from db.models import Chunk, Document
from integrations.qdrant_client import get_qdrant_service
from integrations.redis_client import get_redis_service
from schemas.document import (
    DocumentListResponse,
    DocumentProgressResponse,
    DocumentResponse,
    DocumentUploadResponse,
)

router = APIRouter()

# Magic bytes for file type validation
FILE_SIGNATURES = {
    "pdf": [b"%PDF"],
    "docx": [b"PK\x03\x04"],  # ZIP-based format
    "pptx": [b"PK\x03\x04"],  # ZIP-based format
    "txt": None,  # No specific signature, allow any
    "md": None,   # No specific signature, allow any
}


def get_file_extension(filename: str) -> str:
    """Get file extension from filename."""
    return Path(filename).suffix.lower().lstrip(".")


def validate_file_content(content: bytes, extension: str) -> bool:
    """
    Validate file content matches expected type using magic bytes.

    Args:
        content: File content bytes
        extension: Expected file extension

    Returns:
        True if file content matches expected type
    """
    signatures = FILE_SIGNATURES.get(extension)

    # Text files don't have specific signatures
    if signatures is None:
        # For txt/md, verify it's valid UTF-8 text
        if extension in ("txt", "md"):
            try:
                # Find valid UTF-8 boundary (don't cut in middle of multi-byte char)
                sample = content[:1000]
                # Backtrack from end to find valid UTF-8 boundary
                # UTF-8 continuation bytes are 10xxxxxx (0x80-0xBF)
                end = len(sample)
                while end > 0 and 0x80 <= sample[end - 1] <= 0xBF:
                    end -= 1
                # If we hit a start byte of multi-byte sequence, exclude it too
                if end > 0 and sample[end - 1] >= 0xC0:
                    end -= 1
                sample[:end].decode("utf-8")
                return True
            except UnicodeDecodeError:
                return False
        return True

    # Check if content starts with any valid signature
    for sig in signatures:
        if content.startswith(sig):
            return True

    return False


@router.post("", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: DbSessionDep = None,
    settings: SettingsDep = None,
    _admin: AdminDep = None,
):
    """
    Upload a document for processing.

    Args:
        file: Uploaded file
        db: Database session
        settings: Application settings
        _admin: Admin authentication

    Returns:
        Document ID and status

    Raises:
        HTTPException: If file type not allowed or too large
    """
    # Validate file extension
    extension = get_file_extension(file.filename or "")
    if extension not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{extension}' not allowed. Allowed: {settings.allowed_extensions}",
        )

    # Read file content
    content = await file.read()
    file_size = len(content)

    # Validate file content matches extension (magic bytes check)
    if not validate_file_content(content, extension):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File content does not match '{extension}' format. Possible file type spoofing detected.",
        )

    # Validate file size
    if file_size > settings.max_upload_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.max_upload_size // (1024*1024)}MB",
        )

    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}.{extension}"
    file_path = Path(settings.upload_dir) / unique_filename

    # Ensure upload directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Save file
    with open(file_path, "wb") as f:
        f.write(content)

    # Create document record
    document = Document(
        filename=unique_filename,
        original_name=file.filename or "unknown",
        file_type=extension,
        file_size=file_size,
        status="pending",
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Trigger Celery task for processing
    from tasks.document_tasks import process_document
    process_document.delay(str(document.id))

    return DocumentUploadResponse(id=document.id)


@router.post("/url", response_model=DocumentUploadResponse)
async def upload_url(
    url: str,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Add a web URL for processing.

    Args:
        url: Web URL to process
        db: Database session
        _admin: Admin authentication

    Returns:
        Document ID and status
    """
    # Create document record for URL
    document = Document(
        filename=url,
        original_name=url,
        file_type="url",
        file_size=0,
        status="pending",
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Trigger Celery task for URL processing
    from tasks.document_tasks import process_url
    process_url.delay(str(document.id))

    return DocumentUploadResponse(id=document.id)


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    db: DbSessionDep,
    _admin: AdminDep,
    skip: int = 0,
    limit: int = 50,
):
    """
    List all documents.

    Args:
        db: Database session
        _admin: Admin authentication
        skip: Number of records to skip
        limit: Maximum records to return

    Returns:
        List of documents with total count
    """
    # Get total count
    count_result = await db.execute(select(func.count(Document.id)))
    total = count_result.scalar() or 0

    # Get documents
    result = await db.execute(
        select(Document)
        .order_by(Document.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    documents = result.scalars().all()

    # Get Redis for progress data
    redis = await get_redis_service()

    # Build response with progress data for processing documents
    doc_responses = []
    for doc in documents:
        response = DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            original_name=doc.original_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            status=doc.status,
            chunk_count=doc.chunk_count,
            error_message=doc.error_message,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
        )
        # Add progress info for processing documents
        if doc.status == "processing":
            progress_data = await redis.get_document_progress(str(doc.id))
            if progress_data:
                response.progress = progress_data.get("progress", 0)
                response.progress_stage = progress_data.get("stage", "")
                response.progress_message = progress_data.get("message", "")
        doc_responses.append(response)

    return DocumentListResponse(
        documents=doc_responses,
        total=total,
    )


@router.get("/{document_id}/progress", response_model=DocumentProgressResponse)
async def get_document_progress(
    document_id: uuid.UUID,
    _admin: AdminDep,
):
    """
    Get document processing progress.

    Args:
        document_id: Document UUID
        _admin: Admin authentication

    Returns:
        Progress information
    """
    redis = await get_redis_service()
    progress_data = await redis.get_document_progress(str(document_id))

    if progress_data:
        return DocumentProgressResponse(
            document_id=document_id,
            progress=progress_data.get("progress", 0),
            stage=progress_data.get("stage", "pending"),
            message=progress_data.get("message", ""),
        )

    return DocumentProgressResponse(
        document_id=document_id,
        progress=0,
        stage="pending",
        message="",
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: uuid.UUID,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Get a single document.

    Args:
        document_id: Document UUID
        db: Database session
        _admin: Admin authentication

    Returns:
        Document details

    Raises:
        HTTPException: If document not found
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        original_name=document.original_name,
        file_type=document.file_type,
        file_size=document.file_size,
        status=document.status,
        chunk_count=document.chunk_count,
        error_message=document.error_message,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    db: DbSessionDep,
    settings: SettingsDep,
    _admin: AdminDep,
):
    """
    Delete a document and all associated data.

    Args:
        document_id: Document UUID
        db: Database session
        settings: Application settings
        _admin: Admin authentication

    Raises:
        HTTPException: If document not found
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # 1. Delete from Qdrant first (with wait=True for sync completion)
    try:
        qdrant = get_qdrant_service()
        await qdrant.delete_by_document_id(str(document_id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete vectors from Qdrant: {str(e)}",
        )

    # 2. Delete file if exists
    if document.file_type != "url":
        file_path = Path(settings.upload_dir) / document.filename
        if file_path.exists():
            try:
                os.remove(file_path)
            except Exception:
                pass  # 파일 삭제 실패해도 계속 진행

    # 3. Delete from database (cascades to chunks)
    await db.delete(document)
    await db.commit()


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
async def reprocess_document(
    document_id: uuid.UUID,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Reprocess a document.

    Args:
        document_id: Document UUID
        db: Database session
        _admin: Admin authentication

    Returns:
        Updated document status

    Raises:
        HTTPException: If document not found
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Reset status
    document.status = "pending"
    document.error_message = None
    await db.commit()

    # Trigger Celery task for reprocessing
    from tasks.document_tasks import process_document
    process_document.delay(str(document.id))

    await db.refresh(document)

    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        original_name=document.original_name,
        file_type=document.file_type,
        file_size=document.file_size,
        status=document.status,
        chunk_count=document.chunk_count,
        error_message=document.error_message,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )
