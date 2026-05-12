import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.application import Application
from app.models.candidate import Candidate
from app.models.interview import InterviewPanelist, InterviewSchedule, ScorecardCriteria, ScorecardTemplate
from app.models.job import JobPipelineStage
from app.models.lookup import InterviewStatus, PipelineStageType
from app.models.user import User
from app.schemas.interview import (
    CriteriaOut, PanelistOut, ScheduleCreate, ScheduleOut, ScheduleUpdate,
    TemplateCreate, TemplateOut,
)
from app.services import activity_service

router = APIRouter()


async def _schedule_out(sched: InterviewSchedule, db: AsyncSession) -> ScheduleOut:
    ist = await db.get(InterviewStatus, sched.status_id)
    stage = await db.get(JobPipelineStage, sched.job_stage_id)
    stype = await db.get(PipelineStageType, stage.stage_type_id) if stage else None
    app = await db.get(Application, sched.application_id)
    candidate = await db.get(Candidate, app.candidate_id) if app else None

    panelists_out = []
    for p in sched.panelists:
        panelist_user = await db.get(User, p.user_id)
        panelists_out.append(PanelistOut(
            user_id=p.user_id,
            user_name=panelist_user.full_name if panelist_user else None,
            role_in_panel=p.role_in_panel,
            confirmed_at=p.confirmed_at,
        ))

    return ScheduleOut(
        schedule_id=sched.schedule_id,
        application_id=sched.application_id,
        candidate_name=candidate.full_name if candidate else None,
        job_stage_id=sched.job_stage_id,
        stage_name=stype.stage_name if stype else None,
        title=sched.title,
        scheduled_at=sched.scheduled_at,
        duration_mins=sched.duration_mins,
        meeting_link=sched.meeting_link,
        location=sched.location,
        status_id=sched.status_id,
        status_name=ist.status_name if ist else None,
        notes=sched.notes,
        created_by=sched.created_by,
        created_at=sched.created_at,
        updated_at=sched.updated_at,
        panelists=panelists_out,
    )


@router.post("", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    body: ScheduleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    sched = InterviewSchedule(
        application_id=body.application_id,
        job_stage_id=body.job_stage_id,
        title=body.title,
        scheduled_at=body.scheduled_at,
        duration_mins=body.duration_mins,
        meeting_link=body.meeting_link,
        location=body.location,
        notes=body.notes,
        status_id=1,  # SCHEDULED
        created_by=current_user.user_id,
    )
    db.add(sched)
    await db.flush()

    for uid in body.panelist_ids:
        db.add(InterviewPanelist(schedule_id=sched.schedule_id, user_id=uid))

    await activity_service.log_event(
        db,
        entity_type="INTERVIEW",
        entity_id=body.application_id,
        event_type="INTERVIEW_SCHEDULED",
        actor_id=current_user.user_id,
        payload={"title": body.title, "scheduled_at": body.scheduled_at.isoformat()},
    )

    await db.commit()
    await db.refresh(sched, ["panelists"])
    return await _schedule_out(sched, db)


@router.get("", response_model=list[ScheduleOut])
async def list_schedules(
    application_id: uuid.UUID | None = Query(default=None),
    upcoming: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(InterviewSchedule).options(selectinload(InterviewSchedule.panelists))
    if application_id:
        q = q.where(InterviewSchedule.application_id == application_id)
    if upcoming:
        q = q.where(InterviewSchedule.scheduled_at >= datetime.now(timezone.utc))

    # Interviewers only see interviews they're assigned to
    role_name = current_user.role.role_name if current_user.role else ""
    if role_name == "INTERVIEWER":
        panelist_sub = select(InterviewPanelist.schedule_id).where(InterviewPanelist.user_id == current_user.user_id)
        q = q.where(InterviewSchedule.schedule_id.in_(panelist_sub))

    rows = await db.execute(q.order_by(InterviewSchedule.scheduled_at.asc()))
    schedules = rows.scalars().all()
    return [await _schedule_out(s, db) for s in schedules]


@router.get("/{schedule_id}", response_model=ScheduleOut)
async def get_schedule(
    schedule_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(
        select(InterviewSchedule)
        .where(InterviewSchedule.schedule_id == schedule_id)
        .options(selectinload(InterviewSchedule.panelists))
    )
    sched = result.scalar_one_or_none()
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return await _schedule_out(sched, db)


@router.patch("/{schedule_id}", response_model=ScheduleOut)
async def update_schedule(
    schedule_id: uuid.UUID,
    body: ScheduleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    result = await db.execute(
        select(InterviewSchedule)
        .where(InterviewSchedule.schedule_id == schedule_id)
        .options(selectinload(InterviewSchedule.panelists))
    )
    sched = result.scalar_one_or_none()
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(sched, field, value)

    await db.commit()
    await db.refresh(sched, ["panelists"])
    return await _schedule_out(sched, db)


# ── Scorecard Templates ───────────────────────────────────────────────────────

@router.get("/templates/list", response_model=list[TemplateOut])
async def list_templates(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = await db.execute(
        select(ScorecardTemplate).options(selectinload(ScorecardTemplate.criteria))
    )
    templates = rows.scalars().all()
    return [TemplateOut.model_validate(t) for t in templates]


@router.post("/templates", response_model=TemplateOut, status_code=status.HTTP_201_CREATED)
async def create_template(
    body: TemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    tmpl = ScorecardTemplate(
        template_name=body.template_name,
        job_id=body.job_id,
        stage_type_id=body.stage_type_id,
        created_by=current_user.user_id,
    )
    db.add(tmpl)
    await db.flush()

    for c in body.criteria:
        db.add(ScorecardCriteria(
            template_id=tmpl.template_id,
            criteria_name=c.criteria_name,
            description=c.description,
            max_score=c.max_score,
            sequence_order=c.sequence_order,
        ))

    await db.commit()
    await db.refresh(tmpl, ["criteria"])
    return TemplateOut.model_validate(tmpl)
