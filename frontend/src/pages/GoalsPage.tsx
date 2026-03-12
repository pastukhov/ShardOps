import { FormEvent, useDeferredValue, useMemo, useState, useTransition } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import { createGoal, listAllTasks, listGoals } from "../lib/api/endpoints";
import { Goal, GoalCreateInput } from "../lib/api/types";
import { formatDateTime, formatRelativePercent, titleCase } from "../lib/format";

interface GoalFormState {
  title: string;
  description: string;
  createdBy: string;
}

interface GoalTaskSummary {
  total: number;
  done: number;
  open: number;
  blocked: number;
  pendingApprovals: number;
  progress: number;
}

const initialFormState: GoalFormState = {
  title: "",
  description: "",
  createdBy: "operator-ui",
};

export function GoalsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [formState, setFormState] = useState<GoalFormState>(initialFormState);
  const [filter, setFilter] = useState("");
  const [mutationError, setMutationError] = useState<string | null>(null);
  const deferredFilter = useDeferredValue(filter);
  const [, startTransition] = useTransition();

  const goalsQuery = useQuery({
    queryKey: ["goals"],
    queryFn: listGoals,
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks", "all"],
    queryFn: () => listAllTasks(),
  });

  const createGoalMutation = useMutation({
    mutationFn: (payload: GoalCreateInput) => createGoal(payload),
    onSuccess: (goal) => {
      setMutationError(null);
      setFormState(initialFormState);
      queryClient.invalidateQueries({ queryKey: ["goals"] });
      startTransition(() => {
        navigate(`/goals/${goal.id}`);
      });
    },
    onError: (error: Error) => {
      setMutationError(error.message);
    },
  });

  const taskSummaryByGoal = useMemo(() => {
    const map = new Map<string, GoalTaskSummary>();
    for (const task of tasksQuery.data?.items ?? []) {
      const current = map.get(task.goal_id) ?? {
        total: 0,
        done: 0,
        open: 0,
        blocked: 0,
        pendingApprovals: 0,
        progress: 0,
      };
      current.total += 1;
      if (task.status === "done") {
        current.done += 1;
      } else if (task.status === "blocked") {
        current.blocked += 1;
      } else if (task.status !== "canceled") {
        current.open += 1;
      }
      if (task.approval_status === "pending") {
        current.pendingApprovals += 1;
      }
      current.progress = current.total > 0 ? (current.done / current.total) * 100 : 0;
      map.set(task.goal_id, current);
    }
    return map;
  }, [tasksQuery.data?.items]);

  const filteredGoals = useMemo(() => {
    const normalizedFilter = deferredFilter.trim().toLowerCase();
    const items = goalsQuery.data?.items ?? [];
    if (!normalizedFilter) {
      return items;
    }
    return items.filter((goal) => {
      const haystack = `${goal.title} ${goal.description} ${goal.status}`.toLowerCase();
      return haystack.includes(normalizedFilter);
    });
  }, [deferredFilter, goalsQuery.data?.items]);

  function handleCreateGoal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    createGoalMutation.mutate({
      title: formState.title,
      description: formState.description,
      created_by: formState.createdBy || null,
      metadata_json: {},
    });
  }

  const isLoading = goalsQuery.isLoading || tasksQuery.isLoading;
  const loadError = goalsQuery.error?.message ?? tasksQuery.error?.message ?? mutationError;

  return (
    <>
      <PageHeader
        eyebrow="Phase 2 / Goals"
        title="Monitor execution and open new goals from the same surface."
        description="This view combines intake and operations telemetry so the operator can create a goal, assess load, and jump into any active workstream without context switching."
        actions={
          <form className="control-form" onSubmit={handleCreateGoal}>
            <label>
              <span>Goal title</span>
              <input
                value={formState.title}
                onChange={(event) =>
                  setFormState((current) => ({ ...current, title: event.target.value }))
                }
                placeholder="Ship MCP adapter skeleton"
                required
              />
            </label>
            <label>
              <span>Created by</span>
              <input
                value={formState.createdBy}
                onChange={(event) =>
                  setFormState((current) => ({ ...current, createdBy: event.target.value }))
                }
                placeholder="operator-ui"
              />
            </label>
            <label>
              <span>Description</span>
              <textarea
                value={formState.description}
                onChange={(event) =>
                  setFormState((current) => ({ ...current, description: event.target.value }))
                }
                placeholder="Short operator-facing brief."
                rows={4}
                required
              />
            </label>
            <button
              type="submit"
              className="primary-button"
              disabled={createGoalMutation.isPending}
            >
              {createGoalMutation.isPending ? "Creating..." : "Create goal"}
            </button>
          </form>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>{goalsQuery.data?.total ?? 0}</strong>
            <span>Goals visible</span>
          </div>
          <div>
            <strong>{tasksQuery.data?.total ?? 0}</strong>
            <span>Tasks tracked</span>
          </div>
          <div>
            <strong>
              {
                goalsQuery.data?.items.filter((goal) => goal.status === "active").length ?? 0
              }
            </strong>
            <span>Active goals</span>
          </div>
        </div>
      </PageHeader>

      <section className="toolbar-card">
        <label className="search-field">
          <span className="eyebrow">Filter</span>
          <input
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            placeholder="Search by title, status, or brief"
          />
        </label>
      </section>

      {isLoading ? (
        <StatePanel
          title="Loading control room"
          description="Fetching goals and task telemetry from the backend."
        >
          <div className="loading-bar" />
        </StatePanel>
      ) : null}

      {loadError ? (
        <StatePanel
          title="Backend refused the request"
          description={loadError}
        >
          <button
            type="button"
            className="ghost-button"
            onClick={() => {
              queryClient.invalidateQueries({ queryKey: ["goals"] });
              queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
              setMutationError(null);
            }}
          >
            Retry fetch
          </button>
        </StatePanel>
      ) : null}

      {!isLoading && !loadError && filteredGoals.length === 0 ? (
        <StatePanel
          title="No goals match the current view"
          description="Adjust the filter or create a new goal from the intake panel."
        >
          <div className="placeholder-copy">
            No matching goals yet.
          </div>
        </StatePanel>
      ) : null}

      {!isLoading && !loadError && filteredGoals.length > 0 ? (
        <section className="goals-grid">
          {filteredGoals.map((goal) => (
            <GoalCard
              key={goal.id}
              goal={goal}
              summary={taskSummaryByGoal.get(goal.id)}
            />
          ))}
        </section>
      ) : null}
    </>
  );
}

