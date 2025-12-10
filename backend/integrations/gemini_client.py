"""Google Gemini API client wrapper."""

from collections.abc import AsyncGenerator
from typing import Any

import google.generativeai as genai

from config import get_settings


class GeminiService:
    """Service for interacting with Google Gemini API."""

    def __init__(self, api_key: str | None = None):
        """
        Initialize Gemini client.

        Args:
            api_key: Google AI API key (uses settings if not provided)
        """
        settings = get_settings()
        self.api_key = api_key or settings.google_api_key
        if self.api_key:
            genai.configure(api_key=self.api_key)
        self._model: genai.GenerativeModel | None = None

    def _ensure_configured(self) -> None:
        """Ensure API is configured."""
        if not self.api_key:
            raise ValueError("Google AI API key not configured")

    def _get_model(self, model_name: str = "gemini-pro") -> genai.GenerativeModel:
        """Get or create the generative model."""
        self._ensure_configured()
        if self._model is None or self._model.model_name != model_name:
            self._model = genai.GenerativeModel(model_name)
        return self._model

    async def create_embedding(self, text: str) -> list[float]:
        """
        Create embedding for a single text using Gemini embedding model.

        Args:
            text: Text to embed

        Returns:
            Embedding vector
        """
        self._ensure_configured()
        result = genai.embed_content(
            model="models/embedding-001",
            content=text,
            task_type="retrieval_document",
        )
        return result["embedding"]

    async def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        """
        Create embeddings for multiple texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        self._ensure_configured()
        embeddings = []
        for text in texts:
            result = genai.embed_content(
                model="models/embedding-001",
                content=text,
                task_type="retrieval_document",
            )
            embeddings.append(result["embedding"])
        return embeddings

    async def chat_completion_stream(
        self,
        messages: list[dict[str, str]],
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion response.

        Args:
            messages: List of chat messages (OpenAI format)
            model: Model to use
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate

        Yields:
            Text chunks from the response
        """
        gemini_model = self._get_model(model)

        # Convert OpenAI message format to Gemini format
        history = []
        prompt = ""

        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            if msg["role"] == "system":
                # Prepend system message to first user message
                prompt = f"{msg['content']}\n\n"
            elif msg == messages[-1]:
                # Last message is the prompt
                prompt += msg["content"]
            else:
                history.append({"role": role, "parts": [msg["content"]]})

        # Create chat with history
        chat = gemini_model.start_chat(history=history)

        # Generate with streaming
        response = await chat.send_message_async(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
            stream=True,
        )

        async for chunk in response:
            if chunk.text:
                yield chunk.text

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str = "gemini-pro",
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
        gemini_model = self._get_model(model)

        # Convert message format
        history = []
        prompt = ""

        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            if msg["role"] == "system":
                prompt = f"{msg['content']}\n\n"
            elif msg == messages[-1]:
                prompt += msg["content"]
            else:
                history.append({"role": role, "parts": [msg["content"]]})

        chat = gemini_model.start_chat(history=history)

        response = await chat.send_message_async(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        )

        return response.text

    async def test_connection(self) -> dict[str, Any]:
        """
        Test the API connection.

        Returns:
            Dictionary with valid status and available models
        """
        try:
            self._ensure_configured()
            models = genai.list_models()
            available_models = [
                m.name for m in models
                if "generateContent" in m.supported_generation_methods
            ]
            return {
                "valid": True,
                "models": available_models[:5],
            }
        except Exception as e:
            error_msg = str(e)
            if "API_KEY" in error_msg.upper() or "INVALID" in error_msg.upper():
                return {"valid": False, "error": "Invalid API key"}
            return {"valid": False, "error": error_msg}
