import csv
import io
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.application import Application
from app.models.candidate import Candidate, CandidateComment, CandidateDocument
from app.models.user import User
from app.schemas.candidate import CandidateCreate, CandidateOut, CandidateUpdate, CommentCreate, CommentOut, DocumentOut
from app.schemas.common import Page
from app.services import activity_service, storage_service
from app.services.resume_parser import extract_text

router = APIRouter()


async def _candidate_out(c: Candidate, db: AsyncSession) -> CandidateOut:
    count_r = await db.execute(select(func.count()).where(Application.candidate_id == c.candidate_id))
    open_apps = count_r.scalar() or 0
    out = CandidateOut.model_validate(c)
    out.open_applications = open_apps
    return out


@router.get("", response_model=Page[CandidateOut])
async def list_candidates(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(Candidate).order_by(Candidate.created_at.desc())
    if search:
        like = f"%{search}%"
        q = q.where(
            (Candidate.first_name.ilike(like))
            | (Candidate.last_name.ilike(like))
            | (Candidate.email.ilike(like))
        )

    total_r = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_r.scalar() or 0

    rows = await db.execute(q.offset((page - 1) * size).limit(size))
    candidates = rows.scalars().all()
    items = [await _candidate_out(c, db) for c in candidates]
    return Page(items=items, total=total, page=page, size=size, pages=(total + size - 1) // size or 1)


@router.post("", response_model=CandidateOut, status_code=status.HTTP_201_CREATED)
async def create_candidate(
    body: CandidateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    candidate = Candidate(
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        phone=body.phone,
        linkedin_url=body.linkedin_url,
        source_id=body.source_id,
        created_by=current_user.user_id,
    )
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)

    await activity_service.log_event(
        db,
        entity_type="CANDIDATE",
        entity_id=candidate.candidate_id,
        event_type="CANDIDATE_CREATED",
        actor_id=current_user.user_id,
        payload={"name": candidate.full_name, "email": candidate.email},
    )
    await db.commit()
    return await _candidate_out(candidate, db)


@router.get("/{candidate_id}", response_model=CandidateOut)
async def get_candidate(
    candidate_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    c = await db.get(Candidate, candidate_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return await _candidate_out(c, db)


@router.patch("/{candidate_id}", response_model=CandidateOut)
async def update_candidate(
    candidate_id: uuid.UUID,
    body: CandidateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    c = await db.get(Candidate, candidate_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(c, field, value)
    await db.commit()
    await db.refresh(c)
    return await _candidate_out(c, db)


# --- Documents ---

@router.post("/{candidate_id}/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    candidate_id: uuid.UUID,
    file: UploadFile = File(...),
    document_type: str = "RESUME",
    application_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    c = await db.get(Candidate, candidate_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")

    storage_key, file_size = await storage_service.save_upload(file, subfolder="candidates")

    # version: count existing active docs of same type
    existing_r = await db.execute(
        select(func.count()).where(
            CandidateDocument.candidate_id == candidate_id,
            CandidateDocument.document_type == document_type,
            CandidateDocument.deleted_at.is_(None),
        )
    )
    version = (existing_r.scalar() or 0) + 1

    doc = CandidateDocument(
        candidate_id=candidate_id,
        application_id=application_id,
        uploaded_by=current_user.user_id,
        document_type=document_type,
        file_name=file.filename or "upload",
        file_size_bytes=file_size,
        mime_type=file.content_type,
        storage_key=storage_key,
        version=version,
    )
    db.add(doc)

    # parse resume text if PDF
    if document_type == "RESUME" and file.content_type == "application/pdf":
        file_path = storage_service.get_file_path(storage_key)
        c.resume_text = extract_text(file_path) or c.resume_text

    await db.commit()
    await db.refresh(doc)
    return DocumentOut.model_validate(doc)


@router.get("/{candidate_id}/documents", response_model=list[DocumentOut])
async def list_documents(
    candidate_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = await db.execute(
        select(CandidateDocument)
        .where(CandidateDocument.candidate_id == candidate_id, CandidateDocument.deleted_at.is_(None))
        .order_by(CandidateDocument.uploaded_at.desc())
    )
    return [DocumentOut.model_validate(d) for d in rows.scalars().all()]


# --- Comments ---

@router.post("/{candidate_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
async def add_comment(
    candidate_id: uuid.UUID,
    body: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = await db.get(Candidate, candidate_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")

    comment = CandidateComment(
        candidate_id=candidate_id,
        application_id=body.application_id,
        author_id=current_user.user_id,
        body=body.body,
        is_pinned=body.is_pinned,
        visibility=body.visibility,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)

    out = CommentOut.model_validate(comment)
    out.author_name = current_user.full_name
    return out


@router.get("/{candidate_id}/comments", response_model=list[CommentOut])
async def list_comments(
    candidate_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(CandidateComment).where(
        CandidateComment.candidate_id == candidate_id,
        CandidateComment.deleted_at.is_(None),
    )
    # Interviewers can only see HIRING_TEAM comments
    role_name = current_user.role.role_name if current_user.role else ""
    if role_name == "INTERVIEWER":
        q = q.where(CandidateComment.visibility == "HIRING_TEAM")

    rows = await db.execute(q.order_by(CandidateComment.is_pinned.desc(), CandidateComment.created_at.desc()))
    comments = rows.scalars().all()

    result = []
    for c in comments:
        out = CommentOut.model_validate(c)
        author = await db.get(User, c.author_id)
        out.author_name = author.full_name if author else None
        result.append(out)
    return result


# --- CSV Import ---

@router.post("/import/csv", status_code=status.HTTP_202_ACCEPTED)
async def import_csv(
    file: UploadFile = File(...),
    job_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    """Accept a CSV file and enqueue a Celery task to process it."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted")

    storage_key, _ = await storage_service.save_upload(file, subfolder="imports")

    from app.tasks.document_tasks import process_csv_import
    task = process_csv_import.delay(
        storage_key=storage_key,
        job_id=str(job_id) if job_id else None,
        created_by=str(current_user.user_id),
    )
    return {"task_id": task.id, "status": "queued", "storage_key": storage_key}
