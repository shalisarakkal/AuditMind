"""Phase 4 API contract on real PostgreSQL; never calls inference."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from sqlalchemy import select, func
from tests.conftest import requires_db
from tests.helpers import register, first_org_id, member
from app.models.finding import Finding
from app.models.finding_history import FindingHistory
from app.models.event import Event
from app.models.user import User
from app.models.organization import Organization
from app.services.workflow_deadlines import deadline_today

pytestmark = requires_db


@pytest.fixture
def setup(client, db_session):
    headers = register(client, "workflow@example.com")
    org = first_org_id(client, headers)
    base = f"/api/v1/orgs/{org}/findings"
    def create():
        response = client.post(base, headers=headers,
            json=dict(domain="network_config", severity="high", description="Synthetic workflow finding"))
        assert response.status_code == 201, response.text
        identifier = response.json()["id"]
        # Historical fixtures exercise fixed calendar/DST deadlines below.
        from uuid import UUID
        db_session.get(Finding, UUID(identifier)).created_at = datetime(2019, 1, 1, tzinfo=timezone.utc)
        db_session.commit()
        return identifier
    finding = create()
    return headers, org, base, finding, create


def change(client, base, finding, headers, **fields):
    if any(fields.get(key) is not None for key in ("due_date", "risk_review_date")):
        fields.setdefault("deadline_timezone", "America/New_York")
    return client.patch(f"{base}/{finding}/workflow", headers=headers,
        json=dict(expected_version=0, rationale="Reviewed synthetic evidence", **fields))


def approve_proof(client, base, finding, headers):
    now = datetime.now(timezone.utc)
    submitted = client.post(f"{base}/{finding}/remediation-proof", headers=headers, json=dict(
        expected_version=0, expected_workflow_version=0, source_reference="https://evidence.example.test/retest",
        observed_at=(now - timedelta(hours=1)).isoformat(), note="Synthetic retest evidence"))
    assert submitted.status_code == 200, submitted.text
    reviewed = client.post(f"{base}/{finding}/remediation-proof/review", headers=headers, json=dict(
        expected_version=1, expected_workflow_version=0, decision="approved", evidence_reviewed=True,
        self_review_acknowledged=True, note="Reviewed synthetic evidence"))
    assert reviewed.status_code == 200, reviewed.text


def test_lifecycle_history_stale_and_scoring_unchanged(client, db_session, setup):
    h, org, base, f, _ = setup
    url = f"{base}/{f}/workflow"
    assert client.get(url, headers=h).json()["status"] == "open"
    from app.services.scoring_service import count_org_findings, score_all_from_counts, overall_score
    score_before = overall_score(score_all_from_counts(count_org_findings(db_session, org)))
    assert change(client, base, f, h, status="resolved").status_code == 422
    approve_proof(client, base, f, h)
    response = change(client, base, f, h, status="resolved")
    assert response.status_code == 200, response.text
    assert response.json()["version"] == 1
    assert response.json()["last_closed_at"]
    blocked_reopen = client.patch(url, headers=h, json=dict(expected_version=1, status="open", rationale="Reopen without observation"))
    assert blocked_reopen.status_code == 422
    history = client.get(url + "/history", headers=h).json()
    assert len(history) == 1
    assert history[0]["before"]["status"] == "open"
    assert history[0]["after"]["status"] == "resolved"
    assert history[0]["after"]["transition"]["evidence_reference"] == "https://evidence.example.test/retest"
    assert db_session.scalar(select(func.count()).select_from(Event).where(Event.type == "finding_workflow_changed")) == 1
    assert overall_score(score_all_from_counts(count_org_findings(db_session, org))) == score_before


@pytest.mark.parametrize("status", ["mitigated", "resolved"])
def test_current_approved_remediation_proof_required(client, setup, status):
    h, _, base, f, _ = setup
    assert change(client, base, f, h, status=status).status_code == 422
    approve_proof(client, base, f, h)
    assert change(client, base, f, h, status=status).status_code == 200


def test_approved_proof_is_invalidated_by_a_later_workflow_edit(client, setup):
    h, _, base, f, _ = setup
    approve_proof(client, base, f, h)
    note = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=0, rationale="New context after proof review"))
    assert note.status_code == 200
    closure = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=1, status="resolved", rationale="Close after changed context"))
    assert closure.status_code == 422


def test_accepted_risk_must_return_to_open_before_remediation_closure(client, setup):
    h, _, base, f, _ = setup
    accepted = change(client, base, f, h, status="accepted_risk", risk_review_date="2099-12-31")
    assert accepted.status_code == 200, accepted.text
    closure = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=1, status="resolved", rationale="Direct transition"))
    assert closure.status_code == 422


def test_false_positive_requires_rationale_but_not_remediation_proof(client, setup):
    h, _, base, f, _ = setup
    assert change(client, base, f, h, status="false_positive").status_code == 200


def test_transition_matrix_and_reopen_observation_provenance(client, db_session, setup):
    from app.models.finding_observation import FindingObservation
    from app.models.finding import Finding
    from uuid import UUID
    h, org, base, f, _ = setup
    assert change(client, base, f, h, status="resolved").status_code == 422
    assert change(client, base, f, h, status="false_positive").status_code == 200
    blocked = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=1, status="mitigated", rationale="Invalid direct transition"))
    assert blocked.status_code == 422
    finding = db_session.get(Finding, UUID(f))
    observation = FindingObservation(id=uuid4(), org_id=UUID(org), finding_id=UUID(f), import_id=uuid4(),
        scan_id=None, occurrence=0, source_row=1, source="nessus", scan_type="nessus", profile=None,
        filename="synthetic.nessus", observed_at=datetime.now(timezone.utc),
        recorded_at=datetime.now(timezone.utc) + timedelta(seconds=2), asset_identity={}, source_identity={},
        reconciliation_eligible=False, ineligibility_reasons=[], payload={})
    db_session.add(observation); db_session.commit()
    reopened = client.patch(f"{base}/{f}/workflow", headers=h, json=dict(expected_version=1, status="open",
        triggering_observation_id=str(observation.id), rationale="New scanner observation"))
    assert reopened.status_code == 200, reopened.text
    history = client.get(f"{base}/{f}/workflow/history", headers=h).json()
    assert history[0]["after"]["transition"]["triggering_observation"]["id"] == str(observation.id)


def test_latest_notes_and_historical_assignee_labels(client, db_session, setup):
    h, org, base, f, _ = setup
    user = db_session.scalar(select(User).where(User.email == "workflow@example.com"))
    user.name = "Original owner"
    db_session.commit()
    approve_proof(client, base, f, h)
    first = change(client, base, f, h, assignee_id=str(user.id), status="resolved", verification="First verification")
    assert first.status_code == 200
    user.name = "Renamed owner"
    db_session.commit()
    response = client.patch(f"{base}/{f}/workflow", headers=h, json=dict(expected_version=1, rationale="Later note"))
    assert response.status_code == 200
    data = response.json()
    assert data["latest_rationale"]["text"] == "Later note"
    assert data["latest_verification"]["text"] == "First verification"
    history = client.get(f"{base}/{f}/workflow/history", headers=h).json()
    assert history[-1]["after_assignee_label"] == "Original owner"
    assert history[-1]["before_assignee_label"] is None
    # Legacy snapshots resolve only current same-organization membership.
    entry = db_session.scalar(select(FindingHistory).where(FindingHistory.finding_id == f, FindingHistory.version == 1))
    entry.after = {k: v for k, v in entry.after.items() if k != "assignee_label"}
    db_session.commit()
    assert client.get(f"{base}/{f}/workflow/history", headers=h).json()[-1]["after_assignee_label"] == "Renamed owner"
    user.name = " "
    db_session.commit()
    assert client.get(f"{base}/{f}/workflow/history", headers=h).json()[-1]["after_assignee_label"] == "workflow@example.com"
    entry.after = {**entry.after, "assignee_id": str(uuid4())}
    db_session.commit()
    assert client.get(f"{base}/{f}/workflow/history", headers=h).json()[-1]["after_assignee_label"] == "Former/unavailable assignee"


def test_author_zone_persists_through_notes_and_clear(client, setup):
    h, _, base, f, _ = setup
    url = f"{base}/{f}/workflow"
    r = change(client, base, f, h, due_date="2026-10-25", deadline_timezone="Asia/Kolkata")
    assert r.status_code == 200, r.text
    original = r.json()
    assert original["due_timezone"] == "Asia/Kolkata"
    assert datetime.fromisoformat(original["due_expires_at"].replace("Z", "+00:00")).isoformat() == "2026-10-25T18:30:00+00:00"
    note = client.patch(url, headers=h, json={"expected_version":1, "rationale":"Another viewer's note"})
    assert note.json()["due_expires_at"] == original["due_expires_at"]
    assert note.json()["due_timezone"] == "Asia/Kolkata"
    clear = client.patch(url, headers=h, json={"expected_version":2,"rationale":"Clear deadline","due_date":None})
    assert clear.status_code == 200
    assert clear.json()["due_date"] is None and clear.json()["due_timezone"] is None and clear.json()["due_expires_at"] is None
    assert client.patch(url, headers=h, json={"expected_version":3,"rationale":"Bad zone","due_date":"2026-10-25","deadline_timezone":"Bogus/Zone"}).status_code == 422


def test_overdue_is_same_instant_regardless_of_viewer(client, setup, monkeypatch):
    h, _, base, f, create = setup
    second = create()
    assert change(client, base, f, h, due_date="2026-10-25", deadline_timezone="Asia/Kolkata").status_code == 200
    assert change(client, base, second, h, due_date="2026-10-25", deadline_timezone="America/Los_Angeles").status_code == 200
    from app.api.routes import findings as routes
    monkeypatch.setattr(routes, "deadline_now", lambda: datetime.fromisoformat("2026-10-25T20:00:00+00:00"))
    response = client.get(base, headers=h, params={"overdue":"due"})
    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["items"]] == [f]


def test_risk_acceptance_admin_and_review_date(client, setup):
    h, org, base, f, _ = setup
    auditor = member(client, h, org, "auditor")
    tomorrow = (deadline_today() + timedelta(days=1)).isoformat()
    assert change(client, base, f, auditor, status="accepted_risk", risk_review_date=tomorrow).status_code == 403
    assert change(client, base, f, h, status="accepted_risk").status_code == 422
    assert change(client, base, f, h, status="accepted_risk", risk_review_date=(deadline_today() - timedelta(days=1)).isoformat()).status_code == 422
    assert change(client, base, f, h, status="accepted_risk", risk_review_date=tomorrow).status_code == 200
    response = client.patch(f"{base}/{f}/workflow", headers=auditor,
        json=dict(expected_version=1, status="open", rationale="Reopen"))
    assert response.status_code == 403
    response = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=1, status="open", rationale="Reopen"))
    assert response.status_code == 200
    assert response.json()["risk_review_date"] is None


def test_roles_isolation_and_archive(client, db_session, setup):
    h, org, base, f, _ = setup
    viewer = member(client, h, org, "viewer")
    foreign = register(client, "foreign-workflow@example.com")
    assert client.get(f"{base}/{f}/workflow", headers=viewer).status_code == 200
    assert change(client, base, f, viewer, status="open").status_code == 403
    assert client.get(f"{base}/{f}/workflow", headers=foreign).status_code == 403
    from uuid import UUID
    finding = db_session.get(Finding, UUID(f))
    finding.archived_at = datetime.now(timezone.utc)
    db_session.commit()
    assert change(client, base, f, h, status="open").status_code == 404
    finding.archived_at = None
    organization = db_session.get(Organization, UUID(org))
    organization.archived_at = datetime.now(timezone.utc)
    db_session.commit()
    assert change(client, base, f, h, status="open").status_code == 409


@pytest.mark.parametrize("zone", ["America/New_York", "Asia/Kolkata", "America/Los_Angeles"])
@pytest.mark.parametrize("offset,expected", [(-1, 200), (0, 422), (1, 422)])
def test_review_today_until_exclusive_midnight(client, setup, monkeypatch, zone, offset, expected):
    from datetime import date
    from app.services import finding_workflow as service
    from app.services.workflow_deadlines import deadline_expiry
    h, _, base, f, _ = setup
    expiry = deadline_expiry(date(2026, 10, 25), zone)
    monkeypatch.setattr(service, "deadline_now", lambda: expiry + timedelta(microseconds=offset))
    response = change(client, base, f, h, status="accepted_risk",
        risk_review_date="2026-10-25", due_date="2026-10-25", deadline_timezone=zone)
    assert response.status_code == expected, response.text


@pytest.mark.parametrize("field", ["due_date", "risk_review_date"])
@pytest.mark.parametrize("zone", ["America/New_York", "Asia/Kolkata"])
def test_creation_day_allowed_previous_day_rejected(client, db_session, setup, field, zone, monkeypatch):
    from uuid import UUID
    from app.services import finding_workflow as service
    h, _, base, f, _ = setup
    # UTC October 26 is still October 25 in New York, but October 26 in Kolkata.
    created = datetime(2026, 10, 26, 2, tzinfo=timezone.utc)
    db_session.get(Finding, UUID(f)).created_at = created
    db_session.commit()
    monkeypatch.setattr(service, "deadline_now", lambda: created)
    from zoneinfo import ZoneInfo
    day = created.astimezone(ZoneInfo(zone)).date()
    fields = {"status": "accepted_risk"} if field == "risk_review_date" else {}
    response = change(client, base, f, h, **fields, **{field: (day - timedelta(days=1)).isoformat()}, deadline_timezone=zone)
    assert response.status_code == 422, response.text
    response = change(client, base, f, h, **fields, **{field: day.isoformat()}, deadline_timezone=zone)
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("field", ["due_date", "risk_review_date"])
def test_bulk_creation_boundary_is_atomic(client, db_session, setup, field):
    from uuid import UUID
    h, _, base, f, create = setup
    second = create()
    db_session.get(Finding, UUID(second)).created_at = datetime(2099, 1, 2, tzinfo=timezone.utc)
    db_session.commit()
    patch = dict(rationale="Boundary review", deadline_timezone="UTC", **{field: "2099-01-01"})
    if field == "risk_review_date":
        patch["status"] = "accepted_risk"
    response = client.post(base + "/workflow/bulk", headers=h, json=dict(
        targets=[dict(finding_id=identifier, expected_version=0) for identifier in (f, second)], patch=patch))
    assert response.status_code == 422, response.text
    assert db_session.scalar(select(func.count()).select_from(FindingHistory)) == 0
    for identifier in (f, second):
        assert client.get(f"{base}/{identifier}/workflow", headers=h).json()["version"] == 0


def test_bulk_atomic_stale_and_foreign_targets(client, db_session, setup):
    h, _, base, f, create = setup
    other = create()
    approve_proof(client, base, f, h)
    approve_proof(client, base, other, h)
    targets = [dict(finding_id=f, expected_version=0), dict(finding_id=other, expected_version=1)]
    def bulk():
        return client.post(base + "/workflow/bulk", headers=h, json=dict(targets=targets,
            patch=dict(status="resolved", rationale="Bulk verification", verification="Retested")))
    assert bulk().status_code == 409
    assert db_session.scalar(select(func.count()).select_from(FindingHistory)) == 0
    targets[1]["expected_version"] = 0
    assert bulk().status_code == 200
    assert db_session.scalar(select(func.count()).select_from(FindingHistory)) == 2
    targets[1]["finding_id"] = str(uuid4())
    assert bulk().status_code == 404


def test_assignment_clear_notes_noop_and_limits(client, db_session, setup):
    h, org, base, f, _ = setup
    user = db_session.scalar(select(User).where(User.email == "workflow@example.com"))
    response = change(client, base, f, h, assignee_id=str(user.id), due_date="2020-01-01")
    assert response.status_code == 200
    assert response.json()["assignee_available"] is True
    response = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=1, assignee_id=None, rationale="Unassign"))
    assert response.status_code == 200
    assert response.json()["assignee_id"] is None
    # Explicit no-op does not fabricate history; rationale-only appends a note.
    response = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=2, status="open", rationale="No change"))
    assert response.json()["version"] == 2
    response = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=2, rationale="Additional verification context"))
    assert response.json()["version"] == 3
    assert change(client, base, f, h, assignee_id=str(uuid4())).status_code == 422
    assert change(client, base, f, h, status=None).status_code == 422
    response = client.post(base + "/workflow/bulk", headers=h,
        json=dict(targets=[dict(finding_id=f, expected_version=3)] * 2, patch=dict(rationale="Duplicate targets")))
    assert response.status_code == 422


def test_concurrent_edits_one_wins(db_session, client, setup):
    from concurrent.futures import ThreadPoolExecutor
    from sqlalchemy.orm import Session
    from uuid import UUID
    from fastapi import HTTPException
    from app.models.membership import OrgMembership
    from app.schemas.finding_workflow import WorkflowPatch, WorkflowTarget
    from app.services.finding_workflow import update_workflows
    h, org, base, f, _ = setup
    actor = db_session.scalar(select(User).where(User.email == "workflow@example.com")).id
    engine = db_session.get_bind()
    db_session.commit()
    def edit(day):
        with Session(engine) as db:
            membership = db.get(OrgMembership, (actor, UUID(org)))
            try:
                update_workflows(db, UUID(org), membership,
                    [WorkflowTarget(finding_id=f, expected_version=0)],
                    WorkflowPatch(due_date=day, deadline_timezone="America/New_York", rationale="Concurrent edit"))
                return 200
            except HTTPException as exc:
                db.rollback()
                return exc.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(edit, ["2026-11-01", "2026-11-02"])) == [200, 409]
    assert db_session.scalar(select(func.count()).select_from(FindingHistory)) == 1


def test_workflow_commits_while_import_holds_org_and_revision_locks(db_session, setup):
    """Hold actual import-side locks until after workflow commits, not just sleep."""
    from sqlalchemy import text
    from sqlalchemy.orm import Session
    from uuid import UUID
    from app.models.membership import OrgMembership
    from app.schemas.finding_workflow import WorkflowPatch, WorkflowTarget
    from app.services.finding_workflow import update_workflows
    from app.services.org_lock import lock_org
    from app.services.list_pages import revision_stamp
    from app.models.asset import Asset
    _, org, _, f, _ = setup
    org_id = UUID(org)
    actor = db_session.scalar(select(User).where(User.email == "workflow@example.com")).id
    sample = db_session.get(Finding, UUID(f))
    extra = [Finding(org_id=org_id, domain=sample.domain, severity=sample.severity,
        description="Concurrent bulk workflow fixture") for _ in range(99)]
    db_session.add_all(extra)
    db_session.commit()
    identifiers = [UUID(f), *(finding.id for finding in extra)]
    before = revision_stamp(db_session, org_id, "findings")
    db_session.rollback()
    engine = db_session.get_bind()
    with Session(engine) as importing, Session(engine) as editing:
        lock_org(importing, org_id)
        importing.add(Asset(org_id=org_id, type="server", hostname="concurrent-import.example"))
        importing.flush()  # Includes real list/evidence revision triggers.
        from app.models.finding_observation import FindingObservation
        import_id = uuid4()
        importing.add_all([FindingObservation(id=uuid4(),org_id=org_id,finding_id=identifier,
            import_id=import_id,scan_id=None,occurrence=index,source_row=index,source="review-test",
            scan_type="generic_findings_import",recorded_at=datetime.now(timezone.utc),
            asset_identity={},source_identity={},reconciliation_eligible=False,
            ineligibility_reasons=["unstable_identity"],payload={})
            for index,identifier in enumerate(identifiers,1)])
        importing.flush()  # KEY SHARE on every finding, retained until rollback.
        editing.execute(text("SET LOCAL lock_timeout='2s'"))
        membership = editing.get(OrgMembership, (actor, org_id))
        result = update_workflows(editing, org_id, membership,
            [WorkflowTarget(finding_id=identifier, expected_version=0) for identifier in identifiers],
            WorkflowPatch(due_date=datetime.now(timezone.utc).date() + timedelta(days=1), deadline_timezone="UTC",
                rationale="Concurrent review"))
        assert len(result) == 100 and all(item.version == 1 for item in result)
        assert revision_stamp(editing, org_id, "findings") != before
        importing.rollback()  # Workflow's committed history must survive.
    db_session.expire_all()
    assert db_session.get(Finding, UUID(f)).workflow_status == "open"
    assert db_session.scalar(select(func.count()).select_from(FindingHistory)) == 100


def test_pending_archive_still_fences_workflow(client, db_session, setup):
    from uuid import UUID
    from app.models.enums import ArchiveItemType
    from app.services.archive_service import start_archive
    h, org, base, finding, _ = setup
    actor = db_session.scalar(select(User).where(User.email == "workflow@example.com")).id
    start_archive(db_session, UUID(org), ArchiveItemType.finding, UUID(finding), actor)
    response = change(client, base, finding, h, status="mitigated", verification="Verified")
    assert response.status_code == 409
    assert db_session.get(Finding, UUID(finding)).workflow_version == 0
    assert db_session.scalar(select(func.count()).select_from(FindingHistory)) == 0


def test_assignment_deactivated_or_membership_removed(client, db_session, setup):
    from uuid import UUID
    from app.models.membership import OrgMembership
    h, org, base, f, _ = setup
    member(client, h, org, "viewer")
    viewer = db_session.scalar(select(User).where(User.email == f"viewer-{org[:8]}@example.io"))
    assert change(client, base, f, h, assignee_id=str(viewer.id)).status_code == 200
    viewer.is_active = False
    db_session.commit()
    assert client.get(f"{base}/{f}/workflow", headers=h).json()["assignee_available"] is False
    response = client.patch(f"{base}/{f}/workflow", headers=h,
        json=dict(expected_version=1, assignee_id=str(viewer.id), rationale="Reassign"))
    assert response.status_code == 422
    viewer.is_active = True
    db_session.delete(db_session.get(OrgMembership, (viewer.id, UUID(org))))
    db_session.commit()
    assert client.get(f"{base}/{f}/workflow", headers=h).json()["assignee_available"] is False
    assert client.get(f"{base}/{f}/workflow/history?limit=101", headers=h).status_code == 422
