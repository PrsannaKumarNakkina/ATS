import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class QuestionOptionCreate(BaseModel):
    option_text: str
    is_correct: bool = False
    sequence_order: int


class QuestionCreate(BaseModel):
    type_id: int  # 1=MCQ, 2=SUBJECTIVE, 3=CODING
    question_text: str
    max_points: float = Field(gt=0)
    sequence_order: int
    options: list[QuestionOptionCreate] = []


class BankCreate(BaseModel):
    title: str = Field(..., max_length=255)
    description: str | None = None
    time_limit_mins: int | None = Field(default=None, gt=0)
    pass_score: float | None = Field(default=None, ge=0, le=100)
    job_id: uuid.UUID | None = None
    questions: list[QuestionCreate] = []


class BankUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    time_limit_mins: int | None = None
    pass_score: float | None = None


class OptionOut(BaseModel):
    option_id: uuid.UUID
    option_text: str
    sequence_order: int
    is_correct: bool = False  # hidden from candidate portal; exposed to HR

    model_config = {"from_attributes": True}


class QuestionOut(BaseModel):
    question_id: uuid.UUID
    type_id: int
    type_name: str | None = None
    question_text: str
    max_points: float
    sequence_order: int
    options: list[OptionOut] = []

    model_config = {"from_attributes": True}


class BankOut(BaseModel):
    bank_id: uuid.UUID
    job_id: uuid.UUID | None
    title: str
    description: str | None
    time_limit_mins: int | None
    pass_score: float | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    questions: list[QuestionOut] = []
    question_count: int = 0

    model_config = {"from_attributes": True}


class SendExamRequest(BaseModel):
    application_id: uuid.UUID
    bank_id: uuid.UUID
    expires_hours: int = Field(default=72, ge=1, le=720)


class AttemptOut(BaseModel):
    attempt_id: uuid.UUID
    application_id: uuid.UUID
    bank_id: uuid.UUID
    token: uuid.UUID
    status_id: int
    status_name: str | None = None
    expires_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    total_score: float | None
    max_score: float | None
    sent_by: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


# Portal-facing schemas (answers stripped of correct-answer flags)
class PortalOptionOut(BaseModel):
    option_id: uuid.UUID
    option_text: str
    sequence_order: int

    model_config = {"from_attributes": True}


class PortalQuestionOut(BaseModel):
    question_id: uuid.UUID
    type_id: int
    question_text: str
    max_points: float
    sequence_order: int
    options: list[PortalOptionOut] = []

    model_config = {"from_attributes": True}


class PortalAttemptOut(BaseModel):
    attempt_id: uuid.UUID
    bank_title: str
    time_limit_mins: int | None
    expires_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    questions: list[PortalQuestionOut]


class AnswerSubmit(BaseModel):
    question_id: uuid.UUID
    selected_option_id: uuid.UUID | None = None
    text_answer: str | None = None


class ExamSubmit(BaseModel):
    answers: list[AnswerSubmit]


class ScoreAnswerRequest(BaseModel):
    answer_id: uuid.UUID
    score_awarded: float
    is_correct: bool
