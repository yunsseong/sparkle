"""Hybrid search service combining vector and BM25 search."""

import asyncio
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from core.rag.embeddings import EmbeddingService
from integrations.qdrant_client import QdrantService, get_qdrant_service
from utils.rrf import SearchResult, reciprocal_rank_fusion


class HybridSearchService:
    """Service for hybrid search combining vector similarity and BM25."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        db_session: AsyncSession,
        qdrant_service: QdrantService | None = None,
    ):
        """
        Initialize hybrid search service.

        Args:
            embedding_service: Service for generating embeddings
            db_session: Database session for BM25 search
            qdrant_service: Qdrant client (uses default if not provided)
        """
        self.embedding_service = embedding_service
        self.db = db_session
        self.qdrant = qdrant_service or get_qdrant_service()
        self.settings = get_settings()

    async def _vector_search(
        self,
        query_embedding: list[float],
        limit: int = 20,
    ) -> list[SearchResult]:
        """
        Perform vector similarity search using Qdrant.

        Args:
            query_embedding: Query embedding vector
            limit: Maximum results to return

        Returns:
            List of search results
        """
        results = await self.qdrant.search(
            query_vector=query_embedding,
            limit=limit,
        )

        return [
            SearchResult(
                id=r["id"],
                content=r["content"],
                score=r["score"],
                metadata=r["metadata"],
            )
            for r in results
        ]

    async def _bm25_search(
        self,
        query: str,
        limit: int = 20,
    ) -> list[SearchResult]:
        """
        Perform BM25 full-text search using PostgreSQL.

        Args:
            query: Search query string
            limit: Maximum results to return

        Returns:
            List of search results
        """
        # Use plainto_tsquery for simple query parsing
        # Using 'simple' configuration for multi-language support
        sql = text("""
            SELECT
                id::text,
                content,
                ts_rank(search_vector, plainto_tsquery('simple', :query)) as rank,
                chunk_metadata as metadata
            FROM chunks
            WHERE search_vector @@ plainto_tsquery('simple', :query)
            ORDER BY rank DESC
            LIMIT :limit
        """)

        result = await self.db.execute(sql, {"query": query, "limit": limit})
        rows = result.fetchall()

        return [
            SearchResult(
                id=str(row.id),
                content=row.content,
                score=float(row.rank),
                metadata=row.metadata or {},
            )
            for row in rows
        ]

    async def search(
        self,
        query: str,
        top_k: int | None = None,
        rrf_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Perform hybrid search with RRF fusion.

        Args:
            query: Search query string
            top_k: Number of results to return after fusion
            rrf_k: RRF constant (default: 60)

        Returns:
            List of search results with content and metadata
        """
        top_k = top_k or self.settings.top_k_retrieval
        rrf_k = rrf_k or self.settings.rrf_k

        # Generate query embedding
        query_embedding = await self.embedding_service.create_embedding(query)

        # Run both searches in parallel
        vector_results, bm25_results = await asyncio.gather(
            self._vector_search(query_embedding, limit=top_k * 2),
            self._bm25_search(query, limit=top_k * 2),
        )

        # Apply RRF fusion
        fused_results = reciprocal_rank_fusion(
            [vector_results, bm25_results],
            k=rrf_k,
        )

        # Return top_k results
        return [
            {
                "id": r.id,
                "content": r.content,
                "score": r.score,
                "metadata": r.metadata,
            }
            for r in fused_results[:top_k]
        ]

    async def vector_only_search(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Perform vector-only search (fallback if BM25 fails).

        Args:
            query: Search query string
            top_k: Number of results to return

        Returns:
            List of search results
        """
        top_k = top_k or self.settings.top_k_retrieval
        query_embedding = await self.embedding_service.create_embedding(query)
        results = await self._vector_search(query_embedding, limit=top_k)

        return [
            {
                "id": r.id,
                "content": r.content,
                "score": r.score,
                "metadata": r.metadata,
            }
            for r in results
        ]