function GoalCard({
  goal,
  summary,
}: {
  goal: Goal;
  summary?: GoalTaskSummary;
}) {
  return (
    <article className="goal-card">
      <div className="goal-card-topline">
        <StatusPill value={goal.status} />
        <span className="microcopy">{formatDateTime(goal.last_activity_at ?? goal.updated_at)}</span>
      </div>
      <div>
        <h3>{goal.title}</h3>
        <p>{goal.description}</p>
      </div>
      <dl className="metric-grid">
        <div>
          <dt>Progress</dt>
          <dd>{formatRelativePercent(summary?.progress ?? 0)}</dd>
        </div>
        <div>
          <dt>Tasks</dt>
          <dd>{summary?.total ?? 0}</dd>
        </div>
        <div>
          <dt>Open</dt>
          <dd>{summary?.open ?? 0}</dd>
        </div>
        <div>
          <dt>Blocked</dt>
          <dd>{summary?.blocked ?? 0}</dd>
        </div>
        <div>
          <dt>Pending approvals</dt>
          <dd>{summary?.pendingApprovals ?? 0}</dd>
        </div>
        <div>
          <dt>Mode</dt>
          <dd>{titleCase(goal.paused ? "paused" : goal.status)}</dd>
        </div>
      </dl>
      <div className="goal-card-footer">
        <span className="microcopy">Owner: {goal.created_by ?? "unknown"}</span>
        <Link className="primary-button" to={`/goals/${goal.id}`}>
          Open goal
        </Link>
      </div>
    </article>
  );
}
