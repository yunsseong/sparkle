"""Qdrant vector database client wrapper."""

import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.exceptions import UnexpectedResponse

from config import get_settings


class QdrantService:
    """Service for interacting with Qdrant vector database."""

    def __init__(self):
        """Initialize Qdrant client."""
        settings = get_settings()
        self.client = QdrantClient(
            url=settings.qdrant_url,
            timeout=60,  # 60초 timeout (대용량 문서 처리용)
        )
        self.collection_name = settings.qdrant_collection_name
        self.vector_size = settings.embedding_dimension
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        """Ensure the collection exists with proper configuration."""
        try:
            self.client.get_collection(self.collection_name)
        except UnexpectedResponse:
            # Collection doesn't exist, create it
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.vector_size,
                    distance=models.Distance.COSINE,
                ),
            )
            # Create payload index for document_id
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name="document_id",
                field_schema=models.PayloadSchemaType.KEYWORD,
            )

    async def upsert_vectors(
        self,
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
        ids: list[str] | None = None,
        batch_size: int = 100,
    ) -> None:
        """
        Upsert vectors with payloads to Qdrant in batches.

        Args:
            vectors: List of embedding vectors
            payloads: List of payload dictionaries
            ids: Optional list of IDs (generated if not provided)
            batch_size: Number of vectors per batch (default: 100)
        """
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in vectors]

        # 배치 단위로 처리하여 timeout 방지
        for i in range(0, len(vectors), batch_size):
            batch_ids = ids[i:i + batch_size]
            batch_vectors = vectors[i:i + batch_size]
            batch_payloads = payloads[i:i + batch_size]

            points = [
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
                for point_id, vector, payload in zip(batch_ids, batch_vectors, batch_payloads)
            ]

            self.client.upsert(
                collection_name=self.collection_name,
                points=points,
            )

    async def search(
        self,
        query_vector: list[float],
        limit: int = 20,
        score_threshold: float | None = None,
        filter_conditions: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for similar vectors.

        Args:
            query_vector: Query embedding vector
            limit: Maximum number of results
            score_threshold: Minimum score threshold
            filter_conditions: Optional filter conditions

        Returns:
            List of search results with id, score, and payload
        """
        query_filter = None
        if filter_conditions:
            must_conditions = []
            for key, value in filter_conditions.items():
                must_conditions.append(
                    models.FieldCondition(
                        key=key,
                        match=models.MatchValue(value=value),
                    )
                )
            query_filter = models.Filter(must=must_conditions)

        # Use query_points for newer qdrant-client versions
        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            query_filter=query_filter,
            with_payload=True,
        )

        return [
            {
                "id": str(point.id),
                "score": point.score,
                "content": point.payload.get("content", "") if point.payload else "",
                "metadata": {
                    k: v for k, v in point.payload.items() if k != "content"
                } if point.payload else {},
            }
            for point in results.points
        ]

    async def delete_by_document_id(self, document_id: str) -> None:
        """
        Delete all vectors associated with a document.

        Args:
            document_id: The document ID to delete vectors for
        """
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id),
                        )
                    ]
                )
            ),
            wait=True,  # 삭제 완료까지 대기
        )

    async def get_collection_info(self) -> dict[str, Any]:
        """Get collection statistics."""
        info = self.client.get_collection(self.collection_name)
        return {
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "status": info.status,
        }


# Singleton instance
_qdrant_service: QdrantService | None = None


def get_qdrant_service() -> QdrantService:
    """Get or create the Qdrant service singleton."""
    global _qdrant_service
    if _qdrant_service is None:
        _qdrant_service = QdrantService()
    return _qdrant_service
