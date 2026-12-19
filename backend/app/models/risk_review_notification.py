import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base


class RiskReviewNotification(Base):
    __tablename__ = "risk_review_notifications"
    __table_args__ = (
        ForeignKeyConstraint(
            ["recipient_id", "org_id"],
            ["org_memberships.user_id", "org_memberships.org_id"],
            ondelete="CASCADE",
            name="fk_risk_review_notification_recipient_membership",
        ),
        UniqueConstraint(
            "org_id", "finding_id", "recipient_id", "risk_review_date", "review_expires_at",
            name="uq_risk_review_notification_candidate",
        ),
        Index("ix_risk_review_notifications_recipient", "org_id", "recipient_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False
    )
    recipient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    risk_review_date: Mapped[date] = mapped_column(Date, nullable=False)
    review_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
