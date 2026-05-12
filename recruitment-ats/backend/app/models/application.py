import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_id", name="uq_application_candidate_job"),
        Index("idx_applications_job", "job_id"),
        Index("idx_applications_candidate", "candidate_id"),
        Index("idx_applications_status", "status_id"),
    )

    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("candidates.candidate_id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.job_id"), nullable=False)
    current_stage_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("job_pipeline_stages.job_stage_id"), nullable=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("application_statuses.status_id"), nullable=False)
    rejection_reason_id: Mapped[int | None] = mapped_column(ForeignKey("rejection_reasons.reason_id"), nullable=True)
    rejection_notes: Mapped[str | None] = mapped_column(Text)
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="applications")  # type: ignore[name-defined]
    job: Mapped["Job"] = relationship("Job")  # type: ignore[name-defined]
    status: Mapped["ApplicationStatus"] = relationship("ApplicationStatus")  # type: ignore[name-defined]
    current_stage: Mapped["JobPipelineStage | None"] = relationship("JobPipelineStage", foreign_keys=[current_stage_id])  # type: ignore[name-defined]
    stage_history: Mapped[list["ApplicationStageHistory"]] = relationship("ApplicationStageHistory", back_populates="application", cascade="all, delete-orphan")
    exam_attempts: Mapped[list["ExamAttempt"]] = relationship("ExamAttempt", back_populates="application")  # type: ignore[name-defined]
    scorecards: Mapped[list["Scorecard"]] = relationship("Scorecard", back_populates="application")  # type: ignore[name-defined]
    offer: Mapped["Offer | None"] = relationship("Offer", back_populates="application", uselist=False)  # type: ignore[name-defined]


class ApplicationStageHistory(Base):
    __tablename__ = "application_stage_history"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING','IN_PROGRESS','PASSED','FAILED','SKIPPED')", name="chk_stage_status"),
        Index("idx_stage_history_app", "application_id"),
    )

    history_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False)
    job_stage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_pipeline_stages.job_stage_id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    moved_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    application: Mapped["Application"] = relationship("Application", back_populates="stage_history")
