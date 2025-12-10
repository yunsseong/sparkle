"""Main RAG pipeline orchestrator."""

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from core.rag.embeddings import EmbeddingService
from core.rag.hybrid_search import HybridSearchService
from core.rag.llm_stream import LLMStreamService
from schemas.chat import SourceMetadata


@dataclass
class RAGResponse:
    """Response from RAG pipeline."""

    content: str
    sources: list[SourceMetadata]


class RAGPipeline:
    """Orchestrates the complete RAG pipeline."""

    def __init__(
        self,
        db_session: AsyncSession,
        openai_api_key: str | None = None,
        google_api_key: str | None = None,
    ):
        """
        Initialize RAG pipeline.

        Args:
            db_session: Database session
            openai_api_key: OpenAI API key
            google_api_key: Google AI API key
        """
        self.settings = get_settings()
        self.db = db_session

        # Initialize services
        self.embedding_service = EmbeddingService(
            openai_api_key=openai_api_key,
            google_api_key=google_api_key,
            provider="openai" if openai_api_key else "google",
        )

        self.search_service = HybridSearchService(
            embedding_service=self.embedding_service,
            db_session=db_session,
        )

        self.llm_service = LLMStreamService(
            openai_api_key=openai_api_key,
            google_api_key=google_api_key,
        )

    def _extract_sources(
        self,
        search_results: list[dict[str, Any]],
    ) -> list[SourceMetadata]:
        """
        Extract source metadata from search results.

        Args:
            search_results: List of search results

        Returns:
            List of source metadata
        """
        sources = []
        for result in search_results:
            metadata = result.get("metadata", {})
            sources.append(
                SourceMetadata(
                    document_name=metadata.get("filename", "Unknown"),
                    page_numbers=metadata.get("page_numbers"),
                    chunk_id=result["id"],
                    relevance_score=result["score"],
                    snippet=result["content"][:200] + "..."
                    if len(result["content"]) > 200
                    else result["content"],
                )
            )
        return sources

    async def query(
        self,
        query: str,
        model: Literal["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo", "gemini-pro"] = "gpt-4",
        conversation_history: list[dict[str, str]] | None = None,
    ) -> RAGResponse:
        """
        Execute RAG query and return complete response.

        Args:
            query: User query string
            model: LLM model to use
            conversation_history: Previous messages in conversation

        Returns:
            RAGResponse with content and sources
        """
        # Step 1: Hybrid search
        search_results = await self.search_service.search(
            query=query,
            top_k=self.settings.top_k_rerank,  # Use top_k_rerank since we skip reranking
        )

        # Step 2: Extract sources
        sources = self._extract_sources(search_results)

        # Step 3: Generate response
        content = await self.llm_service.generate(
            query=query,
            search_results=search_results,
            model=model,
            conversation_history=conversation_history,
        )

        return RAGResponse(content=content, sources=sources)

    async def query_stream(
        self,
        query: str,
        model: Literal["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo", "gemini-pro"] = "gpt-4",
        conversation_history: list[dict[str, str]] | None = None,
    ) -> tuple[AsyncGenerator[str, None], list[SourceMetadata]]:
        """
        Execute RAG query and return streaming response with sources.

        Args:
            query: User query string
            model: LLM model to use
            conversation_history: Previous messages in conversation

        Returns:
            Tuple of (streaming generator, source metadata list)
        """
        # Step 1: Hybrid search
        search_results = await self.search_service.search(
            query=query,
            top_k=self.settings.top_k_rerank,
        )

        # Step 2: Extract sources
        sources = self._extract_sources(search_results)

        # Step 3: Create streaming generator
        async def stream_generator() -> AsyncGenerator[str, None]:
            async for chunk in self.llm_service.generate_stream(
                query=query,
                search_results=search_results,
                model=model,
                conversation_history=conversation_history,
            ):
                yield chunk

        return stream_generator(), sources

    async def search_only(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Perform search without LLM generation.

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            List of search results
        """
        return await self.search_service.search(
            query=query,
            top_k=top_k,
        )
