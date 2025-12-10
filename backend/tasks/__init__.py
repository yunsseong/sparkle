"""Celery tasks module."""

from tasks.worker import celery_app
from tasks.document_tasks import process_document, process_url

__all__ = ["celery_app", "process_document", "process_url"]
