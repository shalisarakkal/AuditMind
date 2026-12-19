"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/apiClient";
import { formatDeadline } from "@/lib/findingWorkflow";
import type { RiskReviewNotificationPage, UserRole } from "@/lib/types";
import { useApi } from "@/lib/useApi";

export default function RiskReviewNotifications({
  orgId,
  role,
  refreshKey,
  onViewFinding,
}: {
  orgId: string;
  role: UserRole;
  refreshKey: number;
  onViewFinding(findingId: string): void;
}) {
  const path = `/orgs/${orgId}/findings/risk-review-notifications`;
  const [retry, setRetry] = useState(0);
  const [prepared, setPrepared] = useState(false);
  const [refreshing, setRefreshing] = useState(true);
  const [refreshError, setRefreshError] = useState<string | null>(null);
  const notifications = useApi<RiskReviewNotificationPage>(prepared ? path : null);

  useEffect(() => {
    let current = true;
    setPrepared(false);
    setRefreshing(true);
    setRefreshError(null);
    api.post<void>(`${path}/refresh`).then(() => {
      if (current) {
        setPrepared(true);
        setRefreshing(false);
      }
    }).catch((error: Error) => {
      if (current) {
        setRefreshError(error.message);
        setRefreshing(false);
      }
    });
    return () => {
      current = false;
    };
  }, [path, refreshKey, retry]);

  return (
    <section aria-label="Risk acceptance notifications" className="space-y-2 rounded-lg border border-amber-400/30 bg-amber-400/5 p-4">
      <h2 className="text-sm font-semibold text-white">Risk-acceptance review notifications</h2>
      {refreshing && <p role="status" className="text-sm text-white/70">Checking current risk-review deadlines…</p>}
      {refreshError && (
        <p role="alert" className="text-sm text-red-300">
          Could not prepare risk-review notifications: {refreshError}{" "}
          <button type="button" className="text-cyan underline" onClick={() => setRetry(value => value + 1)}>Retry</button>
        </p>
      )}
      {!refreshing && !refreshError && notifications.loading && <p role="status" className="text-sm text-white/70">Loading risk-review notifications…</p>}
      {!refreshing && !refreshError && notifications.error && (
        <p role="alert" className="text-sm text-red-300">
          Could not load risk-review notifications: {notifications.error}{" "}
          <button type="button" className="text-cyan underline" onClick={notifications.reload}>Retry</button>
        </p>
      )}
      {!refreshing && !refreshError && !notifications.loading && !notifications.error && notifications.data && (
        notifications.data.total === 0
          ? <p role="status" className="text-sm text-white/70">No accepted-risk reviews are due within seven days.</p>
          : <>
              <ul className="space-y-2">
                {notifications.data.items.map(item => (
                  <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 text-sm">
                    <span className={item.overdue ? "text-red-300" : "text-amber-200"}>
                      {item.overdue ? "Overdue" : "Due soon"}: {item.finding_label} — review by {formatDeadline(item.risk_review_date, item.review_expires_at)}
                    </span>
                    <button type="button" className="text-cyan underline" onClick={() => onViewFinding(item.finding_id)}>
                      View finding
                    </button>
                  </li>
                ))}
              </ul>
              {role !== "admin" && <p className="text-xs text-white/70">Only an organization admin can change an accepted-risk decision; contact an admin to review it.</p>}
              {notifications.data.total > notifications.data.items.length && (
                <p className="text-xs text-white/70">
                  Showing {notifications.data.items.length} of {notifications.data.total}. Use the risk-review work queues below to see all matching findings.
                </p>
              )}
            </>
      )}
    </section>
  );
}
