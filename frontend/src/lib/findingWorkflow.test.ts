import { expect, it } from "vitest";
import { changedWorkflowFields, formatDeadline, transitionReason, type WorkflowHistory } from "./findingWorkflow";

it("formats a saved deadline in local time without timezone/technical detail", () => {
  const expiry="2026-10-25T18:30:00Z";
  const expected=new Date(Date.parse(expiry)-1).toLocaleString(undefined,{year:"numeric",month:"short",day:"numeric",hour:"numeric",minute:"2-digit"});
  expect(formatDeadline("2026-10-25",expiry)).toBe(expected);
  expect(formatDeadline(null,null)).toBe("Not set");
  expect(formatDeadline("2026-10-25",null)).toBe("2026-10-25");
});

it("reports timing changes as deadline changes without exposing timezone metadata", () => {
  const entry={before:{due_date:"2026-10-25",due_timezone:"Asia/Kolkata",due_expires_at:"2026-10-25T18:30:00Z"},
    after:{due_date:"2026-10-25",due_timezone:"UTC",due_expires_at:"2026-10-26T00:00:00Z"}} as unknown as WorkflowHistory;
  expect(changedWorkflowFields(entry)).toEqual(["due_date"]);
  entry.after={...entry.before,due_timezone:"Asia/Calcutta"};
  expect(changedWorkflowFields(entry)).toEqual([]);
});

it("describes invalid workflow transitions and evidence or reopen requirements", () => {
  expect(transitionReason("resolved", "mitigated", true, true, false)).toContain("cannot transition directly");
  expect(transitionReason("open", "resolved", false, true, false)).toContain("administrator-approved remediation proof");
  expect(transitionReason("resolved", "open", true, false, false)).toContain("source observation recorded after");
  expect(transitionReason("resolved", "open", true, false, true)).toContain("individually");
  expect(transitionReason("open", "accepted_risk", true, true, false)).toBeNull();
  expect(transitionReason("accepted_risk", "resolved", true, true, false)).toContain("cannot transition directly");
});
