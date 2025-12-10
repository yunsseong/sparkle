"""Embedding service for generating text embeddings."""

import hashlib
from typing import Literal

from config import get_settings
from integrations.openai_client import OpenAIService
from integrations.gemini_client import GeminiService
from integrations.local_client import LocalEmbeddingService
from integrations.redis_client import RedisService, get_redis_service


class EmbeddingService:
    """Service for generating and caching text embeddings."""

    def __init__(
        self,
        openai_api_key: str | None = None,
        google_api_key: str | None = None,
        provider: Literal["openai", "google", "local"] = "openai",
    ):
        """
        Initialize embedding service.

        Args:
            openai_api_key: OpenAI API key
            google_api_key: Google AI API key
            provider: Which provider to use for embeddings
        """
        settings = get_settings()

        # Auto-select local if enabled
        if settings.local_embedding_enabled:
            provider = "local"

        self.openai_service = OpenAIService(api_key=openai_api_key)
        self.gemini_service = GeminiService(api_key=google_api_key)
        self.local_service = LocalEmbeddingService()
        self.provider = provider
        self._redis: RedisService | None = None

    async def _get_redis(self) -> RedisService:
        """Get Redis service instance."""
        if self._redis is None:
            self._redis = await get_redis_service()
        return self._redis

    def _hash_text(self, text: str) -> str:
        """Create a hash of the text for caching."""
        return hashlib.sha256(text.encode()).hexdigest()[:16]

    async def create_embedding(
        self,
        text: str,
        use_cache: bool = True,
    ) -> list[float]:
        """
        Create embedding for a single text.

        Args:
            text: Text to embed
            use_cache: Whether to use Redis cache

        Returns:
            Embedding vector
        """
        if use_cache:
            text_hash = self._hash_text(text)
            redis = await self._get_redis()
            cached = await redis.get_cached_embedding(text_hash)
            if cached:
                return cached

        if self.provider == "local":
            embedding = await self.local_service.create_embedding(text)
        elif self.provider == "openai":
            embedding = await self.openai_service.create_embedding(text)
        else:
            embedding = await self.gemini_service.create_embedding(text)

        if use_cache:
            await redis.cache_embedding(text_hash, embedding)

        return embedding

    async def create_embeddings(
        self,
        texts: list[str],
        use_cache: bool = True,
    ) -> list[list[float]]:
        """
        Create embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            use_cache: Whether to use Redis cache

        Returns:
            List of embedding vectors
        """
        if not use_cache:
            if self.provider == "local":
                return await self.local_service.create_embeddings(texts)
            elif self.provider == "openai":
                return await self.openai_service.create_embeddings(texts)
            else:
                return await self.gemini_service.create_embeddings(texts)

        # Check cache for each text
        redis = await self._get_redis()
        results: list[list[float] | None] = []
        texts_to_embed: list[tuple[int, str]] = []

        for i, text in enumerate(texts):
            text_hash = self._hash_text(text)
            cached = await redis.get_cached_embedding(text_hash)
            if cached:
                results.append(cached)
            else:
                results.append(None)
                texts_to_embed.append((i, text))

        # Generate embeddings for uncached texts
        if texts_to_embed:
            uncached_texts = [t[1] for t in texts_to_embed]
            if self.provider == "local":
                new_embeddings = await self.local_service.create_embeddings(uncached_texts)
            elif self.provider == "openai":
                new_embeddings = await self.openai_service.create_embeddings(uncached_texts)
            else:
                new_embeddings = await self.gemini_service.create_embeddings(uncached_texts)

            # Update results and cache
            for (idx, text), embedding in zip(texts_to_embed, new_embeddings):
                results[idx] = embedding
                text_hash = self._hash_text(text)
                await redis.cache_embedding(text_hash, embedding)

        return results  # type: ignore
