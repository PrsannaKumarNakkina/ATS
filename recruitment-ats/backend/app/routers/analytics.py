from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.application import Application
from app.models.candidate import Candidate
from app.models.interview import InterviewSchedule
from app.models.job import Job
from app.models.offer import Offer
from app.models.user import User

router = APIRouter()


@router.get("/summary")
async def get_summary(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import extract

    now = datetime.now(timezone.utc)
    week_out = now + timedelta(days=7)

    open_jobs_r = await db.execute(
        select(func.count()).where(Job.status == "OPEN", Job.deleted_at.is_(None))
    )
    open_jobs = open_jobs_r.scalar() or 0

    total_candidates_r = await db.execute(select(func.count()).select_from(Candidate))
    total_candidates = total_candidates_r.scalar() or 0

    active_apps_r = await db.execute(select(func.count()).where(Application.status_id == 1))
    active_apps = active_apps_r.scalar() or 0

    upcoming_r = await db.execute(
        select(func.count()).where(
            InterviewSchedule.scheduled_at >= now,
            InterviewSchedule.scheduled_at <= week_out,
            InterviewSchedule.status_id == 1,
        )
    )
    upcoming_interviews = upcoming_r.scalar() or 0

    pending_offers_r = await db.execute(select(func.count()).where(Offer.status_id == 2))
    pending_offers = pending_offers_r.scalar() or 0

    apps_by_status_r = await db.execute(
        select(Application.status_id, func.count()).group_by(Application.status_id)
    )
    apps_by_status = [{"status_id": row[0], "count": row[1]} for row in apps_by_status_r.all()]

    top_jobs_r = await db.execute(
        select(Application.job_id, func.count().label("cnt"))
        .where(Application.status_id == 1)
        .group_by(Application.job_id)
        .order_by(func.count().desc())
        .limit(10)
    )
    top_jobs = []
    for row in top_jobs_r.all():
        job = await db.get(Job, row[0])
        top_jobs.append({"job_id": str(row[0]), "title": job.title if job else "—", "count": row[1]})

    trend_r = await db.execute(
        select(
            extract("year", Application.applied_at).label("year"),
            extract("month", Application.applied_at).label("month"),
            func.count().label("cnt"),
        )
        .where(Application.applied_at >= now - timedelta(days=180))
        .group_by("year", "month")
        .order_by("year", "month")
    )
    trend = [{"year": int(r[0]), "month": int(r[1]), "count": r[2]} for r in trend_r.all()]

    return {
        "open_jobs": open_jobs,
        "total_candidates": total_candidates,
        "active_applications": active_apps,
        "upcoming_interviews": upcoming_interviews,
        "pending_offers": pending_offers,
        "applications_by_status": apps_by_status,
        "top_jobs_by_applications": top_jobs,
        "application_trend": trend,
    }
