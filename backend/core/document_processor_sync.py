"""Synchronous document processing service for Celery tasks."""

from typing import Any
from uuid import UUID

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from config import get_settings
from db.models import Chunk, Document
from integrations.openai_client import OpenAIService
from integrations.qdrant_client import QdrantService, get_qdrant_service
from integrations.redis_client import SyncRedisService, get_sync_redis_service
from utils.loaders import extract_metadata, load_document_sync


class SyncDocumentProcessor:
    """Synchronous service for processing documents into searchable chunks."""

    def __init__(
        self,
        db_session: Session,
        openai_api_key: str | None = None,
        qdrant_service: QdrantService | None = None,
        redis_service: SyncRedisService | None = None,
    ):
        """
        Initialize document processor.

        Args:
            db_session: Synchronous database session
            openai_api_key: OpenAI API key for embeddings
            qdrant_service: Qdrant client
            redis_service: Redis service for progress tracking
        """
        self.db = db_session
        self.settings = get_settings()
        self.openai_service = OpenAIService(api_key=openai_api_key)
        self.qdrant = qdrant_service or get_qdrant_service()
        self.redis = redis_service or get_sync_redis_service()

        # Text splitter for chunking
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )

    def _update_progress(
        self,
        document_id: UUID,
        progress: int,
        stage: str,
        message: str = "",
    ) -> None:
        """Update processing progress in Redis."""
        self.redis.set_document_progress(
            str(document_id),
            progress,
            stage,
            message,
        )

    def _rollback_document(self, document_id: UUID) -> None:
        """
        Rollback partial data when processing fails.

        Cleans up:
        - PostgreSQL chunks
        - Qdrant vectors
        """
        import asyncio

        try:
            # 1. Delete chunks from PostgreSQL
            from db.models import Chunk
            self.db.query(Chunk).filter(Chunk.document_id == document_id).delete()
            self.db.commit()

            # 2. Delete vectors from Qdrant
            def run_qdrant_delete():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(
                        self.qdrant.delete_by_document_id(str(document_id))
                    )
                finally:
                    loop.close()

            run_qdrant_delete()

        except Exception as rollback_error:
            # 롤백 실패 시 로그만 남기고 계속 진행
            print(f"Rollback failed for document {document_id}: {rollback_error}")

    def process_document(self, document_id: UUID) -> None:
        """
        Process a document: load, chunk, embed, and store.

        Args:
            document_id: UUID of the document to process
        """
        import asyncio

        # Get document from database
        result = self.db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()

        if not document:
            raise ValueError(f"Document not found: {document_id}")

        # Store document info before processing (avoid lazy loading issues)
        doc_file_type = document.file_type
        doc_filename = document.filename
        doc_original_name = document.original_name

        try:
            # Update status to processing
            self._update_progress(document_id, 0, "starting", "처리 시작...")
            self.db.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status="processing")
            )
            self.db.commit()

            # Determine file path
            if doc_file_type == "url":
                file_path = doc_filename  # URL is stored in filename
            else:
                file_path = f"{self.settings.upload_dir}/{doc_filename}"

            # Load document (sync version)
            self._update_progress(document_id, 5, "loading", "문서 로딩 중...")
            docs = load_document_sync(file_path, doc_file_type)
            self._update_progress(document_id, 15, "loading", f"{len(docs)}개 페이지 로드 완료")

            # Chunk documents
            self._update_progress(document_id, 20, "chunking", "문서 분할 중...")
            chunks_data = []
            for doc in docs:
                text_chunks = self.text_splitter.split_text(doc.page_content)
                metadata = extract_metadata(doc, doc_original_name)

                for chunk_text in text_chunks:
                    chunks_data.append({
                        "content": chunk_text,
                        "metadata": metadata,
                    })

            if not chunks_data:
                raise ValueError("No content extracted from document")

            self._update_progress(document_id, 30, "chunking", f"{len(chunks_data)}개 청크 생성 완료")

            # Generate embeddings in batches (run async in new event loop)
            total_chunks = len(chunks_data)
            batch_size = 100

            def run_embeddings():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    all_embeddings = []
                    total_batches = (total_chunks + batch_size - 1) // batch_size
                    for batch_idx, i in enumerate(range(0, total_chunks, batch_size)):
                        batch_texts = [c["content"] for c in chunks_data[i : i + batch_size]]
                        batch_embeddings = loop.run_until_complete(
                            self.openai_service.create_embeddings(batch_texts)
                        )
                        all_embeddings.extend(batch_embeddings)
                        # Progress: 30-70% for embeddings
                        embed_progress = 30 + int((batch_idx + 1) / total_batches * 40)
                        self._update_progress(
                            document_id,
                            embed_progress,
                            "embedding",
                            f"임베딩 생성 중... ({len(all_embeddings)}/{total_chunks})"
                        )
                    return all_embeddings
                finally:
                    loop.close()

            self._update_progress(document_id, 30, "embedding", "임베딩 생성 시작...")
            all_embeddings = run_embeddings()

            # Store chunks in PostgreSQL
            self._update_progress(document_id, 75, "storing", "데이터베이스 저장 중...")
            chunk_ids = []
            for i, (chunk_data, embedding) in enumerate(zip(chunks_data, all_embeddings)):
                chunk = Chunk(
                    document_id=document_id,
                    content=chunk_data["content"],
                    chunk_metadata=chunk_data["metadata"],
                    embedding=embedding,
                )
                self.db.add(chunk)
                self.db.flush()
                chunk_ids.append(str(chunk.id))
                # Update progress every 50 chunks
                if i % 50 == 0:
                    store_progress = 75 + int((i / total_chunks) * 10)
                    self._update_progress(
                        document_id,
                        store_progress,
                        "storing",
                        f"PostgreSQL 저장 중... ({i}/{total_chunks})"
                    )

            # Store in Qdrant (run async in new event loop)
            self._update_progress(document_id, 90, "indexing", "벡터 인덱싱 중...")

            def run_qdrant_upsert():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    payloads = [
                        {
                            "content": chunk_data["content"],
                            "document_id": str(document_id),
                            **chunk_data["metadata"],
                        }
                        for chunk_data in chunks_data
                    ]
                    loop.run_until_complete(
                        self.qdrant.upsert_vectors(
                            vectors=all_embeddings,
                            payloads=payloads,
                            ids=chunk_ids,
                        )
                    )
                finally:
                    loop.close()

            run_qdrant_upsert()

            # Update document status
            self._update_progress(document_id, 100, "completed", "처리 완료!")
            self.db.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status="completed", chunk_count=len(chunks_data))
            )
            self.db.commit()

        except Exception as e:
            # Rollback partial data
            self._update_progress(document_id, 0, "rolling_back", "오류 발생, 롤백 중...")
            self._rollback_document(document_id)

            # Update status to failed
            self._update_progress(document_id, 0, "failed", str(e))
            self.db.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status="failed", error_message=str(e))
            )
            self.db.commit()
            raise
