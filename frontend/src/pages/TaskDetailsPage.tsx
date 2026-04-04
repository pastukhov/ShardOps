import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { ArtifactsPanel } from "../components/ArtifactsPanel";
import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import { getTask, getTaskContext, listTasks } from "../lib/api/endpoints";
import {
  useApproveTask,
  useRejectTask,
  useRetryTask as useRetryTaskAction,
  useCancelTask as useCancelTaskAction,
  useTaskRuns,
} from "../lib/hooks/useControlPlane";
import { useI18n } from "../lib/i18n";
import { formatDateTime } from "../lib/format";

export function TaskDetailsPage() {
  const { taskId } = useParams();
  const { language } = useI18n();
  const [rejectReason, setRejectReason] = useState("");
  const [showRejectForm, setShowRejectForm] = useState(false);

  const taskQuery = useQuery({
    queryKey: ["task", taskId],
    queryFn: () => getTask(taskId ?? ""),
    enabled: Boolean(taskId),
  });
  const contextQuery = useQuery({
    queryKey: ["task", taskId, "context"],
    queryFn: () => getTaskContext(taskId ?? ""),
    enabled: Boolean(taskId),
  });
  const runsQuery = useTaskRuns(taskId ?? "");
  const relatedTasksQuery = useQuery({
    queryKey: ["task-related", taskId, taskQuery.data?.goal_id],
    queryFn: () => listTasks({ goalId: taskQuery.data?.goal_id }),
    enabled: Boolean(taskId && taskQuery.data?.goal_id),
  });

  const approveMutation = useApproveTask();
  const rejectMutation = useRejectTask();
  const retryMutation = useRetryTaskAction();
  const cancelMutation = useCancelTaskAction();

  const isLoading =
    taskQuery.isLoading || contextQuery.isLoading || runsQuery.isLoading || relatedTasksQuery.isLoading;

  if (!taskId) {
    return (
      <StatePanel title="Missing task id" description="Open a task from the board or goal view.">
        <Link className="ghost-button" to="/tasks">
          Back to tasks
        </Link>
      </StatePanel>
    );
  }

  if (isLoading) {
    return (
      <StatePanel title="Task details" description="Loading task snapshot">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (taskQuery.error || contextQuery.error || !taskQuery.data || !contextQuery.data) {
    return (
      <StatePanel
        title="Task details"
        description={taskQuery.error?.message ?? contextQuery.error?.message ?? "Task not found"}
      >
        <button className="ghost-button" onClick={() => taskQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const task = taskQuery.data;
  const context = contextQuery.data;
  const runs = runsQuery.data?.items ?? [];
  const relatedTasks = relatedTasksQuery.data?.items ?? [];

  const dependencyCards = context.dependencies.map((dependency) => {
    const dependencyTask = relatedTasks.find((item) => item.id === dependency.task_id);
    return {
      ...dependency,
      status: dependencyTask?.status ?? "unknown",
    };
  });

  const canApprove = task.status === "blocked";
  const canRetry = task.status === "failed" || task.status === "blocked";
  const canCancel = ["new", "planned", "ready", "blocked"].includes(task.status);

  return (
    <>
      <PageHeader
        eyebrow="Task Details"
        title={task.title}
        description={task.description}
        actions={
          <div className="stacked-actions">
            {canApprove ? (
              <button
                className="primary-button"
                onClick={() => approveMutation.mutate({ id: task.id, note: "Approved from UI" })}
                type="button"
              >
                Approve
              </button>
            ) : null}
            {canApprove ? (
              <button
                className="ghost-button"
                onClick={() => setShowRejectForm((value) => !value)}
                type="button"
              >
                Reject
              </button>
            ) : null}
            {canRetry ? (
              <button
                className="ghost-button"
                onClick={() => retryMutation.mutate({ id: task.id })}
                type="button"
              >
                Retry
              </button>
            ) : null}
            {canCancel ? (
              <button
                className="danger-button"
                onClick={() => cancelMutation.mutate({ id: task.id })}
                type="button"
              >
                Cancel
              </button>
            ) : null}
          </div>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>
              <StatusPill value={task.status} />
            </strong>
            <span>Status</span>
          </div>
          <div>
            <strong>{task.priority}</strong>
            <span>Priority</span>
          </div>
          <div>
            <strong>{task.assigned_agent_id ?? "Unassigned"}</strong>
            <span>Assigned agent</span>
          </div>
          <div>
            <strong>{task.retry_count}/{task.max_retries}</strong>
            <span>Retries</span>
          </div>
        </div>
      </PageHeader>

      {showRejectForm ? (
        <section className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Review</p>
              <h2>Reject task</h2>
            </div>
          </div>
          <label className="search-field">
            <span>Reason</span>
            <textarea
              aria-label="Reject reason"
              value={rejectReason}
              onChange={(event) => setRejectReason(event.target.value)}
              rows={4}
            />
          </label>
          <div className="split-actions">
            <button
              className="danger-button"
              disabled={!rejectReason}
              onClick={() => rejectMutation.mutate({ id: task.id, reason: rejectReason })}
              type="button"
            >
              Confirm reject
            </button>
            <button className="ghost-button" onClick={() => setShowRejectForm(false)} type="button">
              Close
            </button>
          </div>
        </section>
      ) : null}

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Criteria</p>
              <h2>Acceptance criteria</h2>
            </div>
          </div>
          <p>{task.acceptance_criteria ?? "No acceptance criteria recorded."}</p>
          <p className="eyebrow">Execution summary</p>
          <p>{task.execution_summary ?? task.result_summary ?? "No execution summary yet."}</p>
          <p className="eyebrow">Review state</p>
          <p>{task.blocked_reason ?? task.approval_status ?? "No review state recorded."}</p>
        </article>
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Dependencies</p>
              <h2>Dependency graph</h2>
            </div>
          </div>
          {dependencyCards.length === 0 ? (
            <p className="placeholder-copy">No dependencies</p>
          ) : (
            <ul className="stack-list">
              {dependencyCards.map((dependency) => (
                <li className="inline-card" key={dependency.task_id}>
                  <div>
                    <strong>{dependency.summary}</strong>
                    <p className="microcopy">{dependency.task_id}</p>
                  </div>
                  <StatusPill value={dependency.status} />
                </li>
              ))}
            </ul>
          )}
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Runs</p>
            <h2>Related runs</h2>
          </div>
        </div>
        {runs.length === 0 ? (
          <p className="placeholder-copy">No runs recorded</p>
        ) : (
          <div className="runs-table">
            {runs.map((run) => (
              <Link className="inline-card" key={run.id} to={`/runs/${run.id}`}>
                <div>
                  <strong>Run #{run.run_number}</strong>
                  <p className="microcopy">
                    {formatDateTime(run.started_at, language, "No signal")} →{" "}
                    {formatDateTime(run.finished_at, language, "No signal")}
                  </p>
                </div>
                <StatusPill value={run.status} />
              </Link>
            ))}
          </div>
        )}
      </section>

      <ArtifactsPanel taskId={taskId} title="Artifacts summary" language={language} />
    </>
  );
}
