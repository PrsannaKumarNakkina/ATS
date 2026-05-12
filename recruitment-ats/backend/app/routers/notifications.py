import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.communication import Notification
from app.models.user import User
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()


class NotificationOut(BaseModel):
    notification_id: uuid.UUID
    type_id: int
    title: str
    message: str
    is_read: bool
    entity_type: str | None
    entity_id: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[NotificationOut])
async def list_notifications(
    unread_only: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Notification).where(Notification.user_id == current_user.user_id)
    if unread_only:
        q = q.where(Notification.is_read.is_(False))
    rows = await db.execute(q.order_by(Notification.created_at.desc()).limit(50))
    return [NotificationOut.model_validate(n) for n in rows.scalars().all()]


@router.post("/{notification_id}/read")
async def mark_read(
    notification_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    n = await db.get(Notification, notification_id)
    if n and n.user_id == current_user.user_id:
        n.is_read = True
        await db.commit()
    return {"status": "ok"}


@router.post("/read-all")
async def mark_all_read(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = await db.execute(
        select(Notification).where(
            Notification.user_id == current_user.user_id,
            Notification.is_read.is_(False),
        )
    )
    for n in rows.scalars().all():
        n.is_read = True
    await db.commit()
    return {"status": "ok"}
