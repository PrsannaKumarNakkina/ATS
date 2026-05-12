from app.tasks.celery_app import celery_app


@celery_app.task(queue="exams")
def expire_stale_attempts():
    """Mark exam attempts whose expires_at has passed and status is still PENDING/IN_PROGRESS."""
    from datetime import datetime, timezone
    from sqlalchemy import select, update
    from app.core.database import SyncSessionLocal
    from app.models.exam import ExamAttempt

    now = datetime.now(timezone.utc)
    with SyncSessionLocal() as db:
        # status_id 4 = EXPIRED; 1=PENDING, 2=IN_PROGRESS
        stale = db.execute(
            select(ExamAttempt).where(
                ExamAttempt.expires_at < now,
                ExamAttempt.status_id.in_([1, 2]),
            )
        ).scalars().all()

        for attempt in stale:
            attempt.status_id = 4  # EXPIRED

        db.commit()
    return {"expired": len(stale)}
