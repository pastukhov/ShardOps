import { FormEvent, useDeferredValue, useMemo, useState, useTransition } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import { createGoal, listAllTasks, listGoals } from "../lib/api/endpoints";
import { useI18n } from "../lib/i18n";
import { Goal, GoalCreateInput } from "../lib/api/types";
import { formatDateTime, formatRelativePercent } from "../lib/format";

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
  failed: number;
  pendingApprovals: number;
  runningTooLong: number;
  waitingForHuman: number;
  retrying: number;
  pendingMemoryProposals: number;
  progress: number;
}

type OperationalFilter =
  | "all"
  | "runningTooLong"
  | "blocked"
  | "failed"
  | "waitingForHuman"
  | "retrying"
  | "pendingMemoryProposals";

const initialFormState: GoalFormState = {
  title: "",
  description: "",
  createdBy: "operator-ui",
};

export function GoalsPage() {
  const { language, t } = useI18n();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [formState, setFormState] = useState<GoalFormState>(initialFormState);
  const [filter, setFilter] = useState("");
  const [operationalFilter, setOperationalFilter] = useState<OperationalFilter>("all");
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
          failed: 0,
          pendingApprovals: 0,
          runningTooLong: 0,
          waitingForHuman: 0,
          retrying: 0,
          pendingMemoryProposals: 0,
          progress: 0,
        };
      current.total += 1;
        if (task.status === "done") {
          current.done += 1;
        } else if (task.status === "blocked") {
          current.blocked += 1;
        } else if (task.status === "failed") {
          current.failed += 1;
        } else if (task.status !== "canceled") {
          current.open += 1;
        }
        if (task.approval_status === "pending") {
          current.pendingApprovals += 1;
        }
        if (
          task.status === "running"
          && task.started_at
          && Date.now() - new Date(task.started_at).getTime() > 30 * 60 * 1000
        ) {
          current.runningTooLong += 1;
        }
        if (task.status === "review" || task.needs_approval || task.approval_status === "pending") {
          current.waitingForHuman += 1;
        }
        if (task.retry_count > 0) {
          current.retrying += 1;
        }
        if (task.metadata_json?.has_pending_memory_proposals === true) {
          current.pendingMemoryProposals += 1;
        }
        if (typeof task.metadata_json?.pending_memory_proposals === "number") {
          current.pendingMemoryProposals += Number(task.metadata_json.pending_memory_proposals);
        }
        current.progress = current.total > 0 ? (current.done / current.total) * 100 : 0;
      map.set(task.goal_id, current);
    }
    return map;
  }, [tasksQuery.data?.items]);

  const filteredGoals = useMemo(() => {
    const normalizedFilter = deferredFilter.trim().toLowerCase();
    const items = goalsQuery.data?.items ?? [];
    const filteredByOps = items.filter((goal) => {
      const summary = taskSummaryByGoal.get(goal.id);
      switch (operationalFilter) {
        case "runningTooLong":
          return (summary?.runningTooLong ?? 0) > 0;
        case "blocked":
          return (summary?.blocked ?? 0) > 0;
        case "failed":
          return (summary?.failed ?? 0) > 0;
        case "waitingForHuman":
          return (summary?.waitingForHuman ?? 0) > 0;
        case "retrying":
          return (summary?.retrying ?? 0) > 0;
        case "pendingMemoryProposals":
          return (summary?.pendingMemoryProposals ?? 0) > 0;
        default:
          return true;
      }
    });
    if (!normalizedFilter) {
      return filteredByOps;
    }
    return filteredByOps.filter((goal) => {
      const haystack = `${goal.title} ${goal.description} ${goal.status}`.toLowerCase();
      return haystack.includes(normalizedFilter);
    });
  }, [deferredFilter, goalsQuery.data?.items, operationalFilter, taskSummaryByGoal]);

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
        eyebrow={t("goals.eyebrow")}
        title={t("goals.title")}
        description={t("goals.description")}
        actions={
          <form className="control-form" onSubmit={handleCreateGoal}>
            <label>
              <span>{t("goals.goalTitle")}</span>
              <input
                value={formState.title}
                onChange={(event) =>
                  setFormState((current) => ({ ...current, title: event.target.value }))
                }
                placeholder={t("goals.placeholderTitle")}
                required
              />
            </label>
            <label>
              <span>{t("goals.createdBy")}</span>
              <input
                value={formState.createdBy}
                onChange={(event) =>
                  setFormState((current) => ({ ...current, createdBy: event.target.value }))
                }
                placeholder="operator-ui"
              />
            </label>
            <label>
              <span>{t("goals.descriptionLabel")}</span>
              <textarea
                value={formState.description}
                onChange={(event) =>
                  setFormState((current) => ({ ...current, description: event.target.value }))
                }
                placeholder={t("goals.placeholderDescription")}
                rows={4}
                required
              />
            </label>
            <button
              type="submit"
              className="primary-button"
              disabled={createGoalMutation.isPending}
            >
              {createGoalMutation.isPending ? t("goals.creating") : t("goals.create")}
            </button>
          </form>
        }
      >
        <div className="metric-ribbon">
          <div>
            <strong>{goalsQuery.data?.total ?? 0}</strong>
            <span>{t("goals.visible")}</span>
          </div>
          <div>
            <strong>{tasksQuery.data?.total ?? 0}</strong>
            <span>{t("goals.tracked")}</span>
          </div>
          <div>
            <strong>
              {
                goalsQuery.data?.items.filter((goal) => goal.status === "active").length ?? 0
              }
            </strong>
            <span>{t("goals.active")}</span>
          </div>
        </div>
      </PageHeader>

      <section className="toolbar-card">
        <label className="search-field">
          <span className="eyebrow">{t("goals.filterLabel")}</span>
          <input
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            placeholder={t("goals.filterPlaceholder")}
          />
        </label>
        <div className="filter-chip-row" aria-label={t("goals.operationalFilters")}>
          {(
            [
              "all",
              "runningTooLong",
              "blocked",
              "failed",
              "waitingForHuman",
              "retrying",
              "pendingMemoryProposals",
            ] as OperationalFilter[]
          ).map((value) => (
            <button
              key={value}
              type="button"
              className={value === operationalFilter ? "filter-chip active" : "filter-chip"}
              onClick={() => setOperationalFilter(value)}
            >
              {t(`goals.filter.${value}`)}
            </button>
          ))}
        </div>
      </section>

      {isLoading ? (
        <StatePanel
          title={t("goals.loadingTitle")}
          description={t("goals.loadingDescription")}
        >
          <div className="loading-bar" />
        </StatePanel>
      ) : null}

      {loadError ? (
        <StatePanel
          title={t("goals.errorTitle")}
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
            {t("goals.retryFetch")}
          </button>
        </StatePanel>
      ) : null}

      {!isLoading && !loadError && filteredGoals.length === 0 ? (
        <StatePanel
          title={t("goals.emptyTitle")}
          description={t("goals.emptyDescription")}
        >
          <div className="placeholder-copy">{t("goals.emptyBody")}</div>
        </StatePanel>
      ) : null}

      {!isLoading && !loadError && filteredGoals.length > 0 ? (
        <section className="goals-grid">
          {filteredGoals.map((goal) => (
            <GoalCard
              key={goal.id}
              goal={goal}
              summary={taskSummaryByGoal.get(goal.id)}
              language={language}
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
  language,
}: {
  goal: Goal;
  summary?: GoalTaskSummary;
  language: "en" | "ru";
}) {
  const { t } = useI18n();

  return (
    <article className="goal-card">
      <div className="goal-card-topline">
        <StatusPill value={goal.status} />
        <span className="microcopy">
          {formatDateTime(goal.last_activity_at ?? goal.updated_at, language, t("common.noSignal"))}
        </span>
      </div>
      <div>
        <h3>{goal.title}</h3>
        <p>{goal.description}</p>
        {summary ? (
          <div className="signal-row">
            {summary.runningTooLong > 0 ? (
              <span className="signal-chip">{t("goals.signal.runningTooLong")}</span>
            ) : null}
            {summary.blocked > 0 ? (
              <span className="signal-chip">{t("goals.signal.blocked")}</span>
            ) : null}
            {summary.failed > 0 ? (
              <span className="signal-chip">{t("goals.signal.failed")}</span>
            ) : null}
            {summary.waitingForHuman > 0 ? (
              <span className="signal-chip">{t("goals.signal.waitingForHuman")}</span>
            ) : null}
            {summary.retrying > 0 ? (
              <span className="signal-chip">{t("goals.signal.retrying")}</span>
            ) : null}
            {summary.pendingMemoryProposals > 0 ? (
              <span className="signal-chip">{t("goals.signal.pendingMemoryProposals")}</span>
            ) : null}
          </div>
        ) : null}
      </div>
      <dl className="metric-grid">
        <div>
          <dt>{t("goals.taskSummary")}</dt>
          <dd>{formatRelativePercent(summary?.progress ?? 0)}</dd>
        </div>
        <div>
          <dt>{t("goals.tracked")}</dt>
          <dd>{summary?.total ?? 0}</dd>
        </div>
        <div>
          <dt>{t("goals.openTasks")}</dt>
          <dd>{summary?.open ?? 0}</dd>
        </div>
        <div>
          <dt>{t("goals.blocked")}</dt>
          <dd>{summary?.blocked ?? 0}</dd>
        </div>
        <div>
          <dt>{t("goals.pendingApprovals")}</dt>
          <dd>{summary?.pendingApprovals ?? 0}</dd>
        </div>
        <div>
          <dt>{t("goals.failed")}</dt>
          <dd>{summary?.failed ?? 0}</dd>
        </div>
        <div>
          <dt>{t("goalDetails.statusLabel")}</dt>
          <dd><StatusPill value={goal.paused ? "paused" : goal.status} /></dd>
        </div>
      </dl>
      <div className="goal-card-footer">
        <span className="microcopy">{t("goals.createdBy")}: {goal.created_by ?? t("common.unknown")}</span>
        <Link className="primary-button" to={`/goals/${goal.id}`}>
          {t("goals.openGoal")}
        </Link>
      </div>
    </article>
  );
}
