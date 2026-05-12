import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PipelineTemplate(Base):
    __tablename__ = "pipeline_templates"

    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.org_id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    stages: Mapped[list["PipelineTemplateStage"]] = relationship("PipelineTemplateStage", back_populates="template", cascade="all, delete-orphan")


class PipelineTemplateStage(Base):
    __tablename__ = "pipeline_template_stages"
    __table_args__ = (UniqueConstraint("template_id", "sequence_order", name="uq_template_stage_order"),)

    stage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("pipeline_templates.template_id", ondelete="CASCADE"), nullable=False)
    stage_type_id: Mapped[int] = mapped_column(ForeignKey("pipeline_stage_types.stage_type_id"), nullable=False)
    stage_label: Mapped[str | None] = mapped_column(String(100))
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    default_sla_days: Mapped[int | None] = mapped_column(Integer)

    template: Mapped["PipelineTemplate"] = relationship("PipelineTemplate", back_populates="stages")


class JobTemplate(Base):
    __tablename__ = "job_templates"

    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.org_id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    dept_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("departments.dept_id"), nullable=True)
    job_type_id: Mapped[int | None] = mapped_column(ForeignKey("job_types.job_type_id"), nullable=True)
    level_id: Mapped[int | None] = mapped_column(ForeignKey("employment_levels.level_id"), nullable=True)
    description_html: Mapped[str | None] = mapped_column(Text)
    requirements: Mapped[str | None] = mapped_column(Text)
    benefits: Mapped[str | None] = mapped_column(Text)
    pipeline_template_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("pipeline_templates.template_id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
