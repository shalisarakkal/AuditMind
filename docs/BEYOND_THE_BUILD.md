# Beyond the Build: Product Expansion Plan

## Purpose and authority

This is a forward-looking product direction, not a release checklist. The
[product backlog](PRODUCT_BACKLOG.md) and [current status](PROJECT_STATUS_AND_NEXT_STEPS.md)
are authoritative for committed scope and delivery state. Capabilities below
must not be described as missing or release-ready without checking those records
and the implementation.

The latest committed baseline is `06a5fb5` on `main`. [Hosted CI run
51707932883](https://github.com/shalisarakkal/AuditMind/actions/runs/51707932883)
passed backend, frontend and browser jobs; backend dependency audit failed on
Pillow 13.0.0 / CVE-2026-137940. The advisory lists no patched version. PB-2.1
through PB-2.4 remain delivered. The full local backend suite passed 2,199 tests,
and frontend/browser checks passed locally. Engineering checks do not close pilot,
deployment, production operations, or capacity gates.

## Capabilities already present

AuditMind is more than an evidence viewer or report generator. The current
product includes:

- Multi-organization roles, assets and findings, evidence imports, and
  asynchronous report jobs.
- Finding workflow status, assignee, due date, accepted-risk review date,
  rationale and verification notes, change history, optimistic version checks,
  and bulk workflow updates.
- Evidence-backed report snapshots, citations and provenance, with validation
  of generated references and outputs.
- Post-fix evidence and verification decisions before findings are resolved.
- Optional evidence-coverage qualification and stored dashboard snapshots,
  separate from deterministic scoring and optional AI assessment.
- Remediation work queues delivered in PB-2.3.
- Persistent in-app risk-review reminders delivered in PB-2.4.

These are bounded capabilities; they do not imply that every import source,
control mapping, workflow integration, or deployment target is supported. See
[the backlog's baseline capabilities](PRODUCT_BACKLOG.md#baseline-capabilities-already-present)
and [Phase 3 closure](PHASE3_CLOSURE.md) for implementation scope.

## Immediate work and open decisions

PB-2.4 is delivered and its hosted backend, frontend and browser jobs pass. It
provides idempotent per-recipient in-app reminders, visible overdue acceptances, authorized review,
no automatic extension or renewal, and observable failures. Email remains
deferred until notification preferences and delivery operations are designed.
No new implementation milestone is approved. The immediate product activity is
to complete and review the bounded PB-0.2 synthetic-data
[pilot contract](PILOT_CONTRACT.md); this planning draft does not authorize pilot
deployment. The Python dependency audit
remains a separate CI failure until Pillow publishes a fix.

Other open work is not automatically part of the next engineering milestone:

- PB-1.3 still has additional reviewed source mappings, group payload
  publication, and automatic reconciliation beyond its delivered bounded scope.
- Stage A manual owner acceptance remains deferred.
- PB-0.2 pilot/customer approval, deployment-target decisions, production
  operations/security evidence, and SaaS capacity acceptance remain release
  gates. The local [contract draft](PILOT_CONTRACT.md) says planning resumed; its
  decisions remain open and it authorizes neither participants nor deployment.

Do not treat local activation or green CI as customer, pilot, or production
acceptance. The [release-readiness record](RELEASE_READINESS.md) describes the
separate gates.

## Candidate product directions

The following are strategic candidates, not approved commitments. Several
extend existing foundations, so each needs a scoped gap assessment before being
added to the backlog.

### Evidence quality and control coverage

- Improve freshness, confidence and supersession signals while preserving
  source lineage and reviewer decisions.
- Expand control/framework mappings and explain coverage gaps across supported
  sources.
- Keep evidence-backed conclusions distinct from unsupported or incomplete
  data.

### Contextual prioritization and progress

- Evaluate additional risk factors such as exposure, asset criticality,
  exploitability, remediation effort and compliance urgency.
- Explain each factor's contribution; retain deterministic, reviewable policy
  choices rather than hiding them in an opaque score.
- Consider comparable historical views for finding age, evidence freshness,
  accepted risk and remediation outcomes, with explicit handling of scoring or
  control-version changes.

### Closed-loop operations and integrations

- Assess demand for external ticketing integrations, escalation policies,
  cross-team dependencies and closure approvals.
- Consider continuous validation for remediated or reintroduced issues, without
  duplicating the existing ownership, due-date, proof and workflow capabilities.

### Decision-support reporting and AI

- Explore evidence-linked executive summaries, action plans, residual-risk
  views, compliance coverage and trend reports.
- Preserve traceable citations, uncertainty, human review and a clear boundary
  between deterministic scoring and optional AI-generated content.

### Advanced security intelligence

- Evaluate attack-path analysis, threat-intelligence correlation and
  exploitability context only after data quality, operational ownership,
  licensing, privacy and measurable user value are established.

## Suggested sequencing

1. PB-2.4 is delivered and verified within its approved in-app-only scope.
2. Resolve or explicitly retain the pilot, manual-acceptance and deployment
   gates; keep them separate from feature completion.
3. Prioritize remaining PB-1.3 work only with reviewed acceptance criteria and
   owner approval.
4. Select future product directions through evidence-based user needs and
   release-capacity decisions; do not infer scope from this document.

For every future milestone, identify supported workflows, tenant and
authorization boundaries, migration and rollback needs, observable failure
behavior, tests, and exact-commit verification before claiming delivery.
