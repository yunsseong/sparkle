"""OpenAI API client wrapper."""

from collections.abc import AsyncGenerator
from typing import Any

import openai
from openai import AsyncOpenAI

from config import get_settings


class OpenAIService:
    """Service for interacting with OpenAI API."""

    def __init__(self, api_key: str | None = None):
        """
        Initialize OpenAI client.

        Args:
            api_key: OpenAI API key (uses settings if not provided)
        """
        settings = get_settings()
        self.api_key = api_key or settings.openai_api_key
        self.client = AsyncOpenAI(api_key=self.api_key) if self.api_key else None
        self.embedding_model = settings.embedding_model

    def _ensure_client(self) -> AsyncOpenAI:
        """Ensure client is initialized."""
        if self.client is None:
            raise ValueError("OpenAI API key not configured")
        return self.client

    async def create_embedding(self, text: str) -> list[float]:
        """
        Create embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            Embedding vector
        """
        client = self._ensure_client()
        response = await client.embeddings.create(
            model=self.embedding_model,
            input=text,
        )
        return response.data[0].embedding

    async def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        """
        Create embeddings for multiple texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        client = self._ensure_client()
        response = await client.embeddings.create(
            model=self.embedding_model,
            input=texts,
        )
        # Sort by index to maintain order
        sorted_data = sorted(response.data, key=lambda x: x.index)
        return [item.embedding for item in sorted_data]

    async def chat_completion_stream(
        self,
        messages: list[dict[str, str]],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion response.

        Args:
            messages: List of chat messages
            model: Model to use
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate

        Yields:
            Text chunks from the response
        """
        client = self._ensure_client()

        # Use max_completion_tokens for newer models (o1, gpt-4o, etc.)
        # and max_tokens for older models
        use_new_param = any(x in model.lower() for x in ["o1", "gpt-4o", "gpt-5"])

        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }

        if use_new_param:
            params["max_completion_tokens"] = max_tokens
        else:
            params["max_tokens"] = max_tokens

        stream = await client.chat.completions.create(**params)

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> str:
        """
        Get chat completion response (non-streaming).

        Args:
            messages: List of chat messages
            model: Model to use
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate

        Returns:
            Complete response text
        """
        client = self._ensure_client()

        # Use max_completion_tokens for newer models (o1, gpt-4o, etc.)
        # and max_tokens for older models
        use_new_param = any(x in model.lower() for x in ["o1", "gpt-4o", "gpt-5"])

        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }

        if use_new_param:
            params["max_completion_tokens"] = max_tokens
        else:
            params["max_tokens"] = max_tokens

        response = await client.chat.completions.create(**params)

        return response.choices[0].message.content or ""

    async def test_connection(self) -> dict[str, Any]:
        """
        Test the API connection.

        Returns:
            Dictionary with valid status and available models
        """
        try:
            client = self._ensure_client()
            models = await client.models.list()
            available_models = [
                m.id for m in models.data
                if "gpt" in m.id.lower() or "text-embedding" in m.id.lower()
            ]
            return {
                "valid": True,
                "models": sorted(available_models)[:10],
            }
        except openai.AuthenticationError:
            return {"valid": False, "error": "Invalid API key"}
        except Exception as e:
            return {"valid": False, "error": str(e)}
