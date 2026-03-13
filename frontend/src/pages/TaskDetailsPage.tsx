import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import {
  cancelTask,
  getTask,
  getTaskContext,
  listTasks,
  listTaskAuditEvents,
  reviewTask,
  retryTask,
} from "../lib/api/endpoints";
import { useI18n } from "../lib/i18n";
import { formatDateTime } from "../lib/format";

type ReviewFormState = {
  goal_achieved: "" | "yes" | "no" | "partial";
  plan_quality: "" | "good" | "acceptable" | "poor";
  memory_usefulness: "" | "useful" | "noisy" | "not_needed";
  manual_rescue_needed: boolean;
  unnecessary_subtask_count: number;
};

const emptyReviewForm: ReviewFormState = {
  goal_achieved: "",
  plan_quality: "",
  memory_usefulness: "",
  manual_rescue_needed: false,
  unnecessary_subtask_count: 0,
};

export function TaskDetailsPage() {
  const { language, t } = useI18n();
  const { taskId } = useParams();
  const queryClient = useQueryClient();
  const [actionError, setActionError] = useState<string | null>(null);
  const [reviewForm, setReviewForm] = useState<ReviewFormState>(emptyReviewForm);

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

  const auditQuery = useQuery({
    queryKey: ["task", taskId, "audit-events"],
    queryFn: () => listTaskAuditEvents(taskId!),
    enabled: Boolean(taskId),
  });

  const subtasksQuery = useQuery({
    queryKey: ["task", taskId, "subtasks"],
    queryFn: () => listTasks({ parentTaskId: taskId! }),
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
      queryClient.invalidateQueries({ queryKey: ["task", taskId, "audit-events"] });
      queryClient.invalidateQueries({ queryKey: ["task", taskId, "subtasks"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "goal"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  const reviewMutation = useMutation({
    mutationFn: () => {
      if (!taskId) {
        throw new Error("Task id is missing");
      }
      if (
        !reviewForm.goal_achieved
        || !reviewForm.plan_quality
        || !reviewForm.memory_usefulness
      ) {
        throw new Error(t("taskDetails.reviewMissingFields"));
      }
      return reviewTask(taskId, {
        goal_achieved: reviewForm.goal_achieved,
        plan_quality: reviewForm.plan_quality,
        memory_usefulness: reviewForm.memory_usefulness,
        manual_rescue_needed: reviewForm.manual_rescue_needed,
        unnecessary_subtask_count: reviewForm.unnecessary_subtask_count,
      });
    },
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["task", taskId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "goal"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", "all"] });
    },
    onError: (error: Error) => {
      setActionError(error.message);
    },
  });

  useEffect(() => {
    const task = taskQuery.data;
    if (!task) {
      return;
    }
    setReviewForm({
      goal_achieved: task.goal_achieved ?? "",
      plan_quality: task.plan_quality ?? "",
      memory_usefulness: task.memory_usefulness ?? "",
      manual_rescue_needed: task.manual_rescue_needed ?? false,
      unnecessary_subtask_count: task.unnecessary_subtask_count ?? 0,
    });
  }, [
    taskQuery.data?.goal_achieved,
    taskQuery.data?.id,
    taskQuery.data?.manual_rescue_needed,
    taskQuery.data?.memory_usefulness,
    taskQuery.data?.plan_quality,
    taskQuery.data?.unnecessary_subtask_count,
  ]);

  if (!taskId) {
    return (
      <StatePanel title={t("taskDetails.missingTitle")} description={t("taskDetails.missingDescription")}>
        <Link className="ghost-button" to="/">
          {t("common.backToGoals")}
        </Link>
      </StatePanel>
    );
  }

  if (taskQuery.isLoading || contextQuery.isLoading || auditQuery.isLoading || subtasksQuery.isLoading) {
    return (
      <StatePanel title={t("taskDetails.loadingTitle")} description={t("taskDetails.loadingDescription")}>
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (taskQuery.error || contextQuery.error || auditQuery.error || subtasksQuery.error || !taskQuery.data || !contextQuery.data) {
    return (
      <StatePanel
        title={t("taskDetails.errorTitle")}
        description={
          taskQuery.error?.message
          ?? contextQuery.error?.message
          ?? auditQuery.error?.message
          ?? subtasksQuery.error?.message
          ?? t("taskDetails.errorFallback")
        }
      >
        <button
          type="button"
          className="ghost-button"
          onClick={() => {
            queryClient.invalidateQueries({ queryKey: ["task", taskId] });
            queryClient.invalidateQueries({ queryKey: ["task", taskId, "context"] });
            queryClient.invalidateQueries({ queryKey: ["task", taskId, "audit-events"] });
            queryClient.invalidateQueries({ queryKey: ["task", taskId, "subtasks"] });
          }}
        >
          {t("common.retry")}
        </button>
      </StatePanel>
    );
  }

  const task = taskQuery.data;
  const context = contextQuery.data;
  const auditEvents = auditQuery.data?.items ?? [];
  const subtasks = subtasksQuery.data?.items ?? [];
  const generatedSubtasks = subtasks.filter((item) => item.metadata_json?.created_via === "agent");
  const humanEditedSubtasks = subtasks.filter((item) => item.metadata_json?.edited_by_human === true);
  const candidateStatusCounts = context.memory_proposed.reduce<Record<string, number>>((acc, record) => {
    const status = record.candidate_status ?? "pending_review";
    acc[status] = (acc[status] ?? 0) + 1;
    return acc;
  }, {});
  const traceSummary = {
    artifact_ids: context.current_run?.trace_summary?.artifact_ids ?? [],
    retrieved_memory_ids: context.current_run?.trace_summary?.retrieved_memory_ids ?? [],
    proposed_memory_ids: context.current_run?.trace_summary?.proposed_memory_ids ?? [],
    final_outcome: context.current_run?.trace_summary?.final_outcome ?? null,
  };
  const snapshotRecord = task.context_snapshot ?? {};
  const planSnapshots = {
    original: normalizePlanSnapshot(snapshotRecord["original_plan"] ?? snapshotRecord["originalPlan"]),
    current: normalizePlanSnapshot(snapshotRecord["current_plan"] ?? snapshotRecord["currentPlan"]),
  };
  const canReviewTask = ["done", "failed", "canceled"].includes(task.status);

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
            {["draft", "ready", "review", "blocked"].includes(task.status) ? (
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
            <div>
              <dt>{t("taskDetails.runStatus")}</dt>
              <dd>{context.current_run ? t(`status.${context.current_run.status}`) : t("common.none")}</dd>
            </div>
            <div>
              <dt>{t("taskDetails.finalOutcome")}</dt>
              <dd>{context.current_run?.final_outcome ?? t("common.none")}</dd>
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

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.currentRun")}</p>
              <h2>{t("taskDetails.executionSnapshot")}</h2>
            </div>
          </div>
          {context.current_run ? (
            <dl className="detail-list">
              <div>
                <dt>{t("taskDetails.runNumber")}</dt>
                <dd>{context.current_run.run_number}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.runStatus")}</dt>
                <dd>{t(`status.${context.current_run.status}`)}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.started")}</dt>
                <dd>{formatDateTime(context.current_run.started_at, language, t("common.noSignal"))}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.finished")}</dt>
                <dd>{formatDateTime(context.current_run.finished_at, language, t("common.noSignal"))}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.replanCount")}</dt>
                <dd>{context.current_run.replan_count}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.traceArtifacts")}</dt>
                <dd>{traceSummary.artifact_ids.length}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.traceMemoryUsed")}</dt>
                <dd>{traceSummary.retrieved_memory_ids.length}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.traceMemoryProposed")}</dt>
                <dd>{traceSummary.proposed_memory_ids.length}</dd>
              </div>
            </dl>
          ) : (
            <div className="placeholder-copy">{t("common.none")}</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.latestStep")}</p>
              <h2>{t("taskDetails.executionGuidance")}</h2>
            </div>
          </div>
          {context.latest_step ? (
            <dl className="detail-list">
              <div>
                <dt>{t("taskDetails.stepType")}</dt>
                <dd>{context.latest_step.step_type}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.stepStatus")}</dt>
                <dd>{context.latest_step.status}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.stepInput")}</dt>
                <dd>{context.latest_step.input_summary ?? t("common.none")}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.stepOutput")}</dt>
                <dd>{context.latest_step.output_summary ?? t("common.none")}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.nextAction")}</dt>
                <dd>{context.latest_step.suggested_next_action ?? t("common.none")}</dd>
              </div>
              <div>
                <dt>{t("taskDetails.needsHuman")}</dt>
                <dd>{context.latest_step.requires_human ? t("common.true") : t("common.false")}</dd>
              </div>
            </dl>
          ) : (
            <div className="placeholder-copy">{t("common.none")}</div>
          )}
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

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.planChanges")}</p>
              <h2>{t("taskDetails.planSnapshots")}</h2>
            </div>
          </div>
          <div className="stack-list">
            <div className="stack-card">
              <strong>{t("taskDetails.originalPlan")}</strong>
              {planSnapshots.original.length > 0 ? (
                <div className="log-feed">
                  {planSnapshots.original.map((item) => (
                    <div className="log-line" key={`original-${item}`}>{item}</div>
                  ))}
                </div>
              ) : (
                <span>{t("taskDetails.noOriginalPlan")}</span>
              )}
            </div>
            <div className="stack-card">
              <strong>{t("taskDetails.currentPlan")}</strong>
              {planSnapshots.current.length > 0 ? (
                <div className="log-feed">
                  {planSnapshots.current.map((item) => (
                    <div className="log-line" key={`current-${item}`}>{item}</div>
                  ))}
                </div>
              ) : (
                <span>{t("taskDetails.noCurrentPlan")}</span>
              )}
            </div>
          </div>
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.planChanges")}</p>
              <h2>{t("taskDetails.generatedSubtasks")}</h2>
            </div>
          </div>
          {generatedSubtasks.length > 0 ? (
            <div className="stack-list">
              {generatedSubtasks.map((subtask) => (
                <div className="stack-card" key={subtask.id}>
                  <strong>{subtask.title}</strong>
                  <span>{t(`status.${subtask.status}`)}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noGeneratedSubtasks")}</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.planChanges")}</p>
              <h2>{t("taskDetails.humanEditedSubtasks")}</h2>
            </div>
          </div>
          {humanEditedSubtasks.length > 0 ? (
            <div className="stack-list">
              {humanEditedSubtasks.map((subtask) => (
                <div className="stack-card" key={subtask.id}>
                  <strong>{subtask.title}</strong>
                  <span>{t(`status.${subtask.status}`)}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noHumanEditedSubtasks")}</div>
          )}
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("taskDetails.review")}</p>
            <h2>{t("taskDetails.reviewSummary")}</h2>
          </div>
        </div>
        {canReviewTask ? (
          <form
            className="control-form"
            onSubmit={(event) => {
              event.preventDefault();
              reviewMutation.mutate();
            }}
          >
            <label>
              <span>{t("taskDetails.goalAchieved")}</span>
              <select
                aria-label={t("taskDetails.goalAchieved")}
                value={reviewForm.goal_achieved}
                onChange={(event) =>
                  setReviewForm((current) => ({
                    ...current,
                    goal_achieved: event.target.value as ReviewFormState["goal_achieved"],
                  }))
                }
              >
                <option value="">{t("taskDetails.selectReviewValue")}</option>
                <option value="yes">{t("common.yes")}</option>
                <option value="partial">{t("taskDetails.partial")}</option>
                <option value="no">{t("common.no")}</option>
              </select>
            </label>
            <label>
              <span>{t("taskDetails.planQuality")}</span>
              <select
                aria-label={t("taskDetails.planQuality")}
                value={reviewForm.plan_quality}
                onChange={(event) =>
                  setReviewForm((current) => ({
                    ...current,
                    plan_quality: event.target.value as ReviewFormState["plan_quality"],
                  }))
                }
              >
                <option value="">{t("taskDetails.selectReviewValue")}</option>
                <option value="good">{t("taskDetails.planQualityGood")}</option>
                <option value="acceptable">{t("taskDetails.planQualityAcceptable")}</option>
                <option value="poor">{t("taskDetails.planQualityPoor")}</option>
              </select>
            </label>
            <label>
              <span>{t("taskDetails.memoryUsefulness")}</span>
              <select
                aria-label={t("taskDetails.memoryUsefulness")}
                value={reviewForm.memory_usefulness}
                onChange={(event) =>
                  setReviewForm((current) => ({
                    ...current,
                    memory_usefulness: event.target.value as ReviewFormState["memory_usefulness"],
                  }))
                }
              >
                <option value="">{t("taskDetails.selectReviewValue")}</option>
                <option value="useful">{t("taskDetails.memoryUseful")}</option>
                <option value="noisy">{t("taskDetails.memoryNoisy")}</option>
                <option value="not_needed">{t("taskDetails.memoryNotNeeded")}</option>
              </select>
            </label>
            <label className="checkbox-row">
              <input
                aria-label={t("taskDetails.manualRescueNeeded")}
                type="checkbox"
                checked={reviewForm.manual_rescue_needed}
                onChange={(event) =>
                  setReviewForm((current) => ({
                    ...current,
                    manual_rescue_needed: event.target.checked,
                  }))
                }
              />
              <span>{t("taskDetails.manualRescueNeeded")}</span>
            </label>
            <label>
              <span>{t("taskDetails.unnecessarySubtaskCount")}</span>
              <input
                aria-label={t("taskDetails.unnecessarySubtaskCount")}
                type="number"
                min={0}
                value={reviewForm.unnecessary_subtask_count}
                onChange={(event) =>
                  setReviewForm((current) => ({
                    ...current,
                    unnecessary_subtask_count: Number(event.target.value),
                  }))
                }
              />
            </label>
            <button
              type="submit"
              className="primary-button"
              disabled={reviewMutation.isPending}
            >
              {reviewMutation.isPending ? t("taskDetails.savingReview") : t("taskDetails.saveReview")}
            </button>
          </form>
        ) : (
          <div className="placeholder-copy">{t("taskDetails.reviewUnavailable")}</div>
        )}
      </section>

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.memoryContext")}</p>
              <h2>{t("taskDetails.memoryUsed")}</h2>
            </div>
          </div>
          {context.memory_used.length > 0 ? (
            <div className="stack-list">
              {context.memory_used.map((record) => (
                <div className="stack-card" key={record.id}>
                  <strong>{record.statement}</strong>
                  <span>
                    {t("taskDetails.memoryMeta", {
                      type: record.item_type,
                      confidence: record.confidence
                        ? t("taskDetails.memoryConfidence", { value: record.confidence })
                        : "",
                      status: record.candidate_status
                        ? t("taskDetails.memoryStatus", { value: record.candidate_status })
                        : "",
                    })}
                  </span>
                  <span>{record.provenance ?? t("common.none")}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noMemoryUsed")}</div>
          )}
        </article>

        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t("taskDetails.memoryContext")}</p>
              <h2>{t("taskDetails.memoryProposed")}</h2>
            </div>
          </div>
          {Object.keys(candidateStatusCounts).length > 0 ? (
            <div className="candidate-status-row">
              {Object.entries(candidateStatusCounts).map(([status, count]) => (
                <span className="signal-chip" key={status}>
                  {t("taskDetails.candidateStatusCount", {
                    status: t(`status.${status}`),
                    count,
                  })}
                </span>
              ))}
            </div>
          ) : null}
          {context.memory_proposed.length > 0 ? (
            <div className="stack-list">
              {context.memory_proposed.map((record) => (
                <div className="stack-card" key={record.id}>
                  <strong>{record.statement}</strong>
                  <span>
                    {t("taskDetails.memoryMeta", {
                      type: record.item_type,
                      confidence: record.confidence
                        ? t("taskDetails.memoryConfidence", { value: record.confidence })
                        : "",
                      status: record.candidate_status
                        ? t("taskDetails.memoryStatus", { value: record.candidate_status })
                        : "",
                    })}
                  </span>
                  <span>{record.provenance ?? t("common.none")}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="placeholder-copy">{t("taskDetails.noMemoryProposed")}</div>
          )}
        </article>
      </section>

      <section className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">{t("taskDetails.timeline")}</p>
            <h2>{t("taskDetails.auditTrail")}</h2>
          </div>
        </div>
        {auditEvents.length > 0 ? (
          <div className="log-feed">
            {auditEvents.map((event) => (
              <div className="log-line" key={event.id}>
                <strong>{event.event_type}</strong>{" "}
                {event.summary ?? t("common.none")}{" "}
                <span>{formatDateTime(event.created_at, language, t("common.noSignal"))}</span>
              </div>
            ))}
          </div>
        ) : (
          <div className="placeholder-copy">{t("taskDetails.noTimeline")}</div>
        )}
      </section>
    </>
  );
}

function normalizePlanSnapshot(value: unknown): string[] {
  if (!value) {
    return [];
  }
  if (typeof value === "string") {
    return [value];
  }
  if (!Array.isArray(value)) {
    return [];
  }
  return value
    .map((item) => {
      if (typeof item === "string") {
        return item;
      }
      if (item && typeof item === "object") {
        const record = item as Record<string, unknown>;
        if (typeof record.title === "string") {
          return record.title;
        }
        if (typeof record.summary === "string") {
          return record.summary;
        }
      }
      return null;
    })
    .filter((item): item is string => Boolean(item));
}
