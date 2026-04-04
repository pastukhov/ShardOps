import { Link, useParams } from "react-router-dom";

import { ArtifactsPanel } from "../components/ArtifactsPanel";
import { ChangedFilesPanel } from "../components/ChangedFilesPanel";
import { DeliveryPanel } from "../components/DeliveryPanel";
import { EventTimeline } from "../components/EventTimeline";
import { PageHeader } from "../components/PageHeader";
import { PolicyPanel } from "../components/PolicyPanel";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import { WorkspacePanel } from "../components/WorkspacePanel";
import {
  useAgents,
  useApproveDelivery,
  useArtifacts,
  useDeliveryByRun,
  useExecutionProfiles,
  usePrepareDelivery,
  useRejectDelivery,
  useRepository,
  useRetryTask,
  useReviewDelivery,
  useRun,
  useRunEvents,
  useTask,
  useWorkspaceByRun,
} from "../lib/hooks/useControlPlane";
import { formatDateTime, titleCase } from "../lib/format";
import { useI18n } from "../lib/i18n";

function parseJson(content: string | null | undefined): unknown | null {
  if (!content) {
    return null;
  }
  try {
    return JSON.parse(content) as unknown;
  } catch {
    return null;
  }
}

export function RunDetailsPage() {
  const { runId } = useParams();
  const { language } = useI18n();
  const runQuery = useRun(runId ?? "");
  const eventsQuery = useRunEvents(runId ?? "");
  const agentsQuery = useAgents();

  const taskQuery = useTask(runQuery.data?.task_id ?? "");
  const workspaceQuery = useWorkspaceByRun(runId ?? "");
  const repositoryQuery = useRepository(workspaceQuery.data?.repository_id ?? "");
  const deliveryQuery = useDeliveryByRun(runId ?? "");
  const profilesQuery = useExecutionProfiles();
  const artifactsQuery = useArtifacts({ runId });

  const prepareDeliveryMutation = usePrepareDelivery();
  const reviewDeliveryMutation = useReviewDelivery();
  const approveDeliveryMutation = useApproveDelivery();
  const rejectDeliveryMutation = useRejectDelivery();
  const retryTaskMutation = useRetryTask();

  if (!runId) {
    return (
      <StatePanel title="Missing run id" description="Open a run from a task details page.">
        <Link className="ghost-button" to="/tasks">
          Back to tasks
        </Link>
      </StatePanel>
    );
  }

  const isLoading =
    runQuery.isLoading ||
    eventsQuery.isLoading ||
    agentsQuery.isLoading ||
    taskQuery.isLoading ||
    workspaceQuery.isLoading ||
    deliveryQuery.isLoading ||
    profilesQuery.isLoading ||
    artifactsQuery.isLoading ||
    repositoryQuery.isLoading;

  if (isLoading) {
    return (
      <StatePanel title="Run details" description="Loading run timeline and repository-backed context">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  const errorMessage =
    runQuery.error?.message ??
    eventsQuery.error?.message ??
    taskQuery.error?.message ??
    workspaceQuery.error?.message ??
    deliveryQuery.error?.message ??
    profilesQuery.error?.message ??
    artifactsQuery.error?.message ??
    repositoryQuery.error?.message;

  if (errorMessage || !runQuery.data || !taskQuery.data) {
    return (
      <StatePanel title="Run details" description={errorMessage ?? "Run not found"}>
        <button className="ghost-button" onClick={() => runQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const run = runQuery.data;
  const task = taskQuery.data;
  const agent = (agentsQuery.data?.items ?? []).find((item) => item.id === run.agent_id);
  const events = eventsQuery.data?.items ?? [];
  const workspace = workspaceQuery.data ?? null;
  const delivery = deliveryQuery.data ?? null;
  const repository = repositoryQuery.data ?? null;
  const artifacts = artifactsQuery.data?.items ?? [];
  const profileDescriptor =
    profilesQuery.data?.items.find((item) => item.profile === run.execution_profile) ?? null;
  const commitArtifact = artifacts.find((artifact) => artifact.artifact_type === "commit_metadata_json");
  const changedFilesArtifact = artifacts.find(
    (artifact) => artifact.artifact_type === "changed_files_json",
  );
  const commitMetadata = parseJson(commitArtifact?.content_text) as Record<string, unknown> | null;
  const changedFilesSummary = parseJson(
    changedFilesArtifact?.content_text,
  ) as Record<string, unknown> | null;

  const busy =
    prepareDeliveryMutation.isPending ||
    reviewDeliveryMutation.isPending ||
    approveDeliveryMutation.isPending ||
    rejectDeliveryMutation.isPending ||
    retryTaskMutation.isPending;

  const preparePayload = (delivery_type: "branch_only" | "pr_ready") => ({
    run_id: run.id,
    repository_id: repository?.id ?? workspace?.repository_id ?? null,
    branch_name:
      workspace?.branch_name ??
      (typeof commitMetadata?.branch_name === "string" ? commitMetadata.branch_name : null) ??
      `shardops/run/${run.id}`,
    commit_sha:
      typeof commitMetadata?.commit_sha === "string" ? commitMetadata.commit_sha : null,
    delivery_type,
    target_ref: repository?.default_branch ?? "main",
    changed_files_summary: changedFilesSummary ?? {},
    review_notes: "Prepared from the operator UI",
  });

  return (
    <>
      <PageHeader
        eyebrow="Execution Trace"
        title={`Run #${run.run_number}`}
        description={task.description}
      >
        <div className="metric-ribbon">
          <div>
            <strong>
              <StatusPill value={run.status} />
            </strong>
            <span>Status</span>
          </div>
          <div>
            <strong>
              <Link className="inline-link" to={`/tasks/${task.id}`}>
                {task.title}
              </Link>
            </strong>
            <span>Task</span>
          </div>
          <div>
            <strong>{agent?.name ?? "Unknown agent"}</strong>
            <span>{agent?.agent_type ?? "Unassigned"}</span>
          </div>
          <div>
            <strong>{titleCase(run.execution_profile)}</strong>
            <span>Profile</span>
          </div>
          <div>
            <strong>{formatDateTime(run.started_at, language, "No signal")}</strong>
            <span>Started</span>
          </div>
          <div>
            <strong>{formatDateTime(run.finished_at, language, "No signal")}</strong>
            <span>Finished</span>
          </div>
        </div>
      </PageHeader>

      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Outcome</p>
              <h2>Exit summary</h2>
            </div>
          </div>
          <p>{run.exit_summary ?? "No exit summary"}</p>
          {run.error_summary ? (
            <>
              <p className="eyebrow">Error</p>
              <p>{run.error_summary}</p>
            </>
          ) : null}
        </article>
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Timeline</p>
              <h2>Run events</h2>
            </div>
          </div>
          {events.length === 0 ? (
            <p className="placeholder-copy">No events recorded</p>
          ) : (
            <EventTimeline events={events} language={language} />
          )}
        </article>
      </section>

      {workspace ? (
        <WorkspacePanel
          executionProfile={run.execution_profile}
          language={language}
          repository={repository}
          workspace={workspace}
        />
      ) : (
        <StatePanel title="Workspace" description="No workspace recorded for this run">
          <div className="placeholder-copy">No workspace recorded for this run</div>
        </StatePanel>
      )}

      <section className="two-column-grid">
        <ChangedFilesPanel artifacts={artifacts} />
        <PolicyPanel events={events} profileDescriptor={profileDescriptor} run={run} />
      </section>

      <DeliveryPanel
        busy={busy}
        delivery={delivery}
        repository={repository}
        workspace={workspace}
        onApprove={
          delivery
            ? () =>
                approveDeliveryMutation.mutate({
                  deliveryId: delivery.id,
                  reviewNotes: "Approved from the operator UI",
                })
            : undefined
        }
        onPrepareBranchOnly={
          !delivery ? () => prepareDeliveryMutation.mutate(preparePayload("branch_only")) : undefined
        }
        onPreparePullRequest={
          !delivery ? () => prepareDeliveryMutation.mutate(preparePayload("pr_ready")) : undefined
        }
        onReject={
          delivery
            ? () =>
                rejectDeliveryMutation.mutate({
                  deliveryId: delivery.id,
                  reviewNotes: "Rejected from the operator UI",
                })
            : undefined
        }
        onRetry={() => retryTaskMutation.mutate({ id: task.id })}
        onReview={
          delivery
            ? () =>
                reviewDeliveryMutation.mutate({
                  deliveryId: delivery.id,
                  reviewNotes: "Reviewed from the operator UI",
                })
            : undefined
        }
      />

      <ArtifactsPanel runId={runId} title="Linked artifacts" language={language} />
    </>
  );
}
