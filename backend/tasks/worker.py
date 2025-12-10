"""Celery worker configuration."""

from celery import Celery

from config import get_settings

settings = get_settings()

celery_app = Celery(
    "rag-chatbot",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["tasks.document_tasks"],
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Seoul",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10 minutes max
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)
