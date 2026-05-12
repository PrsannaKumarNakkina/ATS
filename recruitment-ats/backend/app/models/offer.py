import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = (CheckConstraint("expiry_date > created_at::DATE", name="chk_expiry"),)

    offer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applications.application_id"), unique=True, nullable=False)
    offered_salary: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    joining_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    document_url: Mapped[str | None] = mapped_column(String(500))
    status_id: Mapped[int] = mapped_column(ForeignKey("offer_statuses.status_id"), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    application: Mapped["Application"] = relationship("Application", back_populates="offer")  # type: ignore[name-defined]
    revisions: Mapped[list["OfferRevision"]] = relationship("OfferRevision", back_populates="offer", cascade="all, delete-orphan")
    status: Mapped["OfferStatus"] = relationship("OfferStatus")  # type: ignore[name-defined]


class OfferRevision(Base):
    __tablename__ = "offer_revisions"
    __table_args__ = (
        UniqueConstraint("offer_id", "revision_number", name="uq_offer_revision"),
        CheckConstraint(
            "candidate_response IN ('ACCEPTED','REJECTED','COUNTERED','PENDING')",
            name="chk_candidate_response",
        ),
    )

    revision_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    offer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("offers.offer_id", ondelete="CASCADE"), nullable=False)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    revised_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    base_salary: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    bonus: Mapped[float | None] = mapped_column(Numeric(12, 2))
    signing_bonus: Mapped[float | None] = mapped_column(Numeric(12, 2))
    benefits_notes: Mapped[str | None] = mapped_column(Text)
    revision_reason: Mapped[str | None] = mapped_column(Text)
    candidate_response: Mapped[str | None] = mapped_column(String(20))
    candidate_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    offer: Mapped["Offer"] = relationship("Offer", back_populates="revisions")
