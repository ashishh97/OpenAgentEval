from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "openagenteval",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    worker_concurrency=settings.EVALUATION_CONCURRENCY,
    task_soft_time_limit=settings.EVALUATION_TIMEOUT_SECONDS,
    task_time_limit=settings.EVALUATION_TIMEOUT_SECONDS + 30,
    broker_connection_retry_on_startup=True,
)
