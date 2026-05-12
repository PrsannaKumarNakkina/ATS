import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("salary_max IS NULL OR salary_max >= salary_min", name="chk_salary"),
        CheckConstraint("closed_at IS NULL OR closed_at >= posted_at", name="chk_dates"),
        CheckConstraint("headcount > 0", name="chk_headcount"),
        Index("idx_jobs_status", "status", postgresql_where="deleted_at IS NULL"),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    requirements: Mapped[str | None] = mapped_column(Text)
    dept_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("departments.dept_id"), nullable=False)
    job_type_id: Mapped[int] = mapped_column(ForeignKey("job_types.job_type_id"), nullable=False)
    level_id: Mapped[int] = mapped_column(ForeignKey("employment_levels.level_id"), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255))
    salary_min: Mapped[float | None] = mapped_column(Numeric(12, 2))
    salary_max: Mapped[float | None] = mapped_column(Numeric(12, 2))
    headcount: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    pipeline_stages: Mapped[list["JobPipelineStage"]] = relationship("JobPipelineStage", back_populates="job", cascade="all, delete-orphan")
    skills: Mapped[list["JobSkill"]] = relationship("JobSkill", back_populates="job", cascade="all, delete-orphan")
    tags: Mapped[list["JobTag"]] = relationship("JobTag", back_populates="job", cascade="all, delete-orphan")


class JobSkill(Base):
    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_id", "skill_id", name="uq_job_skill"),)

    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.job_id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.skill_id"), primary_key=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)

    job: Mapped["Job"] = relationship("Job", back_populates="skills")


class JobPipelineStage(Base):
    __tablename__ = "job_pipeline_stages"
    __table_args__ = (
        UniqueConstraint("job_id", "stage_type_id", name="uq_job_stage_type"),
        UniqueConstraint("job_id", "sequence_order", name="uq_job_stage_order"),
    )

    job_stage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.job_id", ondelete="CASCADE"), nullable=False)
    stage_type_id: Mapped[int] = mapped_column(ForeignKey("pipeline_stage_types.stage_type_id"), nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    job: Mapped["Job"] = relationship("Job", back_populates="pipeline_stages")
    stage_type: Mapped["PipelineStageType"] = relationship("PipelineStageType")  # type: ignore[name-defined]
    sla_rule: Mapped["PipelineStageSlaRule | None"] = relationship("PipelineStageSlaRule", back_populates="stage", uselist=False)  # type: ignore[name-defined]


class JobTag(Base):
    __tablename__ = "job_tags"

    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.job_id", ondelete="CASCADE"), primary_key=True)
    tag_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tags.tag_id", ondelete="CASCADE"), primary_key=True)

    job: Mapped["Job"] = relationship("Job", back_populates="tags")
