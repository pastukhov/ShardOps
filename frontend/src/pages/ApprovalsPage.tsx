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
import { useI18n } from "../lib/i18n";
import { ApprovalStatus } from "../lib/api/types";
import { formatDateTime } from "../lib/format";

const approvalFilters: Array<ApprovalStatus | "all"> = ["all", "pending", "approved", "rejected"];

export function ApprovalsPage() {
  const { language, t } = useI18n();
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
        eyebrow={t("approvals.eyebrow")}
        title={t("approvals.title")}
        description={t("approvals.description")}
        actions={
          <div className="control-form compact-form">
            <label>
              <span>{t("approvals.resolvedBy")}</span>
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
              {value === "all" ? t("common.all") : t(`status.${value}`)}
            </button>
          ))}
        </div>
      </PageHeader>

      {actionError ? (
        <StatePanel title={t("approvals.actionFailed")} description={actionError}>
          <button type="button" className="ghost-button" onClick={() => setActionError(null)}>
            {t("common.dismiss")}
          </button>
        </StatePanel>
      ) : null}

      {approvalsQuery.isLoading || tasksQuery.isLoading ? (
        <StatePanel title={t("approvals.loadingTitle")} description={t("approvals.loadingDescription")}>
          <div className="loading-bar" />
        </StatePanel>
      ) : null}

      {approvalsQuery.error || tasksQuery.error ? (
        <StatePanel
          title={t("approvals.errorTitle")}
          description={approvalsQuery.error?.message ?? tasksQuery.error?.message ?? t("approvals.errorFallback")}
        >
          <button
            type="button"
            className="ghost-button"
            onClick={() => {
              queryClient.invalidateQueries({ queryKey: ["approvals"] });
              queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
            }}
          >
            {t("common.retry")}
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
                    <span className="microcopy">{formatDateTime(request.created_at, language, t("common.noSignal"))}</span>
                  </div>
                  <div>
                    <h3>{task?.title ?? t("approvals.taskUnavailable")}</h3>
                    <p>{request.reason}</p>
                  </div>
                  <dl className="detail-list dense-list">
                    <div>
                      <dt>{t("approvals.requestedAction")}</dt>
                      <dd>{request.requested_action}</dd>
                    </div>
                    <div>
                      <dt>{t("approvals.task")}</dt>
                      <dd>
                        <Link className="inline-link" to={`/tasks/${request.task_id}`}>
                          {request.task_id}
                        </Link>
                      </dd>
                    </div>
                    <div>
                      <dt>{t("approvals.resolvedBy")}</dt>
                      <dd>{request.resolved_by ?? t("common.pending")}</dd>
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
                        {t("approvals.approve")}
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
                        {t("approvals.reject")}
                      </button>
                    </div>
                  ) : (
                    <div className="microcopy">
                      {t("approvals.resolvedAt", {
                        value: formatDateTime(request.resolved_at, language, t("common.noSignal")),
                      })}
                    </div>
                  )}
                </article>
              );
            })}
          </section>
        ) : (
          <StatePanel
            title={t("approvals.clearTitle")}
            description={t("approvals.clearDescription")}
          >
            <Link className="ghost-button" to="/">
              {t("common.backToGoals")}
            </Link>
          </StatePanel>
        )
      ) : null}
    </>
  );
}
