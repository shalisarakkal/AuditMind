# Phase 4 changes and Chrome verification

**Historical walkthrough:** This records the pre-PB-2.2 local synthetic workflow.
Its Mitigated/Resolved steps used verification notes; the current workflow requires
approved remediation proof and uses a source observation to reopen a closed finding.
See [the current PB-2.2 contract](WORKFLOW_TRANSITIONS.md). Do not use this older
walkthrough as current product instructions.

## One-click multi-file imports

Drag/drop regression: after Assets/Findings controls finish loading, drag two
files onto page content away from Upload file. One Upload files dialog must open
with each filename once, and the URL must remain localhost (never file://).
Cancel, then repeat on Activity: remain on Activity with no upload. Dropping on
native Documents/logo file inputs must retain normal file-input behavior; text
dragging is unaffected. Do not drop onto the browser address bar/tab strip.

Organization admins: open Settings → Ingestion → Exact duplicate files. Choose
Skip, upload a previously completed identical file and check skipped counts with
no prompt/new report; Activity shows Exact duplicate file skipped. Choose Reimport
and repeat: a new import proceeds without prompting (existing-asset rules still
apply). Reset restores the configured server default (normally Ask). Under Ask,
use the grouped explicit decisions below. A queued/running match always skips,
even with Reimport or explicit confirmation. Viewer controls must be read-only.
Setting changes save automatically. New location/schedule automation stays Future.

Updated layout: file selection opens a named Upload files dialog, rather than
expanding the page-header actions. Confirm Add finding/Upload file remain the
same height. Cancel uploads/Escape close an idle queue without sending requests;
active submission blocks dismissal. On success the empty dialog closes and a
3-second toast confirms submission. Progress/reports share one expandable summary
on Assets/Findings; failure/interruption opens it for attention. Check dialog
wrapping at mobile widths and use Tab/Shift+Tab/Escape with keyboard only.

In Assets or Findings, choose two supported files, review each Source, then click
Upload all ready files (2). Both source rows disappear after submission; each
file has its own processing status/report in Uploads. During a batch, source
selectors and individual Upload/Cancel are disabled. Stop remaining uploads
leaves unsent files ready and does not undo accepted jobs. Rejected files remain
for Retry failed; unsupported sources are excluded from the ready count. A
duplicate is collected without blocking later ready files. In Already uploaded,
select files then Skip selected or Upload selected anyway. Deselecting a file
leaves it untouched. Failed submissions and source problems remain separate;
Retry failed must not resubmit accepted or duplicate files. Individual file
upload remains available. The policy applies to all supported shared-import
formats/sources, not the separate single-document/logo replacement workflows.

## Password visibility

On sign-in and registration, passwords start hidden. Click Show or focus the
toggle and press Enter/Space; it reveals only that field without submitting.
Hide reverses it; reload starts hidden. In Change password, current/new/confirmation
toggle independently and submission must still work. Temporary-password panels
after add/reset start hidden, allow Show/Hide and Copy, and a new handover starts
hidden again. Do not use real credentials in screenshots or screen recordings.

## Platform product-logo sizing

As a platform admin open **Platform → Product branding**. Try each sidebar size,
refresh, then sign in as an organization member and confirm the saved size.
Organization admins must see no platform controls and API writes must return 403.
In two platform tabs, change one first: the stale tab must reject its save and
require **Reload product branding**. Sign-in stays 240×72px. Company branding is
unchanged. [Contract](PRODUCT_BRANDING.md).

## Refreshed authentication screens

Open `/login` in a signed-out/private window. Expect one readable product logo
above the card, a workspace subtitle and taller controls. Tab through Email,
Password and Sign in: focus must be visible. At mobile width, no horizontal
scroll should appear. Wrong credentials must show an error without redirecting.
If public signup is enabled, `/register` uses the same shell and underlined footer
link; otherwise it still shows **Sign-up is closed**, with no signup form.

## Replaceable product assets

The product mark now comes from a fixed SVG file, separate from company branding.
See [file locations and exact replacement/restart steps](PRODUCT_BRANDING.md).
Verify sign-in, sidebar/header and browser tab after swapping your approved SVG.
User-supplied SVG artwork is now installed at the active fixed paths.

## Organization logos

Choose **Header company name size**: Small/Medium/Large should render the common
header name at 16/20/24px. Medium is the larger default (previously 16px). Refresh
as another member to verify persistence; viewers cannot edit it. Two admin tabs
with stale name sizes must require reload. The selector/product logo must remain
unchanged. Enable **Show organization name beside logo** if the name is hidden.

With a saved logo, select Small/Medium/Large under **Header logo size**. Check
preview/header resizing, refresh persistence and viewer read-only access. Large
must fit a mobile viewport without horizontal overflow; product logo stays the
same size. Medium (160×64px) is the default. Two admin tabs with stale sizes must
require reload rather than silently overwrite. See migration 0027 in the contract.

The sidebar product logo is larger (180×48px display box). Organization header
names use configurable medium-weight text (20px default). In Settings, toggle **Show organization name
beside logo** off with a saved logo: the header text disappears but the logo
retains its accessible name. Refresh as a viewer to verify persistence; viewers
cannot change the preference. Turn it back on to restore the text. Removing the
logo always restores the name, even with the preference off. Selector names stay
visible. This preference is added in migration 0026.

As an organization admin, open **Settings → Organization logo**, choose a static
PNG/JPEG/WebP (at most 2 MiB, 2048 pixels per side), then **Save logo**. Check the
Settings preview and common header, then refresh. **Remove logo** must confirm;
Cancel preserves it. A viewer/auditor sees no upload controls. With two admin
tabs loaded before one saves, the other's stale change must require **Reload
organization logo**, not overwrite the newer image.
[Detailed contract and migration 0025](ORGANIZATION_LOGOS.md).

## New local operations features

Refresh Dashboard: check **Security summary · Last 7 days** and open a count.
Activity must show the exact summary period and matching completed event type;
Clear filters removes it. Failed sign-ins are explicitly unavailable, not zero.
From Assets/Findings, select multiple CSV files or drop them in the upload area:
each gets its own source and Upload/Cancel controls and independent report.
Check the shared product mark/header and browser icon. `/health` remains liveness;
`http://localhost:8000/ready` reports dependency booleans with 200 or 503.
Organization logos are implemented locally; broader production acceptance remains separate. See
[scope, exact date semantics and security blocker](PHASE4_LOCAL_OPERATIONS.md).

## Archived, Assets and Uploads selection consistency (26 October)

On **Archived**, select two available rows: use **Restore selected** or (admin
only) **Purge selected** in the selected-items bar. Individual Restore/Purge
buttons must be disabled until **Clear selection**. Open either bulk action:
check the count and expand **Selected archived items** for names/batch IDs.
Cancel or press Escape: selection remains and no action starts. Clear selection,
then open a single row's Restore: only that named row is the target. Confirm only
if you intend to restore it. Purge is irreversible; do not use real data to test it.

Stopped restoring items allow only Restore; stopped purging items allow only
Purge. A mixed selection disables incompatible bulk actions; nothing is silently
skipped. Running jobs are not selectable. Reports remain available read-only.
On **Assets** and **Uploads**, selecting rows disables individual archive/undo
(and upload retry) actions. Bulk confirmation blocks background interaction.
Cancellation preserves selection; completed jobs/filter/organization changes
clear it. Backend permissions and per-item refusals remain authoritative.

26 October 2026. This increment is for **local synthetic testing**, not production
or live-AI release acceptance. No provider calls or paid inference are needed.

## What changed

- Findings: manual entry; single/bulk remediation workflow; assignee and deadlines;
  mandatory rationale, transition-specific verification and attributed history.
- Traceability: finding UUID lookup/copy and links from Activity/report references.
- Actions: one checkbox selection, row actions disabled during selection, separate
  workflow/archive limits, exact frozen targets and modal archive confirmation.
- Dates: browser-local display and calendar-day filters; deadlines store their
  authoring timezone and fixed UTC expiry, including daylight-saving boundaries.
- Concurrency: optimistic workflow versions and atomic bulk workflow; privileged
  write-admission fencing rechecks lifecycle, membership, role and account state;
  archive bulk admission rechecks each independently committed item.
- Search: migration 0024 adds concurrent pg_trgm/support indexes. Specific searches
  became substantially faster; short/broad searches can still take seconds.
- Shared UI: success notification timing, full-width Settings, inline Documents
  previews and clearer workflow history/assignee labels.
- Tooling: patched undici/zod transitive dependencies, isolated acceptance builds,
  worker metric-session cleanup, migrations and regression/Chrome tests.

## Start safely

1. Open **Chrome → http://localhost:3000**. If the demo is stopped, run
   `powershell -ExecutionPolicy Bypass -File .\start-demo.ps1` from the repository.
2. Sign in with your existing demo credentials, then select **SA01** (or another
   synthetic organization where your account is an admin). Do not paste passwords
   into screenshots, issues or terminal commands. Credentials are not in this guide.
3. Use only synthetic findings for edits. Do not change AI keys, processing consent
   or provider settings. Do not use Purge for this walkthrough.

## 1. Create two manual findings

In **Findings → Add finding**, create `Phase4 Chrome check A` and
`Phase4 Chrome check B`. Choose Domain/Severity and enter Description; Category
is optional. Search `Phase4 Chrome check` to isolate them. Both should have source
**manual**, initially Open, with row **Workflow** and **Archive** available.
**Upload file** remains the primary import action; manual entry is separate.

## 2. Edit workflow and inspect saved history

With nothing selected, click A's **Workflow**. Choose an assignee after searching
their name/email, set a due date and enter **Rationale or note**, then save.
Searching alone does not assign anyone. Reopen the dialog: current values and
**Latest rationale or note** should persist with author/time.

At this historical checkpoint, Change status to **Mitigated**, supply rationale
and **Verification note**, save and reopen. Current PB-2.2 behavior instead
requires current approved remediation proof for Mitigated/Resolved. False positive
requires a rationale; reopening a closed finding requires a new source observation.
Blank rationale should block any submission. Saved notes are assertions, not
automatic evidence qualification; workflow status does not rewrite saved reports
or change deterministic scores.

In **Workflow history**, check human-readable assignee labels and only changed
fields. An unchanged assignee/date must not produce a before → identical-after
entry. Notes/history remain paged; **Saved notes and history** opens the history area.

As admin, you can separately test **Accepted risk** with today's review date
(valid until the next local midnight) or a future review date. Newly entered
due/review dates cannot precede the finding's creation day in your browser's
timezone; invalid bulk updates reject every target without partial changes.
For a selection with mixed resulting statuses, setting a shared review date must
be blocked unless every resulting status is Accepted risk. Cancel that draft if
you do not intend to update all selected findings. Auditor access to accepted-risk
findings is note-only; viewers cannot write.

## 3. Verify identifiers and search

Expand A's **Finding ID**, click **Copy ID**: the success message disappears after
three seconds. Paste the complete UUID in common search: only that active finding
should appear. Follow its reference from Activity/history/report where available;
it must open the correct organization and finding. **Clear filters** restores the list.

For larger SA01 data, use a specific known description/IP, not `s` or `ss`.
Historical `ssss` measurements returned two findings, but that count depends on
retained demo data; adding/archiving records can change it. Chrome **F12 → Network**
can show the Findings request duration. A fresh restart may be slower than repeats;
the API timing does not include typing debounce or rendering. See
[measured search results](FINDING_SEARCH_PERFORMANCE.md), not a universal SLA.

## 4. Verify selected versus individual actions

Check A and B. **Update selected workflow** and **Archive selected** should be
available; **all individual row Workflow/Archive actions must be disabled**.
Click **Clear selection** to restore row actions. Workflow supports at most 100
selected findings; archive selection supports up to 500 eligible manual findings.
Selection can span pages, and clears on organization/filter-scope changes.

Select a manual and an imported finding if available: workflow may remain enabled,
but Archive selected must be disabled with an explanation. No imported item is
silently skipped. Individual imported findings are not supported for archive;
their upload/asset is the archive unit. Later-scan reconciliation is design-only.

## 5. Verify archive targeting, blocking and restore

Clear selection and click A's row **Archive**. The modal must identify **one**
finding and UUID, with **Archive 1 finding**. Try clicking a background checkbox
or another action: the background must be inert. **Cancel** or Escape returns
without archiving. Cancellation/repeated submission is disabled while submitting.

Select A and B, click **Archive selected**, and check the frozen names/count and
**Archive 2 findings**. Cancel once to verify no change. If desired, reopen and
confirm; wait for queued jobs to finish. Only those synthetic targets should
disappear. Open **Archived**, locate them, use **Restore** and confirm, then check
that they return to Findings. Do not permanently purge records for this check.

Bulk workflow changes are atomic on a conflict. Bulk archive jobs are independent:
some may start while others are refused, and the result must explain that.

## 6. Verify browser-local dates

Choose a known date for A and reopen: the deadline should display at the end of
the entering browser's day (11:59 PM presentation). Internally the expiry is the
exclusive next-midnight instant, not literally a stored 11:59 PM timestamp.
From/To filters remain date-only: processing covers local midnight through the
whole final day. There should be one general browser-timezone notice, not cluttered
timezone labels on each field. Other list screens use the same filter convention.
Cross-timezone and DST cases have automated coverage; do not change your system
clock just to perform this walkthrough.

## 7. Verify shared screen improvements

- **Settings:** fills the available content width; mobile controls wrap without
  overflowing the page.
- **Documents → Preview:** expands inline beneath its row, toggles closed, allows
  one preview at a time, and scrolls long text. Closing returns focus to its trigger.
  Permissions and lifecycle actions remain role-dependent. Error/retry cases use
  controlled browser fixtures in automated acceptance, not intentional server damage.
- Successful archive/restore notices clear after **10 visible seconds**, pausing
  during hover/focus, hidden tabs or off-screen display. Dismiss remains available.
  Errors/warnings remain for manual attention. Copy-ID success uses three seconds.

## 8. Verify two-user conflict handling

Use **different Chrome profiles**, or normal plus Incognito with two different
organization-member accounts. Two ordinary tabs usually share the same login and
do not prove two-user behavior. Accounts must already be provisioned; use no
real organization data.

1. Both users select the same organization and open A's Workflow **before either saves**.
2. User 1 changes a field with rationale and saves.
3. User 2 submits the older draft. Expect a conflict/reload message, not a silent overwrite.
4. User 2's draft should remain available; explicitly reload latest state/history,
   review the changes and choose whether to submit again. No automatic write retry.
5. With an existing viewer account, inspect workflow/history: no write controls.

Do not remove/deactivate your own only admin to test access revocation. Precise
lock-wait races and bulk rollback are better proven by the PostgreSQL tests than
by trying to time clicks. Open browser lists are not real-time organization locks:
other users' changes may require reload. Previously committed jobs are not
retroactively cancelled by later role changes.

## Automated evidence and limits

- **25 October:** 1,203 full PostgreSQL tests, warnings as errors; migrations and
  lifecycle/permission races. This was not rerun for the dependency-only update.
- **26 October:** 367 frontend tests, lint, TypeScript/production build; 35 workflow
  Chrome checks and 6 grouped Documents checks (different scopes, not 41 equivalent
  checks). Full/production npm audits zero after targeted undici/zod updates.
- Native browser acceptance uses synthetic fixtures and intercepted provider
  responses only. No paid inference, live-AI approval or production/load certification.
- Docker and report-date UI remain Future; imported-finding reconciliation remains
  design-only. See [concurrency limits](MULTIUSER_CONCURRENCY.md) and
  [check-in scope](CHECKIN_PREPARATION.md).
# Empty-organization dashboard check (27 October 2026)

Select an organization with no active assets/findings (for example the empty
Apple organization), then open Dashboard. Overall and all seven domain cards
must show Not assessed with no numeric score or risk tier. Counts remain zero.
Existing layout is preserved. Reload and check a second organization to confirm
tenant isolation. Populated organizations keep their previous baseline scores;
asset-only/partial coverage is not qualified evidence and remains a separate task.


## Migration 0050: reviewed native suppression and clear

Use an isolated test organization and native Nessus test file. Do not use
production evidence to create test mutations. Requires the matching backend,
worker and frontend build after migration 0050 activation.

1. Import native Nessus and review every retained observation's scanner/canonical
   asset identity as an organization admin. A generic source label, declaration
   or verification note must not bypass this review.
2. Record the Finding ID, workflow/history, filtered list total and Dashboard
   baseline. Open row Suppress, verify that it names the exact target/status/
   plugin/service, and try submitting without rationale or acknowledgment: blocked.
3. Submit with both. Confirm the row/filtered total/facets/top issues exclude it,
   workflow fields are preserved and Dashboard reports the suppressed count apart
   from verified exclusions. While the saved Dashboard refresh is queued/running,
   it must not display an older score as current. Existing reports are unchanged.
4. Open Suppressed findings, inspect decision actor/rationale/time, reload and
   confirm persistence. At 320px, long labels/tool names and the footer must wrap
   without horizontal overflow; keyboard focus/Cancel remain visible.
5. As viewer/auditor, inspect history but verify Clear suppression is unavailable
   and the clear API refuses the role. An auditor may suppress eligible records;
   only an admin may clear. A different organization cannot read or mutate these IDs.
6. As admin, clear the retained record and verify active counts/risk return under
   the existing policy. Archived parents stay archived; purged payloads are not
   recreated. A duplicate/source conflict must explain why restore is blocked.
7. Use two sessions: save one decision, then submit the other's old preview.
   Expect a conflict with its rationale retained and no second effect. During a
   deliberately delayed save, Cancel/Escape/inputs must be disabled.
8. Reimport a similar source. New unreviewed data stays visible; possible
   reappearance history does not grant a trusted mapping or resolution. Source
   purge retains the historical decision. Fresh explicit mapping/reapply updates
   the current source context; different service/asset/namespace does not inherit it.
9. For an isolated transport test, drop/replace the response after a committed
   decision and retry. Exactly one durable decision must exist for the request ID.
   No action claims a submitted operation was cancelled by closing its dialog.

These are feature checks, not pilot, production, model-quality or SaaS acceptance.
See [release review](SUPPRESSION_RELEASE_REVIEW.md) for automated evidence.

### Multiple retained suppression payloads

If a standing suppression was explicitly reapplied after archiving an older
upload, restoring that older upload can leave multiple hidden payloads with the
same reviewed identity. **Clear suppression** must refuse this conflict. Archive
the additional retained source or resolve its canonical conflict before retrying.
Clearing never silently publishes both. After clearing, attempting to restore an
older conflicting payload must fail safely while retaining its data/history;
this also applies when its source asset differs through a reviewed alias.
