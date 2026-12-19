"""Persist idempotent in-app risk-review notification candidates."""
from alembic import op
import sqlalchemy as sa

revision = "0063"
down_revision = "0062"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "risk_review_notifications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("org_id", sa.Uuid(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("finding_id", sa.Uuid(), sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipient_id", sa.Uuid(), nullable=False),
        sa.Column("risk_review_date", sa.Date(), nullable=False),
        sa.Column("review_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "org_id", "finding_id", "recipient_id", "risk_review_date", "review_expires_at",
            name="uq_risk_review_notification_candidate",
        ),
        sa.ForeignKeyConstraint(
            ["recipient_id", "org_id"],
            ["org_memberships.user_id", "org_memberships.org_id"],
            ondelete="CASCADE",
            name="fk_risk_review_notification_recipient_membership",
        ),
    )
    op.create_index(
        "ix_risk_review_notifications_recipient",
        "risk_review_notifications",
        ["org_id", "recipient_id", "created_at"],
    )


def downgrade():
    op.drop_table("risk_review_notifications")
