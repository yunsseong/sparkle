"""Conversation API endpoints."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import selectinload

from api.deps import DbSessionDep
from db.models import Conversation, Message
from schemas.chat import (
    ConversationDetail,
    ConversationListItem,
    ConversationResponse,
    MessageResponse,
)

router = APIRouter()


@router.get("", response_model=list[ConversationListItem])
async def list_conversations(
    db: DbSessionDep,
    skip: int = 0,
    limit: int = 50,
):
    """
    List all conversations with pagination.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum records to return

    Returns:
        List of conversation summaries
    """
    # Get conversations with last message
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
    )
    conversations = result.scalars().all()

    items = []
    for conv in conversations:
        last_message = None
        if conv.messages:
            sorted_messages = sorted(conv.messages, key=lambda x: x.created_at, reverse=True)
            last_message = sorted_messages[0].content[:100] + "..." if sorted_messages else None

        items.append(
            ConversationListItem(
                id=conv.id,
                title=conv.title,
                last_message=last_message,
                updated_at=conv.updated_at,
            )
        )

    return items


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    db: DbSessionDep,
):
    """
    Get a single conversation with all messages.

    Args:
        conversation_id: Conversation UUID
        db: Database session

    Returns:
        Conversation with messages

    Raises:
        HTTPException: If conversation not found
    """
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    # Sort messages by created_at
    sorted_messages = sorted(conversation.messages, key=lambda x: x.created_at)

    return ConversationDetail(
        id=conversation.id,
        title=conversation.title,
        messages=[
            MessageResponse(
                id=msg.id,
                conversation_id=msg.conversation_id,
                role=msg.role,
                content=msg.content,
                sources=msg.sources,
                model=msg.model,
                created_at=msg.created_at,
            )
            for msg in sorted_messages
        ],
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    db: DbSessionDep,
):
    """
    Delete a conversation and all its messages.

    Args:
        conversation_id: Conversation UUID
        db: Database session

    Raises:
        HTTPException: If conversation not found
    """
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    await db.delete(conversation)
    await db.commit()


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: UUID,
    title: str,
    db: DbSessionDep,
):
    """
    Update conversation title.

    Args:
        conversation_id: Conversation UUID
        title: New title
        db: Database session

    Returns:
        Updated conversation

    Raises:
        HTTPException: If conversation not found
    """
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    conversation.title = title
    await db.commit()
    await db.refresh(conversation)

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
    )
