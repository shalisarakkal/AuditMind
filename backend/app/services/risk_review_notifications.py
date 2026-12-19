"""Persistent, in-app reminders for current risk-acceptance review deadlines."""
from datetime import datetime, timedelta, timezone
import uuid

from fastapi import HTTPException
from sqlalchemy import and_, delete, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.finding import Finding
from app.models.membership import OrgMembership
from app.models.risk_review_notification import RiskReviewNotification
from app.models.user import User
from app.schemas.finding_workflow import RiskReviewNotificationPage, RiskReviewNotificationRead
from app.services.knowledge_service import KnowledgeError, require_active_org
from app.services.org_lock import lock_org_jobs
from app.services.workflow_deadlines import deadline_expiry_expression, deadline_now

RISK_REVIEW_WINDOW = timedelta(days=7)
_REVIEW_EXPIRY = deadline_expiry_expression(Finding.risk_review_date, Finding.risk_review_expires_at)


def refresh_notifications(db: Session, org_id: uuid.UUID, now: datetime | None = None) -> None:
    """Materialize current candidates once per recipient and review deadline."""
    lock_org_jobs(db, org_id)
    try:
        require_active_org(db, org_id, lock=True)
    except KnowledgeError as exc:
        raise HTTPException(409, "Organization is read-only or unavailable") from exc

    instant = now or deadline_now()
    cutoff = instant + RISK_REVIEW_WINDOW
    current_candidate = (
        select(Finding.id)
        .join(OrgMembership, OrgMembership.org_id == Finding.org_id)
        .join(User, User.id == OrgMembership.user_id)
        .where(
            Finding.id == RiskReviewNotification.finding_id,
            Finding.org_id == RiskReviewNotification.org_id,
            Finding.active(),
            Finding.workflow_status == "accepted_risk",
            Finding.risk_review_date == RiskReviewNotification.risk_review_date,
            _REVIEW_EXPIRY == RiskReviewNotification.review_expires_at,
            _REVIEW_EXPIRY <= cutoff,
            OrgMembership.user_id == RiskReviewNotification.recipient_id,
            User.is_active.is_(True),
            or_(
                OrgMembership.role == UserRole.admin,
                Finding.assignee_id == RiskReviewNotification.recipient_id,
            ),
        )
        .correlate(RiskReviewNotification)
    )
    db.execute(delete(RiskReviewNotification).where(
        RiskReviewNotification.org_id == org_id,
        ~exists(current_candidate),
    ))

    candidates = db.execute(
        select(
            Finding.id,
            Finding.risk_review_date,
            _REVIEW_EXPIRY,
            OrgMembership.user_id,
        )
        .select_from(Finding)
        .join(OrgMembership, OrgMembership.org_id == Finding.org_id)
        .join(User, User.id == OrgMembership.user_id)
        .where(
            Finding.org_id == org_id,
            Finding.active(),
            Finding.workflow_status == "accepted_risk",
            Finding.risk_review_date.is_not(None),
            _REVIEW_EXPIRY <= cutoff,
            User.is_active.is_(True),
            or_(
                OrgMembership.role == UserRole.admin,
                OrgMembership.user_id == Finding.assignee_id,
            ),
        )
    ).all()
    created_at = instant.astimezone(timezone.utc)
    rows = [
        {
            "id": uuid.uuid4(),
            "org_id": org_id,
            "finding_id": finding_id,
            "recipient_id": recipient_id,
            "risk_review_date": review_date,
            "review_expires_at": expires_at,
            "created_at": created_at,
        }
        for finding_id, review_date, expires_at, recipient_id in candidates
    ]
    for start in range(0, len(rows), 500):
        batch = rows[start : start + 500]
        db.execute(
            insert(RiskReviewNotification)
            .values(batch)
            .on_conflict_do_nothing(constraint="uq_risk_review_notification_candidate")
        )
    db.commit()


def read_notifications(
    db: Session,
    org_id: uuid.UUID,
    member: OrgMembership,
    *,
    limit: int,
    offset: int,
) -> RiskReviewNotificationPage:
    instant = deadline_now()
    visible_to_member = or_(
        member.role == UserRole.admin,
        Finding.assignee_id == member.user_id,
    )
    query = (
        select(RiskReviewNotification, Finding, _REVIEW_EXPIRY)
        .join(
            Finding,
            and_(
                Finding.id == RiskReviewNotification.finding_id,
                Finding.org_id == RiskReviewNotification.org_id,
            ),
        )
        .where(
            RiskReviewNotification.org_id == org_id,
            RiskReviewNotification.recipient_id == member.user_id,
            Finding.active(),
            Finding.workflow_status == "accepted_risk",
            Finding.risk_review_date == RiskReviewNotification.risk_review_date,
            _REVIEW_EXPIRY == RiskReviewNotification.review_expires_at,
            _REVIEW_EXPIRY <= instant + RISK_REVIEW_WINDOW,
            visible_to_member,
        )
    )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(_REVIEW_EXPIRY, Finding.id)
        .limit(limit)
        .offset(offset)
    ).all()
    items = [
        RiskReviewNotificationRead(
            id=notification.id,
            finding_id=finding.id,
            finding_label=finding.description or finding.category or "Finding",
            risk_review_date=finding.risk_review_date,
            review_expires_at=expires_at,
            overdue=expires_at <= instant,
            created_at=notification.created_at,
        )
        for notification, finding, expires_at in rows
    ]
    return RiskReviewNotificationPage(items=items, total=total)
