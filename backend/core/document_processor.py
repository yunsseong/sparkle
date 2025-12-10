"""Document processing service for chunking and embedding."""

from typing import Any
from uuid import UUID

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from db.models import Chunk, Document
from integrations.openai_client import OpenAIService
from integrations.qdrant_client import QdrantService, get_qdrant_service
from utils.loaders import extract_metadata, load_document


class DocumentProcessor:
    """Service for processing documents into searchable chunks."""

    def __init__(
        self,
        db_session: AsyncSession,
        openai_api_key: str | None = None,
        qdrant_service: QdrantService | None = None,
    ):
        """
        Initialize document processor.

        Args:
            db_session: Database session
            openai_api_key: OpenAI API key for embeddings
            qdrant_service: Qdrant client
        """
        self.db = db_session
        self.settings = get_settings()
        self.openai_service = OpenAIService(api_key=openai_api_key)
        self.qdrant = qdrant_service or get_qdrant_service()

        # Text splitter for chunking
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )

    async def process_document(self, document_id: UUID) -> None:
        """
        Process a document: load, chunk, embed, and store.

        Args:
            document_id: UUID of the document to process
        """
        # Get document from database
        result = await self.db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()

        if not document:
            raise ValueError(f"Document not found: {document_id}")

        try:
            # Update status to processing
            document.status = "processing"
            await self.db.commit()

            # Determine file path
            if document.file_type == "url":
                file_path = document.filename  # URL is stored in filename
            else:
                file_path = f"{self.settings.upload_dir}/{document.filename}"

            # Load document
            docs = await load_document(file_path, document.file_type)

            # Chunk documents
            chunks_data = []
            for doc in docs:
                text_chunks = self.text_splitter.split_text(doc.page_content)
                metadata = extract_metadata(doc, document.original_name)

                for chunk_text in text_chunks:
                    chunks_data.append({
                        "content": chunk_text,
                        "metadata": metadata,
                    })

            if not chunks_data:
                raise ValueError("No content extracted from document")

            # Generate embeddings in batches
            batch_size = 100
            all_embeddings = []
            for i in range(0, len(chunks_data), batch_size):
                batch_texts = [c["content"] for c in chunks_data[i : i + batch_size]]
                batch_embeddings = await self.openai_service.create_embeddings(batch_texts)
                all_embeddings.extend(batch_embeddings)

            # Store chunks in PostgreSQL
            chunk_ids = []
            for i, (chunk_data, embedding) in enumerate(zip(chunks_data, all_embeddings)):
                chunk = Chunk(
                    document_id=document_id,
                    content=chunk_data["content"],
                    metadata=chunk_data["metadata"],
                    embedding=embedding,
                )
                self.db.add(chunk)
                await self.db.flush()
                chunk_ids.append(str(chunk.id))

            # Store in Qdrant
            payloads = [
                {
                    "content": chunk_data["content"],
                    "document_id": str(document_id),
                    **chunk_data["metadata"],
                }
                for chunk_data in chunks_data
            ]

            await self.qdrant.upsert_vectors(
                vectors=all_embeddings,
                payloads=payloads,
                ids=chunk_ids,
            )

            # Update document status
            document.status = "completed"
            document.chunk_count = len(chunks_data)
            await self.db.commit()

        except Exception as e:
            # Update status to failed
            document.status = "failed"
            document.error_message = str(e)
            await self.db.commit()
            raise

    async def delete_document_chunks(self, document_id: UUID) -> None:
        """
        Delete all chunks for a document.

        Args:
            document_id: UUID of the document
        """
        # Delete from Qdrant
        await self.qdrant.delete_by_document_id(str(document_id))

        # Chunks are deleted via CASCADE in PostgreSQL
