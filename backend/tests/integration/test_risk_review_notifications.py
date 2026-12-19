from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from sqlalchemy import func, select

from app.models.finding import Finding
from app.models.membership import OrgMembership
from app.models.risk_review_notification import RiskReviewNotification
from app.models.user import User
from app.services.workflow_deadlines import deadline_expiry, deadline_today
from tests.conftest import requires_db
from tests.helpers import first_org_id, member, register

pytestmark = requires_db


@pytest.fixture
def notification_case(client, db_session):
    admin = register(client, "risk-review-admin@example.com")
    org_id = first_org_id(client, admin)
    base = f"/api/v1/orgs/{org_id}/findings"
    response = client.post(
        base,
        headers=admin,
        json={"domain": "network_config", "severity": "high", "description": "Review synthetic risk"},
    )
    assert response.status_code == 201, response.text
    finding_id = response.json()["id"]
    finding = db_session.get(Finding, UUID(finding_id))
    finding.created_at = datetime(2019, 1, 1, tzinfo=timezone.utc)
    db_session.commit()
    auditor = member(client, admin, org_id, "auditor")
    auditor_user = db_session.scalar(select(User).where(User.email == f"auditor-{org_id[:8]}@example.io"))
    assert auditor_user is not None
    return admin, auditor, org_id, base, finding_id, auditor_user.id


def accept_risk(client, base, finding_id, headers, review_date, *, assignee_id=None, version=0):
    patch = {
        "expected_version": version,
        "status": "accepted_risk",
        "risk_review_date": review_date.isoformat(),
        "deadline_timezone": "UTC",
        "rationale": "Review the accepted synthetic risk",
    }
    if assignee_id:
        patch["assignee_id"] = str(assignee_id)
    return client.patch(f"{base}/{finding_id}/workflow", headers=headers, json=patch)


def test_refresh_is_idempotent_and_visible_only_to_admin_or_assignee(client, db_session, notification_case):
    admin, auditor, org_id, base, finding_id, auditor_id = notification_case
    due = deadline_today() + timedelta(days=2)
    accepted = accept_risk(client, base, finding_id, admin, due, assignee_id=auditor_id)
    assert accepted.status_code == 200, accepted.text

    refresh_path = f"{base}/risk-review-notifications/refresh"
    inbox_path = f"{base}/risk-review-notifications"
    assert client.post(refresh_path, headers=admin).status_code == 204
    first_admin = client.get(inbox_path, headers=admin)
    first_owner = client.get(inbox_path, headers=auditor)
    assert first_admin.status_code == first_owner.status_code == 200
    assert first_admin.headers["cache-control"] == "no-store"
    assert first_admin.json()["total"] == first_owner.json()["total"] == 1
    assert first_admin.json()["items"][0]["finding_id"] == finding_id
    assert first_owner.json()["items"][0]["finding_id"] == first_admin.json()["items"][0]["finding_id"]
    assert db_session.scalar(select(func.count()).select_from(RiskReviewNotification)) == 2

    assert client.post(refresh_path, headers=admin).status_code == 204
    repeated = client.get(inbox_path, headers=admin)
    assert repeated.json()["items"][0]["id"] == first_admin.json()["items"][0]["id"]
    assert db_session.scalar(select(func.count()).select_from(RiskReviewNotification)) == 2

    viewer = member(client, admin, org_id, "viewer")
    assert client.get(inbox_path, headers=viewer).json() == {"items": [], "total": 0}
    foreign = register(client, "risk-review-foreign@example.com")
    assert client.get(inbox_path, headers=foreign).status_code == 403
    membership = db_session.get(OrgMembership, (auditor_id, UUID(org_id)))
    assert membership is not None
    db_session.delete(membership)
    db_session.commit()
    assert db_session.scalar(select(func.count()).select_from(RiskReviewNotification)) == 1


def test_expired_review_stays_overdue_and_changing_deadline_retires_old_candidate(
    client, db_session, notification_case, monkeypatch
):
    from app.services import risk_review_notifications

    admin, _, _, base, finding_id, _ = notification_case
    due = deadline_today() + timedelta(days=2)
    accepted = accept_risk(client, base, finding_id, admin, due)
    assert accepted.status_code == 200, accepted.text
    original_date = accepted.json()["risk_review_date"]
    refresh_path = f"{base}/risk-review-notifications/refresh"
    inbox_path = f"{base}/risk-review-notifications"
    assert client.post(refresh_path, headers=admin).status_code == 204

    expired_at = deadline_expiry(due, "UTC") + timedelta(seconds=1)
    monkeypatch.setattr(risk_review_notifications, "deadline_now", lambda: expired_at)
    assert client.post(refresh_path, headers=admin).status_code == 204
    overdue = client.get(inbox_path, headers=admin)
    assert overdue.json()["items"][0]["overdue"] is True
    unchanged = client.get(f"{base}/{finding_id}/workflow", headers=admin).json()
    assert unchanged["status"] == "accepted_risk"
    assert unchanged["risk_review_date"] == original_date

    later = due + timedelta(days=20)
    changed = client.patch(
        f"{base}/{finding_id}/workflow",
        headers=admin,
        json={
            "expected_version": 1,
            "risk_review_date": later.isoformat(),
            "deadline_timezone": "UTC",
            "rationale": "Set a new authorized review date",
        },
    )
    assert changed.status_code == 200, changed.text
    assert client.post(refresh_path, headers=admin).status_code == 204
    assert client.get(inbox_path, headers=admin).json() == {"items": [], "total": 0}
    assert db_session.scalar(select(func.count()).select_from(RiskReviewNotification)) == 0
    current = db_session.get(Finding, UUID(finding_id))
    assert current.risk_review_date == later
