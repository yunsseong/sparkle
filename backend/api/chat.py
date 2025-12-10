"""Chat API endpoints with SSE streaming."""

import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from api.deps import ApiKeysDep, DbSessionDep, RateLimitDep
from core.rag.pipeline import RAGPipeline
from db.models import Conversation, Message
from schemas.chat import ChatRequest, SourceMetadata

router = APIRouter()


async def create_sse_response(
    pipeline: RAGPipeline,
    request: ChatRequest,
    conversation: Conversation,
    conversation_history: list[dict[str, str]],
    db: DbSessionDep,
):
    """Generate SSE stream for chat response."""

    async def event_generator():
        try:
            # Get streaming response and sources
            stream, sources = await pipeline.query_stream(
                query=request.message,
                model=request.model,
                conversation_history=conversation_history,
            )

            # Collect full response for saving
            full_response = ""

            # Stream tokens
            async for token in stream:
                full_response += token
                event = {"type": "token", "data": token}
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            # Send sources
            sources_data = [s.model_dump() for s in sources]
            event = {"type": "sources", "data": sources_data}
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            # Save assistant message
            assistant_message = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=full_response,
                sources=sources_data,
                model=request.model,
            )
            db.add(assistant_message)
            await db.commit()

            # Send done event with conversation_id
            event = {"type": "done", "data": {"conversation_id": str(conversation.id)}}
            yield f"data: {json.dumps(event)}\n\n"

        except Exception as e:
            event = {"type": "error", "data": str(e)}
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Credentials": "true",
        },
    )


@router.post("/chat")
async def chat(
    request: ChatRequest,
    db: DbSessionDep,
    api_keys: ApiKeysDep,
    _rate_limit: RateLimitDep,
):
    """
    Chat endpoint with SSE streaming.

    Args:
        request: Chat request with message and model
        db: Database session
        api_keys: Decrypted API keys
        _rate_limit: Rate limit check (dependency)

    Returns:
        SSE stream with tokens, sources, and completion events
    """
    # Validate API keys
    if request.model.startswith("gpt") and not api_keys.get("openai"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OpenAI API key not configured",
        )
    if request.model.startswith("gemini") and not api_keys.get("google"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google AI API key not configured",
        )

    # Get or create conversation
    if request.conversation_id:
        result = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == request.conversation_id)
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
    else:
        # Create new conversation
        conversation = Conversation(
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message
        )
        db.add(conversation)
        await db.flush()

    # Save user message
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message,
    )
    db.add(user_message)
    await db.commit()

    # Build conversation history from database (explicit async query)
    conversation_history = []
    if request.conversation_id:
        # Fetch messages explicitly to avoid lazy loading in async context
        messages_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .where(Message.id != user_message.id)
            .order_by(Message.created_at)
        )
        messages = messages_result.scalars().all()
        for msg in messages:
            conversation_history.append({
                "role": msg.role,
                "content": msg.content,
            })

    # Initialize RAG pipeline
    pipeline = RAGPipeline(
        db_session=db,
        openai_api_key=api_keys.get("openai"),
        google_api_key=api_keys.get("google"),
    )

    # Return SSE stream
    return await create_sse_response(
        pipeline=pipeline,
        request=request,
        conversation=conversation,
        conversation_history=conversation_history,
        db=db,
    )
