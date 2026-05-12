import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import ActivityFeed


async def log_event(
    db: AsyncSession,
    *,
    entity_type: str,
    entity_id: uuid.UUID,
    event_type: str,
    actor_id: uuid.UUID | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    event = ActivityFeed(
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor_id,
        event_type=event_type,
        payload=payload or {},
    )
    db.add(event)
