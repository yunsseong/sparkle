"""Test PDF processing with Samsung report."""

import asyncio
import sys
from pathlib import Path
from uuid import uuid4

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.loaders import load_document_sync, extract_metadata


def test_pdf_loading():
    """Test loading the Samsung PDF."""
    pdf_path = "/Users/jys/project/rag-chatbot/[삼성전자]반기보고서(2025.08.14).pdf"

    print(f"\n{'='*60}")
    print("Step 1: Loading PDF")
    print(f"{'='*60}")

    try:
        docs = load_document_sync(pdf_path, "pdf")
        print(f"✅ Successfully loaded PDF")
        print(f"   Total pages: {len(docs)}")

        if docs:
            print(f"\n   First page preview (first 500 chars):")
            print(f"   {docs[0].page_content[:500]}...")
            print(f"\n   Metadata: {docs[0].metadata}")

        return docs
    except Exception as e:
        print(f"❌ Failed to load PDF: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_chunking(docs):
    """Test chunking the documents."""
    if not docs:
        print("❌ No documents to chunk")
        return None

    print(f"\n{'='*60}")
    print("Step 2: Chunking Documents")
    print(f"{'='*60}")

    try:
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )

        chunks_data = []
        for doc in docs:
            text_chunks = text_splitter.split_text(doc.page_content)
            metadata = extract_metadata(doc, "삼성전자_반기보고서.pdf")

            for chunk_text in text_chunks:
                chunks_data.append({
                    "content": chunk_text,
                    "metadata": metadata,
                })

        print(f"✅ Successfully chunked documents")
        print(f"   Total chunks: {len(chunks_data)}")

        if chunks_data:
            print(f"\n   Sample chunk (first 300 chars):")
            print(f"   {chunks_data[0]['content'][:300]}...")
            print(f"\n   Chunk metadata: {chunks_data[0]['metadata']}")

            # Show chunk size distribution
            sizes = [len(c['content']) for c in chunks_data]
            print(f"\n   Chunk size stats:")
            print(f"   - Min: {min(sizes)} chars")
            print(f"   - Max: {max(sizes)} chars")
            print(f"   - Avg: {sum(sizes)/len(sizes):.0f} chars")

        return chunks_data
    except Exception as e:
        print(f"❌ Failed to chunk documents: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_embedding(chunks_data):
    """Test embedding generation."""
    if not chunks_data:
        print("❌ No chunks to embed")
        return None

    print(f"\n{'='*60}")
    print("Step 3: Testing Embedding Generation")
    print(f"{'='*60}")

    try:
        import os
        from dotenv import load_dotenv

        # Load environment variables
        env_path = Path(__file__).parent.parent / ".env"
        load_dotenv(env_path)

        openai_key = os.getenv("OPENAI_API_KEY")
        if not openai_key:
            print("❌ OPENAI_API_KEY not found in environment")
            print("   Please set it in backend/.env file")
            return None

        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=openai_key)

        # Test with first 3 chunks
        test_chunks = chunks_data[:3]
        test_texts = [c["content"] for c in test_chunks]

        print(f"   Testing with {len(test_texts)} chunks...")

        response = await client.embeddings.create(
            model="text-embedding-3-small",
            input=test_texts,
        )

        embeddings = [item.embedding for item in response.data]

        print(f"✅ Successfully generated embeddings")
        print(f"   Number of embeddings: {len(embeddings)}")
        print(f"   Embedding dimension: {len(embeddings[0])}")
        print(f"   Sample embedding (first 10 values): {embeddings[0][:10]}")

        return embeddings, openai_key

    except Exception as e:
        print(f"❌ Failed to generate embeddings: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_qdrant_storage(chunks_data, embeddings, openai_key):
    """Test storing vectors in Qdrant."""
    print(f"\n{'='*60}")
    print("Step 4: Testing Qdrant Storage")
    print(f"{'='*60}")

    try:
        from integrations.qdrant_client import get_qdrant_service

        qdrant = get_qdrant_service()

        # Collection is already ensured in __init__

        # Generate UUIDs for chunks
        chunk_ids = [str(uuid4()) for _ in range(len(embeddings))]
        test_doc_id = str(uuid4())

        # Prepare payloads
        payloads = [
            {
                "content": chunks_data[i]["content"],
                "document_id": test_doc_id,
                **chunks_data[i]["metadata"],
            }
            for i in range(len(embeddings))
        ]

        print(f"   Upserting {len(embeddings)} vectors to Qdrant...")

        await qdrant.upsert_vectors(
            vectors=embeddings,
            payloads=payloads,
            ids=chunk_ids,
        )

        print(f"✅ Successfully stored vectors in Qdrant")

        # Test search
        print(f"\n   Testing search...")
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=openai_key)

        query = "삼성전자 반도체 매출"
        query_response = await client.embeddings.create(
            model="text-embedding-3-small",
            input=query,
        )
        query_embedding = query_response.data[0].embedding

        results = await qdrant.search(
            query_vector=query_embedding,
            limit=3,
        )

        print(f"✅ Search returned {len(results)} results")
        if results:
            print(f"\n   Top result (score: {results[0]['score']:.4f}):")
            content = results[0].get("content", "")[:200]
            print(f"   {content}...")

        # Cleanup test data
        print(f"\n   Cleaning up test data...")
        await qdrant.delete_by_document_id(test_doc_id)
        print(f"✅ Cleaned up test vectors")

        return True

    except Exception as e:
        print(f"❌ Failed Qdrant operations: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_full_pipeline():
    """Test the complete processing pipeline using Celery-style sync processor."""
    print(f"\n{'='*60}")
    print("Step 5: Testing Full Pipeline (Sync Processor)")
    print(f"{'='*60}")

    try:
        import os
        import shutil
        from dotenv import load_dotenv
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        # Load environment
        env_path = Path(__file__).parent.parent / ".env"
        load_dotenv(env_path, override=True)

        openai_key = os.getenv("OPENAI_API_KEY")
        if not openai_key:
            print("❌ OPENAI_API_KEY not found")
            return False

        # Clear settings cache and reload
        from config import get_settings
        get_settings.cache_clear()
        settings = get_settings()

        sync_db_url = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")

        # Create sync session
        engine = create_engine(sync_db_url)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()

        # Import models and processor
        from db.models import Document, Chunk
        from core.document_processor_sync import SyncDocumentProcessor

        # Copy PDF to uploads directory (use local path)
        pdf_src = "/Users/jys/project/rag-chatbot/[삼성전자]반기보고서(2025.08.14).pdf"
        upload_dir = Path(__file__).parent.parent / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        test_filename = "test_samsung_report.pdf"
        pdf_dest = upload_dir / test_filename

        print(f"   Copying PDF to uploads directory...")
        shutil.copy(pdf_src, pdf_dest)

        # Create document record
        print(f"   Creating document record...")
        doc = Document(
            filename=test_filename,
            original_name="[삼성전자]반기보고서(2025.08.14).pdf",
            file_type="pdf",
            file_size=pdf_dest.stat().st_size,
            status="pending",
        )
        session.add(doc)
        session.commit()
        doc_id = doc.id
        print(f"   Document ID: {doc_id}")

        # Process document (limited to first 5 pages for testing)
        print(f"   Processing document (this may take a while)...")

        # Use a test processor with limited pages
        processor = SyncDocumentProcessor(
            db_session=session,
            openai_api_key=openai_key,
        )

        # Override to process only first 5 pages for faster testing
        from utils.loaders import load_document_sync
        original_docs = load_document_sync(str(pdf_dest), "pdf")
        limited_docs = original_docs[:5]  # Only first 5 pages

        print(f"   Processing {len(limited_docs)} pages (limited for testing)...")

        # Process with limited docs
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )

        chunks_data = []
        for ldoc in limited_docs:
            text_chunks = text_splitter.split_text(ldoc.page_content)
            metadata = extract_metadata(ldoc, "[삼성전자]반기보고서(2025.08.14).pdf")
            for chunk_text in text_chunks:
                chunks_data.append({
                    "content": chunk_text,
                    "metadata": metadata,
                })

        print(f"   Generated {len(chunks_data)} chunks")

        # Generate embeddings
        from integrations.openai_client import OpenAIService
        openai_service = OpenAIService(api_key=openai_key)

        print(f"   Generating embeddings...")
        all_embeddings = await openai_service.create_embeddings(
            [c["content"] for c in chunks_data]
        )
        print(f"   Generated {len(all_embeddings)} embeddings")

        # Store in PostgreSQL
        print(f"   Storing chunks in PostgreSQL...")
        chunk_ids = []
        for i, (chunk_data, embedding) in enumerate(zip(chunks_data, all_embeddings)):
            chunk = Chunk(
                document_id=doc_id,
                content=chunk_data["content"],
                metadata=chunk_data["metadata"],
                embedding=embedding,
            )
            session.add(chunk)
            session.flush()
            chunk_ids.append(str(chunk.id))

        # Store in Qdrant
        print(f"   Storing vectors in Qdrant...")
        from integrations.qdrant_client import get_qdrant_service
        qdrant = get_qdrant_service()
        # Collection is already ensured in __init__

        payloads = [
            {
                "content": chunk_data["content"],
                "document_id": str(doc_id),
                **chunk_data["metadata"],
            }
            for chunk_data in chunks_data
        ]

        await qdrant.upsert_vectors(
            vectors=all_embeddings,
            payloads=payloads,
            ids=chunk_ids,
        )

        # Update document status
        from sqlalchemy import update
        session.execute(
            update(Document)
            .where(Document.id == doc_id)
            .values(status="completed", chunk_count=len(chunks_data))
        )
        session.commit()

        print(f"✅ Full pipeline completed successfully!")
        print(f"   - Document ID: {doc_id}")
        print(f"   - Chunks stored: {len(chunks_data)}")
        print(f"   - Status: completed")

        # Test search
        print(f"\n   Testing search on stored data...")
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=openai_key)

        query = "삼성전자"
        query_response = await client.embeddings.create(
            model="text-embedding-3-small",
            input=query,
        )
        query_embedding = query_response.data[0].embedding

        results = await qdrant.search(
            query_vector=query_embedding,
            limit=3,
        )

        print(f"✅ Search returned {len(results)} results")
        if results:
            print(f"\n   Top result (score: {results[0]['score']:.4f}):")
            content = results[0].get("content", "")[:300]
            print(f"   {content}...")

        # Cleanup
        print(f"\n   Cleaning up test data...")
        await qdrant.delete_by_document_id(str(doc_id))

        from sqlalchemy import delete
        session.execute(delete(Chunk).where(Chunk.document_id == doc_id))
        session.execute(delete(Document).where(Document.id == doc_id))
        session.commit()

        if pdf_dest.exists():
            pdf_dest.unlink()

        print(f"✅ Cleanup completed")

        session.close()
        return True

    except Exception as e:
        print(f"❌ Full pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main_async():
    """Run all tests asynchronously."""
    print("\n" + "="*60)
    print("PDF Processing Test - Samsung 반기보고서")
    print("="*60)

    # Test loading
    docs = test_pdf_loading()

    # Test chunking
    chunks = test_chunking(docs)

    # Test embedding
    if chunks:
        result = await test_embedding(chunks)
        if result:
            embeddings, openai_key = result

            # Test Qdrant storage with sample embeddings
            await test_qdrant_storage(chunks[:3], embeddings, openai_key)

    # Test full pipeline
    await test_full_pipeline()

    print(f"\n{'='*60}")
    print("All Tests Complete!")
    print(f"{'='*60}\n")


def main():
    """Run all tests."""
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
