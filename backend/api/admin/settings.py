"""Settings and API key management endpoints."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from api.deps import AdminDep, DbSessionDep
from db.models import Setting
from integrations.openai_client import OpenAIService
from integrations.gemini_client import GeminiService
from schemas.admin import (
    ApiKeyStatusResponse,
    ApiKeyTestRequest,
    ApiKeyTestResponse,
    ApiKeyUpdateRequest,
    DefaultModelUpdateRequest,
    RAGSettingsResponse,
    RAGSettingsUpdateRequest,
)
from config import get_settings
from utils.encryption import decrypt_value, encrypt_value

router = APIRouter()


@router.get("/api-keys", response_model=ApiKeyStatusResponse)
async def get_api_key_status(
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Get API key configuration status.

    Args:
        db: Database session
        _admin: Admin authentication

    Returns:
        Status of each API key and default model
    """
    status_response = ApiKeyStatusResponse()

    # Check each provider
    for provider in ["openai", "google", "cohere"]:
        result = await db.execute(
            select(Setting).where(Setting.key == f"{provider}_api_key")
        )
        setting = result.scalar_one_or_none()
        if setting:
            try:
                decrypt_value(setting.value)
                setattr(status_response, provider, True)
            except ValueError:
                pass

    # Get default model
    result = await db.execute(
        select(Setting).where(Setting.key == "default_model")
    )
    setting = result.scalar_one_or_none()
    if setting:
        status_response.default_model = setting.value

    return status_response


@router.put("/api-keys")
async def update_api_key(
    request: ApiKeyUpdateRequest,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Update an API key.

    Args:
        request: Provider and API key
        db: Database session
        _admin: Admin authentication

    Returns:
        Success status
    """
    key_name = f"{request.provider}_api_key"
    encrypted_value = encrypt_value(request.api_key)

    # Upsert setting
    result = await db.execute(
        select(Setting).where(Setting.key == key_name)
    )
    setting = result.scalar_one_or_none()

    if setting:
        setting.value = encrypted_value
    else:
        setting = Setting(key=key_name, value=encrypted_value)
        db.add(setting)

    await db.commit()

    return {"status": "saved", "provider": request.provider}


@router.post("/api-keys/test", response_model=ApiKeyTestResponse)
async def test_api_key(
    request: ApiKeyTestRequest,
    _admin: AdminDep,
):
    """
    Test an API key validity.

    Args:
        request: Provider and API key to test
        _admin: Admin authentication

    Returns:
        Validity status and available models
    """
    if request.provider == "openai":
        service = OpenAIService(api_key=request.api_key)
        result = await service.test_connection()
    elif request.provider == "google":
        service = GeminiService(api_key=request.api_key)
        result = await service.test_connection()
    else:
        return ApiKeyTestResponse(
            valid=False,
            error=f"Unknown provider: {request.provider}",
        )

    return ApiKeyTestResponse(
        valid=result["valid"],
        models=result.get("models"),
        error=result.get("error"),
    )


@router.delete("/api-keys/{provider}")
async def delete_api_key(
    provider: str,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Delete an API key.

    Args:
        provider: API provider (openai, google, cohere)
        db: Database session
        _admin: Admin authentication

    Returns:
        Success status
    """
    key_name = f"{provider}_api_key"

    result = await db.execute(
        select(Setting).where(Setting.key == key_name)
    )
    setting = result.scalar_one_or_none()

    if setting:
        await db.delete(setting)
        await db.commit()

    return {"status": "deleted", "provider": provider}


@router.put("/default-model")
async def update_default_model(
    request: DefaultModelUpdateRequest,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Update default LLM model.

    Args:
        request: New default model
        db: Database session
        _admin: Admin authentication

    Returns:
        Success status
    """
    result = await db.execute(
        select(Setting).where(Setting.key == "default_model")
    )
    setting = result.scalar_one_or_none()

    if setting:
        setting.value = request.model
    else:
        setting = Setting(key="default_model", value=request.model)
        db.add(setting)

    await db.commit()

    return {"status": "saved", "model": request.model}


@router.get("/rag-settings", response_model=RAGSettingsResponse)
async def get_rag_settings(
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Get RAG configuration settings.

    Args:
        db: Database session
        _admin: Admin authentication

    Returns:
        Current RAG settings
    """
    settings = get_settings()
    response = RAGSettingsResponse()

    # Load settings from DB, fall back to config defaults
    setting_keys = ["chunk_size", "chunk_overlap", "top_k_retrieval", "top_k_rerank"]

    for key in setting_keys:
        result = await db.execute(
            select(Setting).where(Setting.key == f"rag_{key}")
        )
        setting = result.scalar_one_or_none()
        if setting:
            setattr(response, key, int(setting.value))
        else:
            # Use config defaults
            setattr(response, key, getattr(settings, key))

    return response


@router.put("/rag-settings")
async def update_rag_settings(
    request: RAGSettingsUpdateRequest,
    db: DbSessionDep,
    _admin: AdminDep,
):
    """
    Update RAG configuration settings.

    Args:
        request: New RAG settings
        db: Database session
        _admin: Admin authentication

    Returns:
        Success status
    """
    settings_to_update = {
        "chunk_size": request.chunk_size,
        "chunk_overlap": request.chunk_overlap,
        "top_k_retrieval": request.top_k_retrieval,
        "top_k_rerank": request.top_k_rerank,
    }

    for key, value in settings_to_update.items():
        result = await db.execute(
            select(Setting).where(Setting.key == f"rag_{key}")
        )
        setting = result.scalar_one_or_none()

        if setting:
            setting.value = str(value)
        else:
            setting = Setting(key=f"rag_{key}", value=str(value))
            db.add(setting)

    await db.commit()

    return {"status": "saved", "settings": settings_to_update}
