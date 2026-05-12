import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class CandidateCreate(BaseModel):
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    linkedin_url: str | None = None
    source_id: int = 3  # default: MANUAL


class CandidateUpdate(BaseModel):
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    phone: str | None = None
    linkedin_url: str | None = None


class CandidateOut(BaseModel):
    candidate_id: uuid.UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None
    linkedin_url: str | None
    resume_text: str | None
    source_id: int
    created_at: datetime
    updated_at: datetime
    open_applications: int = 0

    model_config = {"from_attributes": True}


class DocumentOut(BaseModel):
    document_id: uuid.UUID
    candidate_id: uuid.UUID
    application_id: uuid.UUID | None
    document_type: str
    file_name: str
    file_size_bytes: int | None
    mime_type: str | None
    version: int
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class CommentCreate(BaseModel):
    body: str
    application_id: uuid.UUID | None = None
    is_pinned: bool = False
    visibility: Literal["INTERNAL", "HIRING_TEAM"] = "INTERNAL"


class CommentOut(BaseModel):
    comment_id: uuid.UUID
    candidate_id: uuid.UUID
    application_id: uuid.UUID | None
    author_id: uuid.UUID
    author_name: str | None = None
    body: str
    is_pinned: bool
    visibility: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CsvImportRow(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    linkedin_url: str | None = None
    job_id: uuid.UUID | None = None
