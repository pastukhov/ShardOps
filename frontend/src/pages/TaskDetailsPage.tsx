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
import { formatDateTime, titleCase } from "../lib/format";

export function TaskDetailsPage() {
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
      <StatePanel title="Missing task id" description="Open a task from goal or approval views.">
        <Link className="ghost-button" to="/">
          Back to goals
        </Link>
      </StatePanel>
    );
  }

  if (taskQuery.isLoading || contextQuery.isLoading) {
    return (
      <StatePanel title="Loading task details" description="Fetching task and execution context.">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (taskQuery.error || contextQuery.error || !taskQuery.data || !contextQuery.data) {
    return (
      <StatePanel
        title="Task details unavailable"
        description={taskQuery.error?.message ?? contextQuery.error?.message ?? "Task not found"}
      >
        <button
          type="button"
          className="ghost-button"
          onClick={() => {
            queryClient.invalidateQueries({ queryKey: ["task", taskId] });
            queryClient.invalidateQueries({ queryKey: ["task", taskId, "context"] });
          }}
        >
          Retry
        </button>
      </StatePanel>
    );
  }

  const task = taskQuery.data;
  const context = contextQuery.data;

  return (
    <>
      <PageHeader
        eyebrow="Task Details"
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
                Retry task
              </button>
            ) : null}
            {["planned", "todo", "blocked"].includes(task.status) ? (
              <button
                type="button"
                className="danger-button"
                onClick={() => taskActionMutation.mutate("cancel")}
                disabled={taskActionMutation.isPending}
              >
                Cancel task
              </button>
            ) : null}
            <Link className="ghost-button" to={`/goals/${task.goal_id}`}>
              Open goal
            </Link>
          </div>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>{titleCase(task.task_type)}</strong>
            <span>Task type</span>
          </div>
          <div>
            <strong>{task.priority}</strong>
            <span>Priority</span>
          </div>
          <div>
            <strong>{titleCase(task.risk_level)}</strong>
            <span>Risk</span>
          </div>
          <div>
            <strong>{task.retry_count}/{task.max_retries}</strong>
            <span>Retries</span>
          </div>
        </div>
      </PageHeader>

      {actionError ? (
        <StatePanel title="Last operator action failed" description={actionError}>
          <button type="button" className="ghost-button" onClick={() => setActionError(null)}>
            Dismiss
          </button>
        </StatePanel>
      ) : null}

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">State</p>
              <h2>Execution snapshot</h2>
            </div>
            <StatusPill value={task.status} />
          </div>
          <dl className="detail-list">
            <div>
              <dt>Approval</dt>
              <dd>{titleCase(task.approval_status ?? "none")}</dd>
            </div>
            <div>
              <dt>Lease until</dt>
              <dd>{formatDateTime(task.lease_until)}</dd>
            </div>
            <div>
              <dt>Started</dt>
              <dd>{formatDateTime(task.started_at)}</dd>
            </div>
            <div>
              <dt>Finished</dt>
              <dd>{formatDateTime(task.finished_at)}</dd>
            </div>
            <div>
              <dt>Blocked reason</dt>
              <dd>{task.blocked_reason ?? "No block recorded"}</dd>
            </div>
            <div>
              <dt>Result summary</dt>
              <dd>{task.result_summary ?? "No result summary yet"}</dd>
            </div>
          </dl>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Context</p>
              <h2>Goal linkage</h2>
            </div>
          </div>
          <dl className="detail-list">
            <div>
              <dt>Goal</dt>
              <dd>
                <Link className="inline-link" to={`/goals/${context.goal.id}`}>
                  {context.goal.title}
                </Link>
              </dd>
            </div>
            <div>
              <dt>Goal summary</dt>
              <dd>{context.goal.summary}</dd>
            </div>
            <div>
              <dt>Needs approval</dt>
              <dd>{context.approval.needs_approval ? "true" : "false"}</dd>
            </div>
            <div>
              <dt>Approval status</dt>
              <dd>{titleCase(context.approval.status ?? "none")}</dd>
            </div>
          </dl>
        </article>
      </section>

      <section className="three-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Dependencies</p>
              <h2>Prerequisites</h2>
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
            <div className="placeholder-copy">No task dependencies.</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Artifacts</p>
              <h2>Outputs</h2>
            </div>
          </div>
          {context.artifacts.length > 0 ? (
            <div className="stack-list">
              {context.artifacts.map((artifact) => (
                <div className="stack-card" key={artifact.id}>
                  <strong>{titleCase(artifact.type)}</strong>
                  <span>{artifact.summary}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">No artifacts attached yet.</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Logs</p>
              <h2>Recent execution notes</h2>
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
            <div className="placeholder-copy">No log lines recorded.</div>
          )}
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Constraints</p>
            <h2>Execution guidance</h2>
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
          <div className="placeholder-copy">No additional constraints on record.</div>
        )}
      </section>
    </>
  );
}
