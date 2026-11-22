# PB-2.2: Finding workflow transition contract

PB-2.2 defines server-enforced status transitions for the existing finding
workflow. Scanner observation state remains independent; importing an observation
never changes remediation status. Organization admins and auditors retain the
existing edit permissions, while accepted-risk changes remain admin-only.

## Allowed transitions

| Current status | Allowed next status |
| --- | --- |
| Open | Accepted risk, Mitigated, Resolved, False positive |
| Accepted risk | Open, False positive |
| Mitigated | Open, Accepted risk, False positive |
| Resolved | Open |
| False positive | Open |

Saving the current status remains a no-op or note-only workflow update. Any
other direct transition is rejected by the API; the UI disables it and explains
the reason.

## Evidence and rationale

Mitigated and Resolved require the latest remediation-proof record to be
administrator-approved and current at transition time. The proof must still
match the finding's workflow version, source-observation count, publication and
consolidation context, age window and evidence-reference digest. Its reference,
approval state, version and observation time are snapshotted into the workflow
history entry. Free-text verification notes and scoring-only evidence approvals
do not satisfy this requirement.

The PB-2.1 proof panel currently accepts individual findings only. A consolidated
canonical finding therefore cannot move to Mitigated or Resolved through this
contract until group-scoped remediation proof is delivered. The UI explains this
restriction. After an Accepted risk or Mitigated decision, return the finding to
Open before submitting fresh remediation proof for another closure decision.

False positive keeps its own rationale and current admin/auditor permissions; it
does not require remediation proof. Accepted risk remains admin-only and requires
an unexpired risk-review deadline. Changing accepted-risk status continues to
clear the risk-review date as appropriate.

## Reopening

Reopening a Mitigated, Resolved or False positive finding requires the caller to
select an observation belonging to that same finding and organization, recorded
after the most recent closure. The history entry retains the observation ID,
source, observation/recording times, scan ID and import ID. An observation alone
never reopens a finding. Accepted risk remains an active workflow state and can
return to Open without a closure observation.

Bulk updates remain atomic. Each finding must satisfy the transition rules and,
for closure, have its own current approved proof. Reopening is an individual
action because each finding needs its own triggering observation.

## Compatibility

No migration is required. Transition details are stored in the existing
append-only `finding_history.after` JSON snapshot, preserving old entries and
avoiding new mutable workflow fields. API validation is authoritative for bulk
and direct clients; UI guidance is explanatory and does not replace server checks.

PB-2.3 remediation work queues depend on this contract.
