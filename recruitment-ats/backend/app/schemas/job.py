import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PipelineStageOut(BaseModel):
    job_stage_id: uuid.UUID
    stage_type_id: int
    stage_name: str
    sequence_order: int
    is_active: bool

    model_config = {"from_attributes": True}


class JobCreate(BaseModel):
    title: str = Field(..., max_length=255)
    description: str
    requirements: str | None = None
    dept_id: uuid.UUID
    job_type_id: int
    level_id: int
    location: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    headcount: int = Field(default=1, ge=1)
    pipeline_stage_type_ids: list[int] = Field(default_factory=list)


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    description: str | None = None
    requirements: str | None = None
    dept_id: uuid.UUID | None = None
    job_type_id: int | None = None
    level_id: int | None = None
    location: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    headcount: int | None = Field(default=None, ge=1)
    status: Literal["DRAFT", "OPEN", "CLOSED", "ON_HOLD"] | None = None


class JobOut(BaseModel):
    job_id: uuid.UUID
    title: str
    description: str
    requirements: str | None
    dept_id: uuid.UUID
    dept_name: str | None = None
    job_type_id: int
    job_type_name: str | None = None
    level_id: int
    level_name: str | None = None
    location: str | None
    salary_min: float | None
    salary_max: float | None
    headcount: int
    status: str
    posted_at: datetime | None
    closed_at: datetime | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    pipeline_stages: list[PipelineStageOut] = []
    open_applications: int = 0

    model_config = {"from_attributes": True}
