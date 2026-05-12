import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ApplicationCreate(BaseModel):
    candidate_id: uuid.UUID
    job_id: uuid.UUID


class StageAdvance(BaseModel):
    target_stage_id: uuid.UUID
    notes: str | None = None
    status: Literal["IN_PROGRESS", "PASSED", "FAILED", "SKIPPED"] = "IN_PROGRESS"


class ApplicationReject(BaseModel):
    rejection_reason_id: int | None = None
    rejection_notes: str | None = None


class StageHistoryOut(BaseModel):
    history_id: uuid.UUID
    job_stage_id: uuid.UUID
    stage_name: str | None = None
    status: str
    moved_by: uuid.UUID
    mover_name: str | None = None
    notes: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApplicationOut(BaseModel):
    application_id: uuid.UUID
    candidate_id: uuid.UUID
    candidate_name: str | None = None
    candidate_email: str | None = None
    job_id: uuid.UUID
    job_title: str | None = None
    current_stage_id: uuid.UUID | None
    current_stage_name: str | None = None
    status_id: int
    status_name: str | None = None
    rejection_reason_id: int | None
    rejection_notes: str | None
    applied_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class KanbanColumn(BaseModel):
    stage_id: uuid.UUID
    stage_name: str
    sequence_order: int
    applications: list[ApplicationOut]


class KanbanBoard(BaseModel):
    job_id: uuid.UUID
    job_title: str
    columns: list[KanbanColumn]
