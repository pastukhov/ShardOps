import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import {
  approveRequest,
  listApprovalRequests,
  listAllTasks,
  rejectRequest,
} from "../lib/api/endpoints";
import { ApprovalStatus } from "../lib/api/types";
import { formatDateTime } from "../lib/format";

const approvalFilters: Array<ApprovalStatus | "all"> = ["all", "pending", "approved", "rejected"];

export function ApprovalsPage() {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<ApprovalStatus | "all">("pending");
  const [resolvedBy, setResolvedBy] = useState("operator-ui");
  const [actionError, setActionError] = useState<string | null>(null);

  const approvalsQuery = useQuery({
    queryKey: ["approvals", filter],
    queryFn: () => listApprovalRequests(filter === "all" ? undefined : filter),
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks", "all"],
    queryFn: () => listAllTasks(),
  });

  const decisionMutation = useMutation({
    mutationFn: ({
      approvalId,
      decision,
    }: {
      approvalId: string;
      decision: "approve" | "reject";
    }) => {
      if (decision === "approve") {
        return approveRequest(approvalId, resolvedBy);
      }
      return rejectRequest(approvalId, resolvedBy);
    },
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const taskMap = useMemo(() => {
    return new Map((tasksQuery.data?.items ?? []).map((task) => [task.id, task]));
  }, [tasksQuery.data?.items]);

  return (
    <>
      <PageHeader
        eyebrow="Approvals"
        title="Resolve manual gates without leaving the operator cockpit."
        description="Pending approvals stay visible with task linkage and one-step decisions. The queue refreshes through TanStack Query invalidation after each action."
        actions={
          <div className="control-form compact-form">
            <label>
              <span>Resolved by</span>
              <input
                value={resolvedBy}
                onChange={(event) => setResolvedBy(event.target.value)}
                placeholder="operator-ui"
              />
            </label>
          </div>
        }
      >
        <div className="filter-row">
          {approvalFilters.map((value) => (
            <button
              key={value}
              type="button"
              className={value === filter ? "filter-pill filter-pill-active" : "filter-pill"}
              onClick={() => setFilter(value)}
            >
              {value}
            </button>
          ))}
        </div>
      </PageHeader>

      {actionError ? (
        <StatePanel title="Last operator action failed" description={actionError}>
          <button type="button" className="ghost-button" onClick={() => setActionError(null)}>
            Dismiss
          </button>
        </StatePanel>
      ) : null}

      {approvalsQuery.isLoading || tasksQuery.isLoading ? (
        <StatePanel title="Loading approvals" description="Pulling current approval queue.">
          <div className="loading-bar" />
        </StatePanel>
      ) : null}

      {approvalsQuery.error || tasksQuery.error ? (
        <StatePanel
          title="Approval queue failed"
          description={approvalsQuery.error?.message ?? tasksQuery.error?.message ?? "Unknown error"}
        >
          <button
            type="button"
            className="ghost-button"
            onClick={() => {
              queryClient.invalidateQueries({ queryKey: ["approvals"] });
              queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
            }}
          >
            Retry
          </button>
        </StatePanel>
      ) : null}

      {!approvalsQuery.isLoading && !approvalsQuery.error ? (
        approvalsQuery.data?.items.length ? (
          <section className="approval-grid">
            {approvalsQuery.data.items.map((request) => {
              const task = taskMap.get(request.task_id);
              return (
                <article className="approval-card" key={request.id}>
                  <div className="goal-card-topline">
                    <StatusPill value={request.status} />
                    <span className="microcopy">{formatDateTime(request.created_at)}</span>
                  </div>
                  <div>
                    <h3>{task?.title ?? "Task unavailable"}</h3>
                    <p>{request.reason}</p>
                  </div>
                  <dl className="detail-list dense-list">
                    <div>
                      <dt>Requested action</dt>
                      <dd>{request.requested_action}</dd>
                    </div>
                    <div>
                      <dt>Task</dt>
                      <dd>
                        <Link className="inline-link" to={`/tasks/${request.task_id}`}>
                          {request.task_id}
                        </Link>
                      </dd>
                    </div>
                    <div>
                      <dt>Resolved by</dt>
                      <dd>{request.resolved_by ?? "Pending"}</dd>
                    </div>
                  </dl>
                  {request.status === "pending" ? (
                    <div className="split-actions">
                      <button
                        type="button"
                        className="primary-button"
                        onClick={() =>
                          decisionMutation.mutate({
                            approvalId: request.id,
                            decision: "approve",
                          })
                        }
                        disabled={decisionMutation.isPending}
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        className="danger-button"
                        onClick={() =>
                          decisionMutation.mutate({
                            approvalId: request.id,
                            decision: "reject",
                          })
                        }
                        disabled={decisionMutation.isPending}
                      >
                        Reject
                      </button>
                    </div>
                  ) : (
                    <div className="microcopy">
                      Resolved at {formatDateTime(request.resolved_at)}
                    </div>
                  )}
                </article>
              );
            })}
          </section>
        ) : (
          <StatePanel
            title="Approval queue is clear"
            description="No approval requests match the selected filter."
          >
            <Link className="ghost-button" to="/">
              Back to goals
            </Link>
          </StatePanel>
        )
      ) : null}
    </>
  );
}
