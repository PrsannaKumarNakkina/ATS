import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PipelineStageSlaRule(Base):
    __tablename__ = "pipeline_stage_sla_rules"
    __table_args__ = (
        CheckConstraint("target_days > 0", name="chk_target_days"),
        UniqueConstraint("job_pipeline_stage_id", name="uq_sla_per_stage"),
    )

    rule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_pipeline_stage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_pipeline_stages.job_stage_id", ondelete="CASCADE"), nullable=False)
    target_days: Mapped[int] = mapped_column(Integer, nullable=False)
    warning_threshold_days: Mapped[int] = mapped_column(Integer, nullable=False)
    escalation_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    stage: Mapped["JobPipelineStage"] = relationship("JobPipelineStage", back_populates="sla_rule")  # type: ignore[name-defined]


class StageSlaBreache(Base):
    __tablename__ = "stage_sla_breaches"
    __table_args__ = (
        CheckConstraint("resolution IN ('MOVED','ESCALATED','CLOSED')", name="chk_resolution"),
        Index("idx_sla_breaches_app", "application_id"),
        Index("idx_sla_breaches_unresolved", "resolved_at", postgresql_where="resolved_at IS NULL"),
    )

    breach_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applications.application_id"), nullable=False)
    job_pipeline_stage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_pipeline_stages.job_stage_id"), nullable=False)
    entered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    breach_detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    days_overdue: Mapped[int] = mapped_column(Integer, nullable=False)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution: Mapped[str | None] = mapped_column(String(20))
