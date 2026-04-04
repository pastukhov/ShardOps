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
import {
  DemoExecuteResponse,
  DemoMode,
  DemoPlanResponse,
  DemoRunResponse,
  Task,
  TaskStatus,
} from "../lib/api/types";
import { useI18n } from "../lib/i18n";
import { formatDateTime, formatRelativePercent } from "../lib/format";

const boardStatuses: TaskStatus[] = [
  "draft",
  "ready",
  "running",
  "review",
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
  const { language, t } = useI18n();
  const { goalId } = useParams();
  const queryClient = useQueryClient();
  const [taskForm, setTaskForm] = useState<TaskFormState>(initialTaskFormState);
  const [actionError, setActionError] = useState<string | null>(null);
  const [demoSummary, setDemoSummary] = useState<string | null>(null);
  const [demoMode, setDemoMode] = useState<DemoMode>("mixed");
  const [demoBatchSteps, setDemoBatchSteps] = useState(5);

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
        t("goalDetails.plannerSummary", {
          count: response.created_tasks.length,
          status: t(`status.${response.goal_status}`),
        })
      );
      invalidateGoalQueries(queryClient, goalId!);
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
      return runDemoExecutorStep(goalId, demoMode);
    },
    onSuccess: (response: DemoExecuteResponse) => {
      setActionError(null);
      setDemoSummary(formatDemoStepSummary(response, t));
      invalidateGoalQueries(queryClient, goalId!);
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
      return runDemoBatch(goalId, demoBatchSteps, demoMode);
    },
    onSuccess: (response: DemoRunResponse) => {
      setActionError(null);
      setDemoSummary(
        t("goalDetails.batchSummary", {
          count: response.steps.length,
          mode: t(`demoMode.${demoMode}`),
          status: t(`status.${response.goal_status}`),
          idleSuffix: response.idle_reached ? t("goalDetails.idleSuffix") : "",
        })
      );
      invalidateGoalQueries(queryClient, goalId!);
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
      <StatePanel title={t("goalDetails.missingTitle")} description={t("goalDetails.missingDescription")}>
        <Link to="/" className="ghost-button">
          {t("common.backToGoals")}
        </Link>
      </StatePanel>
    );
  }

  if (goalQuery.isLoading || tasksQuery.isLoading) {
    return (
      <StatePanel title={t("goalDetails.loadingTitle")} description={t("goalDetails.loadingDescription")}>
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (goalQuery.error || tasksQuery.error || !goalQuery.data) {
    return (
      <StatePanel
        title={t("goalDetails.errorTitle")}
        description={goalQuery.error?.message ?? tasksQuery.error?.message ?? t("goalDetails.errorFallback")}
      >
        <button
          type="button"
          className="ghost-button"
          onClick={() => {
            queryClient.invalidateQueries({ queryKey: ["goal", goalId] });
            queryClient.invalidateQueries({ queryKey: ["tasks", "goal", goalId] });
          }}
        >
            {t("common.retry")}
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
        eyebrow={t("goalDetails.eyebrow")}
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
                {t("goalDetails.pause")}
              </button>
            ) : null}
            {goal.status === "paused" || goal.status === "planning" ? (
              <button
                type="button"
                className="primary-button"
                onClick={() => goalActionMutation.mutate("resume")}
                disabled={goalActionMutation.isPending}
              >
                {goal.status === "planning" ? t("goalDetails.activate") : t("goalDetails.resume")}
              </button>
            ) : null}
            {goal.status !== "done" && goal.status !== "canceled" ? (
              <button
                type="button"
                className="danger-button"
                onClick={() => goalActionMutation.mutate("cancel")}
                disabled={goalActionMutation.isPending}
              >
                {t("goalDetails.cancel")}
              </button>
            ) : null}
          </div>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>{tasks.length}</strong>
            <span>{t("goalDetails.totalTasks")}</span>
          </div>
          <div>
            <strong>{formatRelativePercent(progress)}</strong>
            <span>{t("goalDetails.completion")}</span>
          </div>
          <div>
            <strong>{tasks.filter((task) => task.approval_status === "pending").length}</strong>
            <span>{t("goalDetails.awaitingApproval")}</span>
          </div>
          <div>
            <strong>{formatDateTime(goal.last_activity_at ?? goal.updated_at, language, t("common.noSignal"))}</strong>
            <span>{t("goalDetails.lastActivity")}</span>
          </div>
        </div>
      </PageHeader>

      {actionError ? (
        <StatePanel title={t("goalDetails.actionFailed")} description={actionError}>
          <button type="button" className="ghost-button" onClick={() => setActionError(null)}>
            {t("common.dismiss")}
          </button>
        </StatePanel>
      ) : null}

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("goalDetails.telemetry")}</p>
              <h2>{t("goalDetails.summary")}</h2>
            </div>
            <StatusPill value={goal.status} />
          </div>
          <dl className="detail-list">
            <div>
              <dt>{t("goals.createdBy")}</dt>
              <dd>{goal.created_by ?? t("common.unknown")}</dd>
            </div>
            <div>
              <dt>{t("goalDetails.pausedFlag")}</dt>
              <dd>{goal.paused ? t("common.true") : t("common.false")}</dd>
            </div>
            <div>
              <dt>{t("goals.updatedAt")}</dt>
              <dd>{formatDateTime(goal.updated_at, language, t("common.noSignal"))}</dd>
            </div>
            <div>
              <dt>{t("goalDetails.statusLabel")}</dt>
              <dd>{t(`status.${goal.status}`)}</dd>
            </div>
            <div>
              <dt>{t("goalDetails.demoControls")}</dt>
              <dd>{tasks.length === 0 ? t("goalDetails.readyForPlanning") : t("goalDetails.readyForExecution")}</dd>
            </div>
          </dl>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("goalDetails.operatorAction")}</p>
              <h2>{t("goalDetails.addTask")}</h2>
            </div>
          </div>
          <form className="control-form compact-form" onSubmit={handleCreateTask}>
            <label>
              <span>{t("goalDetails.taskTitle")}</span>
              <input
                value={taskForm.title}
                onChange={(event) =>
                  setTaskForm((current) => ({ ...current, title: event.target.value }))
                }
                required
              />
            </label>
            <label>
              <span>{t("goalDetails.taskDescription")}</span>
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
              <span>{t("goalDetails.priority")}</span>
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
              {createTaskMutation.isPending ? t("goalDetails.adding") : t("goalDetails.createTask")}
            </button>
          </form>
        </article>
      </section>

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("goalDetails.phase4")}</p>
              <h2>{t("goalDetails.demoFlowControls")}</h2>
            </div>
          </div>
          <div className="control-form compact-form">
            <label>
              <span>{t("goalDetails.demoMode")}</span>
              <select value={demoMode} onChange={(event) => setDemoMode(event.target.value as DemoMode)}>
                <option value="mixed">{t("demoMode.mixed")}</option>
                <option value="success">{t("demoMode.success")}</option>
                <option value="block">{t("demoMode.block")}</option>
                <option value="fail">{t("demoMode.fail")}</option>
              </select>
            </label>
            <label>
              <span>{t("goalDetails.batchSteps")}</span>
              <input
                type="number"
                min={1}
                max={25}
                value={demoBatchSteps}
                onChange={(event) => setDemoBatchSteps(Number(event.target.value))}
              />
            </label>
            <p className="microcopy">
              {t("goalDetails.demoHint")}
            </p>
          </div>
          <div className="stacked-actions">
            <button
              type="button"
              className="primary-button"
              onClick={() => demoPlannerMutation.mutate()}
              disabled={demoPlannerMutation.isPending || tasks.length > 0}
            >
              {demoPlannerMutation.isPending ? t("goalDetails.planning") : t("goalDetails.runPlanner")}
            </button>
            <button
              type="button"
              className="ghost-button"
              onClick={() => demoStepMutation.mutate()}
              disabled={demoStepMutation.isPending || tasks.length === 0}
            >
              {demoStepMutation.isPending ? t("goalDetails.executing") : `${t("goalDetails.runExecutorStep")} (${t(`demoMode.${demoMode}`)})`}
            </button>
            <button
              type="button"
              className="ghost-button"
              onClick={() => demoBatchMutation.mutate()}
              disabled={demoBatchMutation.isPending || tasks.length === 0}
            >
              {demoBatchMutation.isPending ? t("goalDetails.running") : t("goalDetails.runBatch", { count: demoBatchSteps })}
            </button>
          </div>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("goalDetails.latestDemoUpdate")}</p>
              <h2>{t("goalDetails.executionSummary")}</h2>
            </div>
          </div>
          <div className="placeholder-copy">
            {demoSummary ?? t("goalDetails.demoPlaceholder")}
          </div>
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("goalDetails.board")}</p>
            <h2>{t("goalDetails.taskLanes")}</h2>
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
                    <small>{t("goalDetails.taskCardPriority", { priority: task.priority })}</small>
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
            <p className="eyebrow">{t("goalDetails.hierarchy")}</p>
            <h2>{t("goalDetails.taskTree")}</h2>
          </div>
        </div>
        {tasks.length > 0 ? (
          <div className="tree-root">{renderTaskTree(nestedTasks, null)}</div>
        ) : (
          <div className="placeholder-copy">{t("goalDetails.noTasks")}</div>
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

function formatDemoStepSummary(
  response: DemoExecuteResponse,
  t: (key: string, params?: Record<string, string | number>) => string,
) {
  if (response.outcome === "idle") {
    return t("goalDetails.stepIdle");
  }

  const taskTitle = response.task?.title ? t("goalDetails.stepTaskTitle", { title: response.task.title }) : "";
  const subtaskText =
    response.created_subtasks.length > 0
      ? t("goalDetails.stepSubtasks", { count: response.created_subtasks.length })
      : "";
  const approvalText = response.approval_requested ? t("goalDetails.stepApproval") : "";

  return t("goalDetails.stepSummary", {
    outcome: t(`status.${response.outcome}`),
    queueRemaining: response.queue_remaining,
    taskTitle,
    subtasks: subtaskText,
    approval: approvalText,
  });
}
