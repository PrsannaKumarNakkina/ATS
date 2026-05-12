import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# ── Schedules ────────────────────────────────────────────────────────────────

class ScheduleCreate(BaseModel):
    application_id: uuid.UUID
    job_stage_id: uuid.UUID
    title: str = Field(..., max_length=255)
    scheduled_at: datetime
    duration_mins: int = Field(gt=0)
    meeting_link: str | None = None
    location: str | None = None
    notes: str | None = None
    panelist_ids: list[uuid.UUID] = []


class ScheduleUpdate(BaseModel):
    title: str | None = None
    scheduled_at: datetime | None = None
    duration_mins: int | None = Field(default=None, gt=0)
    meeting_link: str | None = None
    location: str | None = None
    notes: str | None = None
    status_id: int | None = None


class PanelistOut(BaseModel):
    user_id: uuid.UUID
    user_name: str | None = None
    role_in_panel: str | None = None
    confirmed_at: datetime | None = None

    model_config = {"from_attributes": True}


class ScheduleOut(BaseModel):
    schedule_id: uuid.UUID
    application_id: uuid.UUID
    candidate_name: str | None = None
    job_stage_id: uuid.UUID
    stage_name: str | None = None
    title: str
    scheduled_at: datetime
    duration_mins: int
    meeting_link: str | None
    location: str | None
    status_id: int
    status_name: str | None = None
    notes: str | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    panelists: list[PanelistOut] = []

    model_config = {"from_attributes": True}


# ── Scorecard Templates ───────────────────────────────────────────────────────

class CriteriaCreate(BaseModel):
    criteria_name: str = Field(..., max_length=255)
    description: str | None = None
    max_score: int = Field(default=5, ge=1)
    sequence_order: int


class TemplateCreate(BaseModel):
    template_name: str = Field(..., max_length=255)
    job_id: uuid.UUID | None = None
    stage_type_id: int | None = None
    criteria: list[CriteriaCreate] = []


class CriteriaOut(BaseModel):
    criteria_id: uuid.UUID
    criteria_name: str
    description: str | None
    max_score: int
    sequence_order: int

    model_config = {"from_attributes": True}


class TemplateOut(BaseModel):
    template_id: uuid.UUID
    template_name: str
    job_id: uuid.UUID | None
    stage_type_id: int | None
    created_by: uuid.UUID
    created_at: datetime
    criteria: list[CriteriaOut] = []

    model_config = {"from_attributes": True}


# ── Scorecards ────────────────────────────────────────────────────────────────

class RatingCreate(BaseModel):
    criteria_id: uuid.UUID
    score: int = Field(ge=0)
    comments: str | None = None


class ScorecardSubmit(BaseModel):
    schedule_id: uuid.UUID | None = None
    template_id: uuid.UUID | None = None
    overall_vote: Literal["HIRE", "NO_HIRE", "UNDECIDED"] | None = None
    overall_notes: str | None = None
    ratings: list[RatingCreate] = []


class RatingOut(BaseModel):
    rating_id: uuid.UUID
    criteria_id: uuid.UUID
    criteria_name: str | None = None
    max_score: int | None = None
    score: int
    comments: str | None

    model_config = {"from_attributes": True}


class ScorecardOut(BaseModel):
    scorecard_id: uuid.UUID
    application_id: uuid.UUID
    schedule_id: uuid.UUID | None
    template_id: uuid.UUID | None
    interviewer_id: uuid.UUID
    interviewer_name: str | None = None
    overall_vote: str | None
    overall_notes: str | None
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    ratings: list[RatingOut] = []

    model_config = {"from_attributes": True}


class VoteTally(BaseModel):
    hire: int
    no_hire: int
    undecided: int
    total: int
    scorecards: list[ScorecardOut]
