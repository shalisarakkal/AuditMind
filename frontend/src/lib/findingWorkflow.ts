export const WORKFLOW_LABELS = { open: "Open", accepted_risk: "Accepted risk", mitigated: "Mitigated", resolved: "Resolved", false_positive: "False positive" };
export type WorkflowStatus = keyof typeof WORKFLOW_LABELS;
const ALLOWED_TRANSITIONS: Record<WorkflowStatus, WorkflowStatus[]> = {
  open: ["accepted_risk", "mitigated", "resolved", "false_positive"],
  accepted_risk: ["open", "false_positive"],
  mitigated: ["open", "accepted_risk", "false_positive"],
  resolved: ["open"],
  false_positive: ["open"],
};
export function transitionReason(from: WorkflowStatus, to: WorkflowStatus, proofApproved: boolean, hasObservation: boolean, bulk: boolean, proofBlockedReason?: string | null) {
  if (from === to) return null;
  if (!ALLOWED_TRANSITIONS[from].includes(to)) return `A ${WORKFLOW_LABELS[from]} finding cannot transition directly to ${WORKFLOW_LABELS[to]}.`;
  if ((to === "mitigated" || to === "resolved") && !proofApproved) return proofBlockedReason || `${WORKFLOW_LABELS[to]} requires current administrator-approved remediation proof and its evidence reference.`;
  if (["mitigated", "resolved", "false_positive"].includes(from) && to === "open") {
    if (bulk) return "Reopen findings individually and select each triggering source observation.";
    if (!hasObservation) return "Select a source observation recorded after this finding was closed.";
  }
  return null;
}
export type Workflow = DeadlineMetadata & { finding_id: string; status: WorkflowStatus; version: number; assignee_id: string | null; assignee_available: boolean; assignee_label?: string | null; due_date: string | null; risk_review_date: string | null; updated_at: string | null; last_closed_at?: string | null; latest_rationale?: SavedWorkflowNote | null; latest_verification?: SavedWorkflowNote | null };
export type WorkflowTransition = { evidence_reference?: string; proof_version?: number; proof_review_state?: string; proof_observed_at?: string; triggering_observation?: { id: string; source: string; recorded_at: string; observed_at: string | null; scan_id: string | null; import_id: string } };
export type WorkflowHistory = { id: string; actor_label: string; version: number; before: Record<string, string | null>; after: Record<string, string | null> & { transition?: WorkflowTransition }; rationale: string; verification: string | null; created_at: string; before_assignee_label?: string | null; after_assignee_label?: string | null };
export const WORKFLOW_OPTIONS = Object.entries(WORKFLOW_LABELS).map(([value, label]) => ({ value, label }));
export type SavedWorkflowNote = { text: string; actor_label: string; created_at: string };
export type DeadlineMetadata = { due_timezone?: string | null; due_expires_at?: string | null; risk_review_timezone?: string | null; risk_review_expires_at?: string | null };
export function browserTimezone(): string | null {
  try { return Intl.DateTimeFormat().resolvedOptions().timeZone || null; } catch { return null; }
}
export function formatDeadline(day: string | null | undefined, expiry: string | null | undefined) {
  if (!day) return "Not set";
  return expiry ? new Date(new Date(expiry).getTime() - 1).toLocaleString(undefined, { year:"numeric", month:"short", day:"numeric", hour:"numeric", minute:"2-digit" }) : day;
}
export function changedWorkflowFields(entry: WorkflowHistory) {
  return ["status", "assignee_id", "due_date", "risk_review_date"].filter(key => {
    if (key.endsWith("_date")) return historyValue(entry,"before",key) !== historyValue(entry,"after",key);
    if ((entry.before[key] ?? null) !== (entry.after[key] ?? null)) return true;
    return false;
  });
}
export function historyValue(entry: WorkflowHistory, side: "before" | "after", key: string) {
  const value = entry[side][key];
  if (key === "assignee_id") return value ? entry[`${side}_assignee_label`] || "Former/unavailable assignee" : "Unassigned";
  if (key === "status" && value && value in WORKFLOW_LABELS) return WORKFLOW_LABELS[value as WorkflowStatus];
  if (key.endsWith("_date")) return formatDeadline(value, entry[side][`${key.slice(0,-5)}_expires_at`]);
  return value || "Not set";
}
