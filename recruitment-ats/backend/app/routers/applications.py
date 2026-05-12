import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.application import Application, ApplicationStageHistory
from app.models.candidate import Candidate
from app.models.job import Job, JobPipelineStage
from app.models.lookup import ApplicationStatus, PipelineStageType
from app.models.user import User
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationReject, KanbanBoard, KanbanColumn, StageAdvance, StageHistoryOut
from app.services import activity_service

router = APIRouter()


async def _app_out(app: Application, db: AsyncSession) -> ApplicationOut:
    candidate = await db.get(Candidate, app.candidate_id)
    job = await db.get(Job, app.job_id)
    app_status = await db.get(ApplicationStatus, app.status_id)

    current_stage_name = None
    if app.current_stage_id:
        stage = await db.get(JobPipelineStage, app.current_stage_id)
        if stage:
            stype = await db.get(PipelineStageType, stage.stage_type_id)
            current_stage_name = stype.stage_name if stype else None

    return ApplicationOut(
        application_id=app.application_id,
        candidate_id=app.candidate_id,
        candidate_name=candidate.full_name if candidate else None,
        candidate_email=candidate.email if candidate else None,
        job_id=app.job_id,
        job_title=job.title if job else None,
        current_stage_id=app.current_stage_id,
        current_stage_name=current_stage_name,
        status_id=app.status_id,
        status_name=app_status.status_name if app_status else None,
        rejection_reason_id=app.rejection_reason_id,
        rejection_notes=app.rejection_notes,
        applied_at=app.applied_at,
        created_at=app.created_at,
        updated_at=app.updated_at,
    )


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def create_application(
    body: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    # verify candidate and job exist
    candidate = await db.get(Candidate, body.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    result = await db.execute(select(Job).where(Job.job_id == body.job_id, Job.deleted_at.is_(None)))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # check duplicate
    dup = await db.execute(
        select(Application).where(
            Application.candidate_id == body.candidate_id,
            Application.job_id == body.job_id,
        )
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Candidate already applied to this job")

    # get first pipeline stage
    first_stage_r = await db.execute(
        select(JobPipelineStage)
        .where(JobPipelineStage.job_id == body.job_id, JobPipelineStage.is_active.is_(True))
        .order_by(JobPipelineStage.sequence_order)
        .limit(1)
    )
    first_stage = first_stage_r.scalar_one_or_none()

    app = Application(
        candidate_id=body.candidate_id,
        job_id=body.job_id,
        current_stage_id=first_stage.job_stage_id if first_stage else None,
        status_id=1,  # ACTIVE
        created_by=current_user.user_id,
    )
    db.add(app)
    await db.flush()

    if first_stage:
        db.add(ApplicationStageHistory(
            application_id=app.application_id,
            job_stage_id=first_stage.job_stage_id,
            status="IN_PROGRESS",
            moved_by=current_user.user_id,
        ))

    await activity_service.log_event(
        db,
        entity_type="APPLICATION",
        entity_id=app.application_id,
        event_type="APPLICATION_CREATED",
        actor_id=current_user.user_id,
        payload={"candidate": candidate.full_name, "job": job.title},
    )

    await db.commit()
    await db.refresh(app)
    return await _app_out(app, db)


@router.get("/kanban/{job_id}", response_model=KanbanBoard)
async def get_kanban_board(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Job)
        .where(Job.job_id == job_id, Job.deleted_at.is_(None))
        .options(selectinload(Job.pipeline_stages))
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    stages = sorted(job.pipeline_stages, key=lambda s: s.sequence_order)

    apps_r = await db.execute(
        select(Application).where(Application.job_id == job_id, Application.status_id == 1)
    )
    apps = apps_r.scalars().all()

    columns = []
    for stage in stages:
        stype = await db.get(PipelineStageType, stage.stage_type_id)
        stage_apps = [a for a in apps if a.current_stage_id == stage.job_stage_id]
        enriched = [await _app_out(a, db) for a in stage_apps]

        columns.append(KanbanColumn(
            stage_id=stage.job_stage_id,
            stage_name=stype.stage_name if stype else "",
            sequence_order=stage.sequence_order,
            applications=enriched,
        ))

    # unassigned bucket (no current stage)
    unassigned = [a for a in apps if a.current_stage_id is None]
    if unassigned:
        columns.insert(0, KanbanColumn(
            stage_id=uuid.UUID(int=0),
            stage_name="Unassigned",
            sequence_order=0,
            applications=[await _app_out(a, db) for a in unassigned],
        ))

    return KanbanBoard(job_id=job_id, job_title=job.title, columns=columns)


@router.post("/{application_id}/advance", response_model=ApplicationOut)
async def advance_stage(
    application_id: uuid.UUID,
    body: StageAdvance,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER", "HIRING_MANAGER")),
):
    app = await db.get(Application, application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    target_stage = await db.get(JobPipelineStage, body.target_stage_id)
    if not target_stage or target_stage.job_id != app.job_id:
        raise HTTPException(status_code=400, detail="Invalid target stage for this job")

    # close current stage history
    if app.current_stage_id:
        from datetime import datetime, timezone
        current_hist_r = await db.execute(
            select(ApplicationStageHistory).where(
                ApplicationStageHistory.application_id == application_id,
                ApplicationStageHistory.job_stage_id == app.current_stage_id,
            ).order_by(ApplicationStageHistory.created_at.desc()).limit(1)
        )
        current_hist = current_hist_r.scalar_one_or_none()
        if current_hist and not current_hist.completed_at:
            current_hist.completed_at = datetime.now(timezone.utc)
            current_hist.status = "PASSED"

    app.current_stage_id = body.target_stage_id
    app.updated_by = current_user.user_id

    db.add(ApplicationStageHistory(
        application_id=application_id,
        job_stage_id=body.target_stage_id,
        status=body.status,
        moved_by=current_user.user_id,
        notes=body.notes,
    ))

    stype = await db.get(PipelineStageType, target_stage.stage_type_id)
    await activity_service.log_event(
        db,
        entity_type="APPLICATION",
        entity_id=application_id,
        event_type="STAGE_ADVANCED",
        actor_id=current_user.user_id,
        payload={"stage": stype.stage_name if stype else ""},
    )

    await db.commit()
    await db.refresh(app)
    return await _app_out(app, db)


@router.post("/{application_id}/reject", response_model=ApplicationOut)
async def reject_application(
    application_id: uuid.UUID,
    body: ApplicationReject,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    app = await db.get(Application, application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    app.status_id = 3  # REJECTED
    app.rejection_reason_id = body.rejection_reason_id
    app.rejection_notes = body.rejection_notes
    app.updated_by = current_user.user_id

    await activity_service.log_event(
        db,
        entity_type="APPLICATION",
        entity_id=application_id,
        event_type="APPLICATION_REJECTED",
        actor_id=current_user.user_id,
        payload={"reason_id": body.rejection_reason_id, "notes": body.rejection_notes},
    )

    await db.commit()
    await db.refresh(app)
    return await _app_out(app, db)


@router.get("/{application_id}/history", response_model=list[StageHistoryOut])
async def get_stage_history(
    application_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = await db.execute(
        select(ApplicationStageHistory)
        .where(ApplicationStageHistory.application_id == application_id)
        .order_by(ApplicationStageHistory.created_at.asc())
    )
    history = rows.scalars().all()

    result = []
    for h in history:
        stage = await db.get(JobPipelineStage, h.job_stage_id)
        stype = await db.get(PipelineStageType, stage.stage_type_id) if stage else None
        mover = await db.get(User, h.moved_by)

        result.append(StageHistoryOut(
            history_id=h.history_id,
            job_stage_id=h.job_stage_id,
            stage_name=stype.stage_name if stype else None,
            status=h.status,
            moved_by=h.moved_by,
            mover_name=mover.full_name if mover else None,
            notes=h.notes,
            started_at=h.started_at,
            completed_at=h.completed_at,
            created_at=h.created_at,
        ))
    return result


@router.get("", response_model=list[ApplicationOut])
async def list_applications(
    job_id: uuid.UUID | None = Query(default=None),
    candidate_id: uuid.UUID | None = Query(default=None),
    status_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(Application)
    if job_id:
        q = q.where(Application.job_id == job_id)
    if candidate_id:
        q = q.where(Application.candidate_id == candidate_id)
    if status_id:
        q = q.where(Application.status_id == status_id)

    rows = await db.execute(q.order_by(Application.applied_at.desc()))
    apps = rows.scalars().all()
    return [await _app_out(a, db) for a in apps]
