import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class InterviewSchedule(Base):
    __tablename__ = "interview_schedules"
    __table_args__ = (CheckConstraint("duration_mins > 0", name="chk_duration"),)

    schedule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applications.application_id"), nullable=False)
    job_stage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_pipeline_stages.job_stage_id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_mins: Mapped[int] = mapped_column(Integer, nullable=False)
    meeting_link: Mapped[str | None] = mapped_column(String(500))
    location: Mapped[str | None] = mapped_column(String(255))
    status_id: Mapped[int] = mapped_column(ForeignKey("interview_statuses.status_id"), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    panelists: Mapped[list["InterviewPanelist"]] = relationship("InterviewPanelist", back_populates="schedule", cascade="all, delete-orphan")
    scorecards: Mapped[list["Scorecard"]] = relationship("Scorecard", back_populates="schedule")


class InterviewPanelist(Base):
    __tablename__ = "interview_panelists"

    schedule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("interview_schedules.schedule_id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True)
    role_in_panel: Mapped[str | None] = mapped_column(String(50))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    schedule: Mapped["InterviewSchedule"] = relationship("InterviewSchedule", back_populates="panelists")


class ScorecardTemplate(Base):
    __tablename__ = "scorecard_templates"

    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.job_id"), nullable=True)
    stage_type_id: Mapped[int | None] = mapped_column(ForeignKey("pipeline_stage_types.stage_type_id"), nullable=True)
    template_name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    criteria: Mapped[list["ScorecardCriteria"]] = relationship("ScorecardCriteria", back_populates="template", cascade="all, delete-orphan")


class ScorecardCriteria(Base):
    __tablename__ = "scorecard_criteria"
    __table_args__ = (CheckConstraint("max_score > 0", name="chk_criteria_max_score"),)

    criteria_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scorecard_templates.template_id", ondelete="CASCADE"), nullable=False)
    criteria_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    max_score: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)

    template: Mapped["ScorecardTemplate"] = relationship("ScorecardTemplate", back_populates="criteria")
    ratings: Mapped[list["ScorecardRating"]] = relationship("ScorecardRating", back_populates="criteria")


class Scorecard(Base):
    __tablename__ = "scorecards"
    __table_args__ = (
        CheckConstraint("overall_vote IN ('HIRE','NO_HIRE','UNDECIDED')", name="chk_vote"),
        UniqueConstraint("schedule_id", "interviewer_id", name="uq_scorecard_schedule_interviewer"),
    )

    scorecard_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applications.application_id"), nullable=False)
    schedule_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("interview_schedules.schedule_id"), nullable=True)
    template_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("scorecard_templates.template_id"), nullable=True)
    interviewer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    overall_vote: Mapped[str | None] = mapped_column(String(20))
    overall_notes: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    application: Mapped["Application"] = relationship("Application", back_populates="scorecards")  # type: ignore[name-defined]
    schedule: Mapped["InterviewSchedule | None"] = relationship("InterviewSchedule", back_populates="scorecards")
    ratings: Mapped[list["ScorecardRating"]] = relationship("ScorecardRating", back_populates="scorecard", cascade="all, delete-orphan")


class ScorecardRating(Base):
    __tablename__ = "scorecard_ratings"
    __table_args__ = (
        CheckConstraint("score >= 0", name="chk_rating_score"),
        UniqueConstraint("scorecard_id", "criteria_id", name="uq_scorecard_rating"),
    )

    rating_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scorecard_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scorecards.scorecard_id", ondelete="CASCADE"), nullable=False)
    criteria_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scorecard_criteria.criteria_id"), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text)

    scorecard: Mapped["Scorecard"] = relationship("Scorecard", back_populates="ratings")
    criteria: Mapped["ScorecardCriteria"] = relationship("ScorecardCriteria", back_populates="ratings")
