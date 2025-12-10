"""API dependencies for dependency injection."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from config import Settings, get_settings
from db.session import get_db
from integrations.qdrant_client import QdrantService, get_qdrant_service
from integrations.redis_client import RedisService, get_redis_service
from utils.auth import decode_access_token
from utils.encryption import decrypt_value
from db.models import Setting
from sqlalchemy import select

# Type aliases for dependency injection
SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSessionDep = Annotated[AsyncSession, Depends(get_db)]
DBDep = DbSessionDep  # Alias for consistency

# Security
security = HTTPBearer(auto_error=False)


async def get_qdrant() -> QdrantService:
    """Get Qdrant service."""
    return get_qdrant_service()


async def get_redis() -> RedisService:
    """Get Redis service."""
    return await get_redis_service()


QdrantDep = Annotated[QdrantService, Depends(get_qdrant)]
RedisDep = Annotated[RedisService, Depends(get_redis)]


async def get_current_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> dict:
    """
    Validate admin JWT token from Authorization header or httpOnly cookie.

    Returns:
        Decoded token payload

    Raises:
        HTTPException: If token is invalid or missing
    """
    token = None

    # First try Authorization header
    if credentials is not None:
        token = credentials.credentials
    # Then try httpOnly cookie
    elif "admin_token" in request.cookies:
        token = request.cookies.get("admin_token")

    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not payload.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return payload


AdminDep = Annotated[dict, Depends(get_current_admin)]


async def get_api_keys(db: DbSessionDep) -> dict[str, str | None]:
    """
    Get decrypted API keys from database.

    Returns:
        Dictionary with API keys (None if not set)
    """
    keys = {"openai": None, "google": None, "cohere": None}

    for provider in keys:
        result = await db.execute(
            select(Setting).where(Setting.key == f"{provider}_api_key")
        )
        setting = result.scalar_one_or_none()
        if setting:
            try:
                keys[provider] = decrypt_value(setting.value)
            except ValueError:
                pass  # Invalid encryption, treat as not set

    return keys


ApiKeysDep = Annotated[dict[str, str | None], Depends(get_api_keys)]


async def rate_limit_check(
    request: Request,
    redis: RedisDep,
    settings: SettingsDep,
) -> None:
    """
    Check rate limit for the request.

    Raises:
        HTTPException: If rate limit exceeded
    """
    # Get client IP
    client_ip = request.client.host if request.client else "unknown"

    is_allowed, remaining = await redis.check_rate_limit(
        identifier=client_ip,
        limit=settings.rate_limit_requests,
        window=settings.rate_limit_window,
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"X-RateLimit-Remaining": "0"},
        )


RateLimitDep = Annotated[None, Depends(rate_limit_check)]
