"""Celery tasks for document processing."""

from uuid import UUID

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from config import get_settings
from core.document_processor_sync import SyncDocumentProcessor
from db.models import Document, Setting
from tasks.worker import celery_app
from utils.encryption import decrypt_value


def get_sync_database_url() -> str:
    """Convert async database URL to sync URL for Celery tasks."""
    settings = get_settings()
    # Convert postgresql+asyncpg:// to postgresql://
    return settings.database_url.replace("postgresql+asyncpg://", "postgresql://")


def get_sync_session() -> Session:
    """Create a sync database session for Celery tasks."""
    engine = create_engine(get_sync_database_url())
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def get_openai_api_key_sync(session: Session) -> str | None:
    """Get decrypted OpenAI API key from database (sync version)."""
    result = session.execute(
        select(Setting).where(Setting.key == "openai_api_key")
    )
    setting = result.scalar_one_or_none()
    if setting:
        try:
            return decrypt_value(setting.value)
        except ValueError:
            pass
    return None


@celery_app.task(bind=True, max_retries=3)
def process_document(self, document_id: str):
    """
    Celery task to process a document.

    Args:
        document_id: UUID string of the document to process
    """
    session = get_sync_session()

    try:
        # Get API key from database (sync)
        api_key = get_openai_api_key_sync(session)
        if not api_key:
            raise ValueError("OpenAI API key not configured")

        # Process document using sync processor
        processor = SyncDocumentProcessor(
            db_session=session,
            openai_api_key=api_key,
        )
        processor.process_document(UUID(document_id))

    except Exception as e:
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2**self.request.retries)
    finally:
        session.close()


@celery_app.task(bind=True, max_retries=3)
def process_url(self, document_id: str):
    """
    Celery task to process a URL document.

    Args:
        document_id: UUID string of the URL document to process
    """
    # URL processing uses the same logic as document processing
    return process_document(document_id)


@celery_app.task
def reprocess_all_documents():
    """
    Celery task to reprocess all documents.
    Useful for re-embedding with new models.
    """
    session = get_sync_session()

    try:
        result = session.execute(
            select(Document).where(Document.status == "completed")
        )
        documents = result.scalars().all()

        for doc in documents:
            # Queue individual processing tasks
            process_document.delay(str(doc.id))
    finally:
        session.close()
