import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.offer import Offer, OfferRevision
from app.models.lookup import OfferStatus
from app.models.user import User
from app.schemas.common import Page
from pydantic import BaseModel, Field
from app.services import activity_service

router = APIRouter()


class OfferCreate(BaseModel):
    application_id: uuid.UUID
    offered_salary: float = Field(gt=0)
    joining_date: date | None = None
    expiry_date: date
    notes: str | None = None


class OfferUpdate(BaseModel):
    status_id: int | None = None
    notes: str | None = None


class RevisionCreate(BaseModel):
    base_salary: float = Field(gt=0)
    bonus: float | None = None
    signing_bonus: float | None = None
    benefits_notes: str | None = None
    revision_reason: str | None = None


class RevisionUpdate(BaseModel):
    candidate_response: str | None = None


class RevisionOut(BaseModel):
    revision_id: uuid.UUID
    offer_id: uuid.UUID
    revision_number: int
    revised_by: uuid.UUID
    base_salary: float
    bonus: float | None
    signing_bonus: float | None
    benefits_notes: str | None
    revision_reason: str | None
    candidate_response: str | None
    candidate_response_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class OfferOut(BaseModel):
    offer_id: uuid.UUID
    application_id: uuid.UUID
    offered_salary: float
    joining_date: date | None
    expiry_date: date
    document_url: str | None
    status_id: int
    status_name: str | None = None
    notes: str | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    revisions: list[RevisionOut] = []

    model_config = {"from_attributes": True}


async def _offer_out(offer: Offer, db: AsyncSession) -> OfferOut:
    offer_status = await db.get(OfferStatus, offer.status_id)
    out = OfferOut.model_validate(offer)
    out.status_name = offer_status.status_name if offer_status else None
    out.offered_salary = float(offer.offered_salary)
    return out


@router.post("", response_model=OfferOut, status_code=status.HTTP_201_CREATED)
async def create_offer(
    body: OfferCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    # check for duplicate
    dup = await db.execute(select(Offer).where(Offer.application_id == body.application_id))
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Offer already exists for this application")

    offer = Offer(
        application_id=body.application_id,
        offered_salary=body.offered_salary,
        joining_date=body.joining_date,
        expiry_date=body.expiry_date,
        notes=body.notes,
        status_id=1,  # DRAFT
        created_by=current_user.user_id,
    )
    db.add(offer)
    await db.flush()

    # First revision
    db.add(OfferRevision(
        offer_id=offer.offer_id,
        revision_number=1,
        revised_by=current_user.user_id,
        base_salary=body.offered_salary,
    ))

    await activity_service.log_event(
        db,
        entity_type="OFFER",
        entity_id=body.application_id,
        event_type="OFFER_CREATED",
        actor_id=current_user.user_id,
        payload={"salary": body.offered_salary},
    )

    await db.commit()
    await db.refresh(offer, ["revisions"])
    return await _offer_out(offer, db)


@router.get("/{application_id}", response_model=OfferOut)
async def get_offer(
    application_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Offer)
        .where(Offer.application_id == application_id)
        .options(selectinload(Offer.revisions))
    )
    offer = result.scalar_one_or_none()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    return await _offer_out(offer, db)


@router.patch("/{offer_id}", response_model=OfferOut)
async def update_offer(
    offer_id: uuid.UUID,
    body: OfferUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    result = await db.execute(
        select(Offer).where(Offer.offer_id == offer_id).options(selectinload(Offer.revisions))
    )
    offer = result.scalar_one_or_none()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    if body.status_id is not None:
        offer.status_id = body.status_id
    if body.notes is not None:
        offer.notes = body.notes
    offer.updated_by = current_user.user_id

    await db.commit()
    await db.refresh(offer, ["revisions"])
    return await _offer_out(offer, db)


@router.post("/{offer_id}/revisions", response_model=RevisionOut, status_code=status.HTTP_201_CREATED)
async def add_revision(
    offer_id: uuid.UUID,
    body: RevisionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    result = await db.execute(
        select(Offer).where(Offer.offer_id == offer_id).options(selectinload(Offer.revisions))
    )
    offer = result.scalar_one_or_none()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    next_rev = (max((r.revision_number for r in offer.revisions), default=0)) + 1
    revision = OfferRevision(
        offer_id=offer_id,
        revision_number=next_rev,
        revised_by=current_user.user_id,
        base_salary=body.base_salary,
        bonus=body.bonus,
        signing_bonus=body.signing_bonus,
        benefits_notes=body.benefits_notes,
        revision_reason=body.revision_reason,
    )
    db.add(revision)
    offer.offered_salary = body.base_salary
    offer.updated_by = current_user.user_id
    await db.commit()
    await db.refresh(revision)
    return RevisionOut.model_validate(revision)


@router.patch("/{offer_id}/revisions/{revision_id}", response_model=RevisionOut)
async def update_revision_response(
    offer_id: uuid.UUID,
    revision_id: uuid.UUID,
    body: RevisionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    revision = await db.get(OfferRevision, revision_id)
    if not revision or revision.offer_id != offer_id:
        raise HTTPException(status_code=404, detail="Revision not found")
    if body.candidate_response:
        revision.candidate_response = body.candidate_response
        revision.candidate_response_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(revision)
    return RevisionOut.model_validate(revision)
