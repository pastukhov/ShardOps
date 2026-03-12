import { CSSProperties, FormEvent, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import {
  cancelGoal,
  createTask,
  getGoal,
  listAllTasks,
  pauseGoal,
  resumeGoal,
  runDemoBatch,
  runDemoExecutorStep,
  runDemoPlanner,
} from "../lib/api/endpoints";
import { DemoExecuteResponse, DemoPlanResponse, DemoRunResponse, Task, TaskStatus } from "../lib/api/types";
import { formatDateTime, formatRelativePercent, titleCase } from "../lib/format";

const boardStatuses: TaskStatus[] = [
  "todo",
  "planned",
  "in_progress",
  "blocked",
  "done",
  "failed",
];

interface TaskFormState {
  title: string;
  description: string;
  priority: number;
}

const initialTaskFormState: TaskFormState = {
  title: "",
  description: "",
  priority: 50,
};

export function GoalDetailsPage() {
  const { goalId } = useParams();
  const queryClient = useQueryClient();
  const [taskForm, setTaskForm] = useState<TaskFormState>(initialTaskFormState);
  const [actionError, setActionError] = useState<string | null>(null);
  const [demoSummary, setDemoSummary] = useState<string | null>(null);

  const goalQuery = useQuery({
    queryKey: ["goal", goalId],
    queryFn: () => getGoal(goalId!),
    enabled: Boolean(goalId),
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks", "goal", goalId],
    queryFn: () => listAllTasks({ goalId }),
    enabled: Boolean(goalId),
  });

  const goalActionMutation = useMutation({
    mutationFn: (action: "pause" | "resume" | "cancel") => {
      if (!goalId) {
        throw new Error("Goal id is missing");
      }
      if (action === "pause") {
        return pauseGoal(goalId);
      }
      if (action === "resume") {
        return resumeGoal(goalId);
      }
      return cancelGoal(goalId);
    },
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["goal", goalId] });
      queryClient.invalidateQueries({ queryKey: ["goals"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "goal", goalId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const createTaskMutation = useMutation({
    mutationFn: () => {
      if (!goalId) {
        throw new Error("Goal id is missing");
      }
      return createTask({
        goal_id: goalId,
        title: taskForm.title,
        description: taskForm.description,
        priority: taskForm.priority,
        task_type: "implementation",
        risk_level: "safe",
        depends_on: [],
        metadata_json: {},
      });
    },
    onSuccess: () => {
      setActionError(null);
      setTaskForm(initialTaskFormState);
      queryClient.invalidateQueries({ queryKey: ["tasks", "goal", goalId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const demoPlannerMutation = useMutation({
    mutationFn: () => {
      if (!goalId) {
        throw new Error("Goal id is missing");
      }
      return runDemoPlanner(goalId);
    },
    onSuccess: (response: DemoPlanResponse) => {
      setActionError(null);
      setDemoSummary(
        `Planner created ${response.created_tasks.length} task(s) and moved goal to ${titleCase(response.goal_status)}.`
      );
      invalidateGoalQueries(queryClient, goalId);
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const demoStepMutation = useMutation({
    mutationFn: () => {
      if (!goalId) {
        throw new Error("Goal id is missing");
      }
      return runDemoExecutorStep(goalId);
    },
    onSuccess: (response: DemoExecuteResponse) => {
      setActionError(null);
      setDemoSummary(
        response.outcome === "idle"
          ? "Executor reached idle state. No runnable tasks remain right now."
          : `Executor outcome: ${titleCase(response.outcome.replaceAll("_", " "))}. Queue remaining: ${response.queue_remaining}.`
      );
      invalidateGoalQueries(queryClient, goalId);
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const demoBatchMutation = useMutation({
    mutationFn: () => {
      if (!goalId) {
        throw new Error("Goal id is missing");
      }
      return runDemoBatch(goalId, 5);
    },
    onSuccess: (response: DemoRunResponse) => {
      setActionError(null);
      setDemoSummary(
        `Batch executed ${response.steps.length} step(s). Goal is ${titleCase(response.goal_status)}${response.idle_reached ? " and queue is idle." : "."}`
      );
      invalidateGoalQueries(queryClient, goalId);
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const boardByStatus = useMemo(() => {
    const map = new Map<TaskStatus, Task[]>();
    for (const status of boardStatuses) {
      map.set(status, []);
    }
    for (const task of tasksQuery.data?.items ?? []) {
      const items = map.get(task.status);
      if (items) {
        items.push(task);
      }
    }
    return map;
  }, [tasksQuery.data?.items]);

  const nestedTasks = useMemo(() => {
    const tasks = tasksQuery.data?.items ?? [];
    const byParent = new Map<string | null, Task[]>();
    for (const task of tasks) {
      const key = task.parent_task_id ?? null;
      const siblings = byParent.get(key) ?? [];
      siblings.push(task);
      byParent.set(key, siblings);
    }
    for (const siblings of byParent.values()) {
      siblings.sort((left, right) => right.priority - left.priority);
    }
    return byParent;
  }, [tasksQuery.data?.items]);

  if (!goalId) {
    return (
      <StatePanel title="Missing goal id" description="Open this page from a goal link.">
        <Link to="/" className="ghost-button">
          Back to goals
        </Link>
      </StatePanel>
    );
  }

  if (goalQuery.isLoading || tasksQuery.isLoading) {
    return (
      <StatePanel title="Loading goal" description="Fetching goal state and task tree.">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (goalQuery.error || tasksQuery.error || !goalQuery.data) {
    return (
      <StatePanel
        title="Goal view failed"
        description={goalQuery.error?.message ?? tasksQuery.error?.message ?? "Goal not found"}
      >
        <button
          type="button"
          className="ghost-button"
          onClick={() => {
            queryClient.invalidateQueries({ queryKey: ["goal", goalId] });
            queryClient.invalidateQueries({ queryKey: ["tasks", "goal", goalId] });
          }}
        >
          Retry
        </button>
      </StatePanel>
    );
  }

  const goal = goalQuery.data;
  const tasks = tasksQuery.data?.items ?? [];
  const doneCount = tasks.filter((task) => task.status === "done").length;
  const progress = tasks.length > 0 ? (doneCount / tasks.length) * 100 : 0;

  function handleCreateTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    createTaskMutation.mutate();
  }

  return (
    <>
      <PageHeader
        eyebrow="Goal Details"
        title={goal.title}
        description={goal.description}
        actions={
          <div className="stacked-actions">
            {goal.status === "active" ? (
              <button
                type="button"
                className="ghost-button"
                onClick={() => goalActionMutation.mutate("pause")}
                disabled={goalActionMutation.isPending}
              >
                Pause goal
              </button>
            ) : null}
            {goal.status === "paused" || goal.status === "planning" ? (
              <button
                type="button"
                className="primary-button"
                onClick={() => goalActionMutation.mutate("resume")}
                disabled={goalActionMutation.isPending}
              >
                {goal.status === "planning" ? "Activate goal" : "Resume goal"}
              </button>
            ) : null}
            {goal.status !== "done" && goal.status !== "canceled" ? (
              <button
                type="button"
                className="danger-button"
                onClick={() => goalActionMutation.mutate("cancel")}
                disabled={goalActionMutation.isPending}
              >
                Cancel goal
              </button>
            ) : null}
          </div>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>{tasks.length}</strong>
            <span>Total tasks</span>
          </div>
          <div>
            <strong>{formatRelativePercent(progress)}</strong>
            <span>Completion</span>
          </div>
          <div>
            <strong>{tasks.filter((task) => task.approval_status === "pending").length}</strong>
            <span>Awaiting approval</span>
          </div>
          <div>
            <strong>{formatDateTime(goal.last_activity_at ?? goal.updated_at)}</strong>
            <span>Last activity</span>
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
              <p className="eyebrow">Telemetry</p>
              <h2>Goal summary</h2>
            </div>
            <StatusPill value={goal.status} />
          </div>
          <dl className="detail-list">
            <div>
              <dt>Created by</dt>
              <dd>{goal.created_by ?? "unknown"}</dd>
            </div>
            <div>
              <dt>Paused flag</dt>
              <dd>{goal.paused ? "true" : "false"}</dd>
            </div>
            <div>
              <dt>Updated at</dt>
              <dd>{formatDateTime(goal.updated_at)}</dd>
            </div>
            <div>
              <dt>Status label</dt>
              <dd>{titleCase(goal.status)}</dd>
            </div>
            <div>
              <dt>Demo controls</dt>
              <dd>{tasks.length === 0 ? "Ready for planning" : "Ready for execution"}</dd>
            </div>
          </dl>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Operator action</p>
              <h2>Add a top-level task</h2>
            </div>
          </div>
          <form className="control-form compact-form" onSubmit={handleCreateTask}>
            <label>
              <span>Title</span>
              <input
                value={taskForm.title}
                onChange={(event) =>
                  setTaskForm((current) => ({ ...current, title: event.target.value }))
                }
                required
              />
            </label>
            <label>
              <span>Description</span>
              <textarea
                rows={3}
                value={taskForm.description}
                onChange={(event) =>
                  setTaskForm((current) => ({
                    ...current,
                    description: event.target.value,
                  }))
                }
                required
              />
            </label>
            <label>
              <span>Priority</span>
              <input
                type="number"
                min={0}
                max={100}
                value={taskForm.priority}
                onChange={(event) =>
                  setTaskForm((current) => ({
                    ...current,
                    priority: Number(event.target.value),
                  }))
                }
              />
            </label>
            <button
              type="submit"
              className="primary-button"
              disabled={createTaskMutation.isPending}
            >
              {createTaskMutation.isPending ? "Adding..." : "Create task"}
            </button>
          </form>
        </article>
      </section>

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Phase 4</p>
              <h2>Demo flow controls</h2>
            </div>
          </div>
          <div className="stacked-actions">
            <button
              type="button"
              className="primary-button"
              onClick={() => demoPlannerMutation.mutate()}
              disabled={demoPlannerMutation.isPending || tasks.length > 0}
            >
              {demoPlannerMutation.isPending ? "Planning..." : "Run planner stub"}
            </button>
            <button
              type="button"
              className="ghost-button"
              onClick={() => demoStepMutation.mutate()}
              disabled={demoStepMutation.isPending || tasks.length === 0}
            >
              {demoStepMutation.isPending ? "Executing..." : "Run executor step"}
            </button>
            <button
              type="button"
              className="ghost-button"
              onClick={() => demoBatchMutation.mutate()}
              disabled={demoBatchMutation.isPending || tasks.length === 0}
            >
              {demoBatchMutation.isPending ? "Running..." : "Run 5-step demo batch"}
            </button>
          </div>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Latest demo update</p>
              <h2>Execution summary</h2>
            </div>
          </div>
          <div className="placeholder-copy">
            {demoSummary ?? "Run the planner stub first, then execute single steps or a short batch."}
          </div>
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Board</p>
            <h2>Task lanes</h2>
          </div>
        </div>
        <div className="board-grid">
          {boardStatuses.map((status) => (
            <div className="board-column" key={status}>
              <div className="board-column-header">
                <StatusPill value={status} />
                <span>{boardByStatus.get(status)?.length ?? 0}</span>
              </div>
              <div className="board-column-body">
                {(boardByStatus.get(status) ?? []).map((task) => (
                  <Link className="board-card" key={task.id} to={`/tasks/${task.id}`}>
                    <strong>{task.title}</strong>
                    <span>{task.description}</span>
                    <small>Priority {task.priority}</small>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Hierarchy</p>
            <h2>Task tree</h2>
          </div>
        </div>
        {tasks.length > 0 ? (
          <div className="tree-root">{renderTaskTree(nestedTasks, null)}</div>
        ) : (
          <div className="placeholder-copy">No tasks for this goal yet.</div>
        )}
      </section>
    </>
  );
}

function invalidateGoalQueries(queryClient: ReturnType<typeof useQueryClient>, goalId: string) {
  queryClient.invalidateQueries({ queryKey: ["goal", goalId] });
  queryClient.invalidateQueries({ queryKey: ["goals"] });
  queryClient.invalidateQueries({ queryKey: ["tasks", "goal", goalId] });
  queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
  queryClient.invalidateQueries({ queryKey: ["approvals"] });
}

function renderTaskTree(tasksByParent: Map<string | null, Task[]>, parentId: string | null, depth = 0) {
  const tasks = tasksByParent.get(parentId) ?? [];
  return tasks.map((task) => (
    <div className="tree-node" key={task.id} style={{ "--depth": depth } as CSSProperties}>
      <Link className="tree-card" to={`/tasks/${task.id}`}>
        <div className="tree-card-topline">
          <strong>{task.title}</strong>
          <StatusPill value={task.status} />
        </div>
        <span>{task.description}</span>
      </Link>
      {renderTaskTree(tasksByParent, task.id, depth + 1)}
    </div>
  ));
}
