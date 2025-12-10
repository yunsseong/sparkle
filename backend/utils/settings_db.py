"""Database settings helpers for reading settings from DB."""

from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Setting
from config import get_settings


@dataclass
class LocalModelConfig:
    """Local model configuration from database."""

    llm_enabled: bool = False
    llm_base_url: str = "http://host.docker.internal:1234/v1"
    llm_model: str = "qwen3-8b-4bit"
    embedding_enabled: bool = False
    embedding_base_url: str = "http://host.docker.internal:1234/v1"
    embedding_model: str = "bge-m3"


def get_local_model_settings_sync(session: Session) -> LocalModelConfig:
    """
    Get local model settings from database (sync version).

    Args:
        session: Synchronous database session

    Returns:
        LocalModelConfig with current settings
    """
    settings = get_settings()
    config = LocalModelConfig(
        llm_enabled=settings.local_llm_enabled,
        llm_base_url=settings.local_llm_base_url,
        llm_model=settings.local_llm_model,
        embedding_enabled=settings.local_embedding_enabled,
        embedding_base_url=settings.local_embedding_base_url,
        embedding_model=settings.local_embedding_model,
    )

    # Override with DB values if they exist
    setting_map = {
        "local_llm_enabled": ("llm_enabled", lambda x: x.lower() == "true"),
        "local_llm_base_url": ("llm_base_url", str),
        "local_llm_model": ("llm_model", str),
        "local_embedding_enabled": ("embedding_enabled", lambda x: x.lower() == "true"),
        "local_embedding_base_url": ("embedding_base_url", str),
        "local_embedding_model": ("embedding_model", str),
    }

    for db_key, (config_attr, converter) in setting_map.items():
        result = session.execute(
            select(Setting).where(Setting.key == db_key)
        )
        setting = result.scalar_one_or_none()
        if setting:
            setattr(config, config_attr, converter(setting.value))

    return config


async def get_local_model_settings_async(session: AsyncSession) -> LocalModelConfig:
    """
    Get local model settings from database (async version).

    Args:
        session: Async database session

    Returns:
        LocalModelConfig with current settings
    """
    settings = get_settings()
    config = LocalModelConfig(
        llm_enabled=settings.local_llm_enabled,
        llm_base_url=settings.local_llm_base_url,
        llm_model=settings.local_llm_model,
        embedding_enabled=settings.local_embedding_enabled,
        embedding_base_url=settings.local_embedding_base_url,
        embedding_model=settings.local_embedding_model,
    )

    # Override with DB values if they exist
    setting_map = {
        "local_llm_enabled": ("llm_enabled", lambda x: x.lower() == "true"),
        "local_llm_base_url": ("llm_base_url", str),
        "local_llm_model": ("llm_model", str),
        "local_embedding_enabled": ("embedding_enabled", lambda x: x.lower() == "true"),
        "local_embedding_base_url": ("embedding_base_url", str),
        "local_embedding_model": ("embedding_model", str),
    }

    for db_key, (config_attr, converter) in setting_map.items():
        result = await session.execute(
            select(Setting).where(Setting.key == db_key)
        )
        setting = result.scalar_one_or_none()
        if setting:
            setattr(config, config_attr, converter(setting.value))

    return config
