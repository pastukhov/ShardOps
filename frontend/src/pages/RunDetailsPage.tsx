import { Link, useParams } from "react-router-dom";

import { ArtifactsPanel } from "../components/ArtifactsPanel";
import { EventTimeline } from "../components/EventTimeline";
import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import { useAgents, useRun, useRunEvents } from "../lib/hooks/useControlPlane";
import { useI18n } from "../lib/i18n";
import { formatDateTime } from "../lib/format";

export function RunDetailsPage() {
  const { runId } = useParams();
  const { language } = useI18n();
  const runQuery = useRun(runId ?? "");
  const eventsQuery = useRunEvents(runId ?? "");
  const agentsQuery = useAgents();

  if (!runId) {
    return (
      <StatePanel title="Missing run id" description="Open a run from a task details page.">
        <Link className="ghost-button" to="/tasks">
          Back to tasks
        </Link>
      </StatePanel>
    );
  }

  if (runQuery.isLoading || eventsQuery.isLoading || agentsQuery.isLoading) {
    return (
      <StatePanel title="Run details" description="Loading run timeline">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (runQuery.error || eventsQuery.error || !runQuery.data) {
    return (
      <StatePanel
        title="Run details"
        description={runQuery.error?.message ?? eventsQuery.error?.message ?? "Run not found"}
      >
        <button className="ghost-button" onClick={() => runQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const run = runQuery.data;
  const agent = (agentsQuery.data?.items ?? []).find((item) => item.id === run.agent_id);
  const events = eventsQuery.data?.items ?? [];

  return (
    <>
      <PageHeader
        eyebrow="Execution Trace"
        title={`Run #${run.run_number}`}
        description="Inspect lifecycle events, summaries, and produced artifacts."
      >
        <div className="metric-ribbon">
          <div>
            <strong>
              <StatusPill value={run.status} />
            </strong>
            <span>Status</span>
          </div>
          <div>
            <strong>{agent?.name ?? "Unknown agent"}</strong>
            <span>{agent?.agent_type ?? "Unassigned"}</span>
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
      <ArtifactsPanel runId={runId} title="Linked artifacts" language={language} />
    </>
  );
}
