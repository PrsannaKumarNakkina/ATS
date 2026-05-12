from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "ats",
    broker=settings.redis_url,
    backend=settings.redis_url.replace("/0", "/1"),
    include=[
        "app.tasks.email_tasks",
        "app.tasks.exam_tasks",
        "app.tasks.sla_tasks",
        "app.tasks.document_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.tasks.email_tasks.*": {"queue": "email"},
        "app.tasks.exam_tasks.*": {"queue": "exams"},
        "app.tasks.sla_tasks.*": {"queue": "sla"},
        "app.tasks.document_tasks.*": {"queue": "documents"},
    },
    beat_schedule={
        "poll-imap-inbox": {
            "task": "app.tasks.email_tasks.poll_imap_inbox",
            "schedule": crontab(minute="*/5"),
        },
        "expire-stale-exam-attempts": {
            "task": "app.tasks.exam_tasks.expire_stale_attempts",
            "schedule": crontab(minute="*/15"),
        },
        "detect-sla-breaches": {
            "task": "app.tasks.sla_tasks.detect_breaches",
            "schedule": crontab(minute=0),  # every hour
        },
    },
)
