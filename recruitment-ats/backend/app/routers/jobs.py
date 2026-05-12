import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.application import Application
from app.models.job import Job, JobPipelineStage
from app.models.lookup import Department, EmploymentLevel, JobType, PipelineStageType
from app.models.user import User
from app.schemas.common import Page
from app.schemas.job import JobCreate, JobOut, JobUpdate, PipelineStageOut

router = APIRouter()


async def _enrich_job(job: Job, db: AsyncSession) -> JobOut:
    dept = await db.get(Department, job.dept_id)
    jtype = await db.get(JobType, job.job_type_id)
    level = await db.get(EmploymentLevel, job.level_id)

    stages_out = []
    for s in sorted(job.pipeline_stages, key=lambda x: x.sequence_order):
        stype = await db.get(PipelineStageType, s.stage_type_id)
        stages_out.append(
            PipelineStageOut(
                job_stage_id=s.job_stage_id,
                stage_type_id=s.stage_type_id,
                stage_name=stype.stage_name if stype else "",
                sequence_order=s.sequence_order,
                is_active=s.is_active,
            )
        )

    count_q = await db.execute(
        select(func.count()).where(
            Application.job_id == job.job_id,
            Application.status_id == 1,  # ACTIVE
        )
    )
    open_apps = count_q.scalar() or 0

    return JobOut(
        job_id=job.job_id,
        title=job.title,
        description=job.description,
        requirements=job.requirements,
        dept_id=job.dept_id,
        dept_name=dept.dept_name if dept else None,
        job_type_id=job.job_type_id,
        job_type_name=jtype.type_name if jtype else None,
        level_id=job.level_id,
        level_name=level.level_name if level else None,
        location=job.location,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        headcount=job.headcount,
        status=job.status,
        posted_at=job.posted_at,
        closed_at=job.closed_at,
        created_by=job.created_by,
        created_at=job.created_at,
        updated_at=job.updated_at,
        pipeline_stages=stages_out,
        open_applications=open_apps,
    )


@router.get("", response_model=Page[JobOut])
async def list_jobs(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: str | None = None,
    dept_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = (
        select(Job)
        .where(Job.deleted_at.is_(None))
        .options(selectinload(Job.pipeline_stages))
        .order_by(Job.created_at.desc())
    )
    if status:
        q = q.where(Job.status == status)
    if dept_id:
        q = q.where(Job.dept_id == dept_id)

    total_r = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_r.scalar() or 0

    rows = await db.execute(q.offset((page - 1) * size).limit(size))
    jobs = rows.scalars().all()

    items = [await _enrich_job(j, db) for j in jobs]
    return Page(items=items, total=total, page=page, size=size, pages=(total + size - 1) // size or 1)


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
async def create_job(
    body: JobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    job = Job(
        title=body.title,
        description=body.description,
        requirements=body.requirements,
        dept_id=body.dept_id,
        job_type_id=body.job_type_id,
        level_id=body.level_id,
        location=body.location,
        salary_min=body.salary_min,
        salary_max=body.salary_max,
        headcount=body.headcount,
        status="DRAFT",
        created_by=current_user.user_id,
    )
    db.add(job)
    await db.flush()

    for seq, type_id in enumerate(body.pipeline_stage_type_ids, start=1):
        db.add(JobPipelineStage(job_id=job.job_id, stage_type_id=type_id, sequence_order=seq))

    await db.commit()
    await db.refresh(job, ["pipeline_stages"])
    return await _enrich_job(job, db)


@router.get("/lookup/departments")
async def list_departments(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = await db.execute(select(Department))
    return [{"dept_id": str(d.dept_id), "dept_name": d.dept_name} for d in rows.scalars().all()]


@router.get("/lookup/types")
async def list_job_types(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = await db.execute(select(JobType))
    jt = [{"job_type_id": j.job_type_id, "type_name": j.type_name} for j in rows.scalars().all()]
    rows2 = await db.execute(select(EmploymentLevel).order_by(EmploymentLevel.sort_order))
    el = [{"level_id": e.level_id, "level_name": e.level_name} for e in rows2.scalars().all()]
    rows3 = await db.execute(select(PipelineStageType).order_by(PipelineStageType.default_sequence))
    pst = [{"stage_type_id": p.stage_type_id, "stage_name": p.stage_name} for p in rows3.scalars().all()]
    return {"job_types": jt, "employment_levels": el, "pipeline_stage_types": pst}


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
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
    return await _enrich_job(job, db)


@router.patch("/{job_id}", response_model=JobOut)
async def update_job(
    job_id: uuid.UUID,
    body: JobUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    result = await db.execute(
        select(Job)
        .where(Job.job_id == job_id, Job.deleted_at.is_(None))
        .options(selectinload(Job.pipeline_stages))
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    data = body.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(job, field, value)
    job.updated_by = current_user.user_id

    if body.status == "OPEN" and not job.posted_at:
        job.posted_at = datetime.now(timezone.utc)
    if body.status in ("CLOSED", "ON_HOLD") and not job.closed_at:
        job.closed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(job, ["pipeline_stages"])
    return await _enrich_job(job, db)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    result = await db.execute(select(Job).where(Job.job_id == job_id, Job.deleted_at.is_(None)))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.deleted_at = datetime.now(timezone.utc)
    job.updated_by = current_user.user_id
    await db.commit()
