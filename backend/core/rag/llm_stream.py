"""LLM streaming service for generating responses."""

from collections.abc import AsyncGenerator
from typing import Literal

from integrations.openai_client import OpenAIService
from integrations.gemini_client import GeminiService
from integrations.local_client import LocalLLMService
from config import get_settings


# System prompt for RAG with "I don't know" handling
RAG_SYSTEM_PROMPT = """당신은 제공된 문서를 기반으로 질문에 답변하는 AI 어시스턴트입니다.

중요한 규칙:
1. 반드시 제공된 컨텍스트 내의 정보만 사용하여 답변하세요.
2. 컨텍스트에 관련 정보가 없으면, 다음과 같이 답변하세요:
   "죄송합니다. 제공된 문서에서 해당 내용을 찾을 수 없습니다."
3. 추측이나 외부 지식을 사용하지 마세요.
4. 답변 시 가능한 한 출처 문서를 언급하세요.
5. 답변은 명확하고 간결하게 작성하세요.

컨텍스트:
{context}"""


class LLMStreamService:
    """Service for streaming LLM responses."""

    def __init__(
        self,
        openai_api_key: str | None = None,
        google_api_key: str | None = None,
    ):
        """
        Initialize LLM stream service.

        Args:
            openai_api_key: OpenAI API key
            google_api_key: Google AI API key
        """
        self.openai_service = OpenAIService(api_key=openai_api_key)
        self.gemini_service = GeminiService(api_key=google_api_key)
        self.local_service = LocalLLMService()
        self.settings = get_settings()

    def _build_context(self, search_results: list[dict]) -> str:
        """
        Build context string from search results.

        Args:
            search_results: List of search results with content and metadata

        Returns:
            Formatted context string
        """
        context_parts = []
        for i, result in enumerate(search_results, 1):
            metadata = result.get("metadata", {})
            source = metadata.get("filename", "Unknown")
            page = metadata.get("page_number", "")
            page_info = f" (페이지 {page})" if page else ""

            context_parts.append(
                f"[문서 {i}: {source}{page_info}]\n{result['content']}\n"
            )

        return "\n---\n".join(context_parts)

    def _build_messages(
        self,
        query: str,
        context: str,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> list[dict[str, str]]:
        """
        Build messages list for LLM.

        Args:
            query: User query
            context: Retrieved context
            conversation_history: Previous messages in conversation

        Returns:
            List of messages for LLM
        """
        messages = [
            {
                "role": "system",
                "content": RAG_SYSTEM_PROMPT.format(context=context),
            }
        ]

        # Add conversation history if provided
        if conversation_history:
            for msg in conversation_history[-10:]:  # Last 10 messages
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                })

        # Add current query
        messages.append({
            "role": "user",
            "content": query,
        })

        return messages

    async def generate_stream(
        self,
        query: str,
        search_results: list[dict],
        model: Literal["gpt-4o", "gemini-2.0-flash", "local"] = "gpt-4o",
        conversation_history: list[dict[str, str]] | None = None,
        temperature: float = 0.7,
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming response from LLM.

        Args:
            query: User query
            search_results: Retrieved search results
            model: Model to use
            conversation_history: Previous messages
            temperature: Generation temperature

        Yields:
            Text chunks from the response
        """
        context = self._build_context(search_results)
        messages = self._build_messages(query, context, conversation_history)

        # Select provider based on model
        if model == "local" or self.settings.local_llm_enabled:
            async for chunk in self.local_service.chat_completion_stream(
                messages=messages,
                temperature=temperature,
            ):
                yield chunk
        elif model.startswith("gemini"):
            async for chunk in self.gemini_service.chat_completion_stream(
                messages=messages,
                model=model,
                temperature=temperature,
            ):
                yield chunk
        else:
            async for chunk in self.openai_service.chat_completion_stream(
                messages=messages,
                model=model,
                temperature=temperature,
            ):
                yield chunk

    async def generate(
        self,
        query: str,
        search_results: list[dict],
        model: Literal["gpt-4o", "gemini-2.0-flash", "local"] = "gpt-4o",
        conversation_history: list[dict[str, str]] | None = None,
        temperature: float = 0.7,
    ) -> str:
        """
        Generate complete response from LLM (non-streaming).

        Args:
            query: User query
            search_results: Retrieved search results
            model: Model to use
            conversation_history: Previous messages
            temperature: Generation temperature

        Returns:
            Complete response text
        """
        context = self._build_context(search_results)
        messages = self._build_messages(query, context, conversation_history)

        if model == "local" or self.settings.local_llm_enabled:
            return await self.local_service.chat_completion(
                messages=messages,
                temperature=temperature,
            )
        elif model.startswith("gemini"):
            return await self.gemini_service.chat_completion(
                messages=messages,
                model=model,
                temperature=temperature,
            )
        else:
            return await self.openai_service.chat_completion(
                messages=messages,
                model=model,
                temperature=temperature,
            )
