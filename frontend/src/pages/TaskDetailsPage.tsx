import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import {
  cancelTask,
  getTask,
  getTaskContext,
  retryTask,
} from "../lib/api/endpoints";
import { useI18n } from "../lib/i18n";
import { formatDateTime } from "../lib/format";

export function TaskDetailsPage() {
  const { language, t } = useI18n();
  const { taskId } = useParams();
  const queryClient = useQueryClient();
  const [actionError, setActionError] = useState<string | null>(null);

  const taskQuery = useQuery({
    queryKey: ["task", taskId],
    queryFn: () => getTask(taskId!),
    enabled: Boolean(taskId),
  });

  const contextQuery = useQuery({
    queryKey: ["task", taskId, "context"],
    queryFn: () => getTaskContext(taskId!),
    enabled: Boolean(taskId),
  });

  const taskActionMutation = useMutation({
    mutationFn: (action: "retry" | "cancel") => {
      if (!taskId) {
        throw new Error("Task id is missing");
      }
      if (action === "retry") {
        return retryTask(taskId);
      }
      return cancelTask(taskId);
    },
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["task", taskId] });
      queryClient.invalidateQueries({ queryKey: ["task", taskId, "context"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "goal"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  if (!taskId) {
    return (
      <StatePanel title={t("taskDetails.missingTitle")} description={t("taskDetails.missingDescription")}>
        <Link className="ghost-button" to="/">
          {t("common.backToGoals")}
        </Link>
      </StatePanel>
    );
  }

  if (taskQuery.isLoading || contextQuery.isLoading) {
    return (
      <StatePanel title={t("taskDetails.loadingTitle")} description={t("taskDetails.loadingDescription")}>
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (taskQuery.error || contextQuery.error || !taskQuery.data || !contextQuery.data) {
    return (
      <StatePanel
        title={t("taskDetails.errorTitle")}
        description={taskQuery.error?.message ?? contextQuery.error?.message ?? t("taskDetails.errorFallback")}
      >
        <button
          type="button"
          className="ghost-button"
          onClick={() => {
            queryClient.invalidateQueries({ queryKey: ["task", taskId] });
            queryClient.invalidateQueries({ queryKey: ["task", taskId, "context"] });
          }}
        >
          {t("common.retry")}
        </button>
      </StatePanel>
    );
  }

  const task = taskQuery.data;
  const context = contextQuery.data;

  return (
    <>
      <PageHeader
        eyebrow={t("taskDetails.eyebrow")}
        title={task.title}
        description={task.description}
        actions={
          <div className="stacked-actions">
            {(task.status === "failed" || task.status === "blocked") ? (
              <button
                type="button"
                className="primary-button"
                onClick={() => taskActionMutation.mutate("retry")}
                disabled={taskActionMutation.isPending}
              >
                {t("taskDetails.retryTask")}
              </button>
            ) : null}
            {["planned", "todo", "blocked"].includes(task.status) ? (
              <button
                type="button"
                className="danger-button"
                onClick={() => taskActionMutation.mutate("cancel")}
                disabled={taskActionMutation.isPending}
              >
                {t("taskDetails.cancelTask")}
              </button>
            ) : null}
            <Link className="ghost-button" to={`/goals/${task.goal_id}`}>
              {t("taskDetails.openGoal")}
            </Link>
          </div>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>{t(`taskType.${task.task_type}`)}</strong>
            <span>{t("taskDetails.taskType")}</span>
          </div>
          <div>
            <strong>{task.priority}</strong>
            <span>{t("taskDetails.priority")}</span>
          </div>
          <div>
            <strong>{t(`risk.${task.risk_level}`)}</strong>
            <span>{t("taskDetails.risk")}</span>
          </div>
          <div>
            <strong>{task.retry_count}/{task.max_retries}</strong>
            <span>{t("taskDetails.retries")}</span>
          </div>
        </div>
      </PageHeader>

      {actionError ? (
        <StatePanel title={t("taskDetails.actionFailed")} description={actionError}>
          <button type="button" className="ghost-button" onClick={() => setActionError(null)}>
            {t("common.dismiss")}
          </button>
        </StatePanel>
      ) : null}

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.state")}</p>
              <h2>{t("taskDetails.executionSnapshot")}</h2>
            </div>
            <StatusPill value={task.status} />
          </div>
          <dl className="detail-list">
            <div>
              <dt>{t("taskDetails.approval")}</dt>
              <dd>{task.approval_status ? t(`status.${task.approval_status}`) : t("common.none")}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.leaseUntil")}</dt>
              <dd>{formatDateTime(task.lease_until, language, t("common.noSignal"))}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.started")}</dt>
              <dd>{formatDateTime(task.started_at, language, t("common.noSignal"))}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.finished")}</dt>
              <dd>{formatDateTime(task.finished_at, language, t("common.noSignal"))}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.blockedReason")}</dt>
              <dd>{task.blocked_reason ?? t("taskDetails.noBlockRecorded")}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.resultSummary")}</dt>
              <dd>{task.result_summary ?? t("taskDetails.noResultSummary")}</dd>
            </div>
          </dl>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.context")}</p>
              <h2>{t("taskDetails.goalLinkage")}</h2>
            </div>
          </div>
          <dl className="detail-list">
            <div>
              <dt>{t("taskDetails.goal")}</dt>
              <dd>
                <Link className="inline-link" to={`/goals/${context.goal.id}`}>
                  {context.goal.title}
                </Link>
              </dd>
            </div>
            <div>
              <dt>{t("taskDetails.goalSummary")}</dt>
              <dd>{context.goal.summary}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.needsApproval")}</dt>
              <dd>{context.approval.needs_approval ? t("common.true") : t("common.false")}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.approvalStatus")}</dt>
              <dd>{context.approval.status ? t(`status.${context.approval.status}`) : t("common.none")}</dd>
            </div>
          </dl>
        </article>
      </section>

      <section className="three-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.dependencies")}</p>
              <h2>{t("taskDetails.prerequisites")}</h2>
            </div>
          </div>
          {context.dependencies.length > 0 ? (
            <div className="stack-list">
              {context.dependencies.map((dependency) => (
                <div className="stack-card" key={dependency.task_id}>
                  <Link className="inline-link" to={`/tasks/${dependency.task_id}`}>
                    {dependency.summary}
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noDependencies")}</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.artifacts")}</p>
              <h2>{t("taskDetails.outputs")}</h2>
            </div>
          </div>
          {context.artifacts.length > 0 ? (
            <div className="stack-list">
              {context.artifacts.map((artifact) => (
                <div className="stack-card" key={artifact.id}>
                  <strong>{t(`artifactType.${artifact.type}`)}</strong>
                  <span>{artifact.summary}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noArtifacts")}</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.logs")}</p>
              <h2>{t("taskDetails.recentExecutionNotes")}</h2>
            </div>
          </div>
          {context.recent_logs_summary.length > 0 ? (
            <div className="log-feed">
              {context.recent_logs_summary.map((line) => (
                <div className="log-line" key={line}>
                  {line}
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noLogs")}</div>
          )}
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("taskDetails.constraints")}</p>
            <h2>{t("taskDetails.executionGuidance")}</h2>
          </div>
        </div>
        {context.constraints.length > 0 ? (
          <div className="constraint-chips">
            {context.constraints.map((constraint) => (
              <span className="constraint-chip" key={constraint}>
                {constraint}
              </span>
            ))}
          </div>
        ) : (
          <div className="placeholder-copy">{t("taskDetails.noConstraints")}</div>
        )}
      </section>
    </>
  );
}
