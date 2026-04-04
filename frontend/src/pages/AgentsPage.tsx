import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import { useAgents } from "../lib/hooks/useControlPlane";
import { formatDateTime } from "../lib/format";
import { useI18n } from "../lib/i18n";

export function AgentsPage() {
  const { language } = useI18n();
  const agentsQuery = useAgents();

  if (agentsQuery.isLoading) {
    return (
      <StatePanel title="Agents" description="Loading registered agents">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (agentsQuery.error) {
    return (
      <StatePanel title="Agents" description={agentsQuery.error.message}>
        <button className="ghost-button" onClick={() => agentsQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const agents = agentsQuery.data?.items ?? [];

  return (
    <>
      <PageHeader
        eyebrow="Execution Fleet"
        title="Agents"
        description="Track availability, execution capability, and recent heartbeat state."
      />
      {agents.length === 0 ? (
        <StatePanel title="Agents" description="No agents registered">
          <div className="placeholder-copy">No agents registered</div>
        </StatePanel>
      ) : (
        <section className="goals-grid">
          {agents.map((agent) => (
            <article className="goal-card" key={agent.id}>
              <div className="goal-card-topline">
                <StatusPill value={agent.status} />
                <span className="microcopy">{agent.agent_type}</span>
              </div>
              <div>
                <h3>{agent.name}</h3>
                <p>Last seen {formatDateTime(agent.last_seen_at, language, "No signal")}</p>
              </div>
              <div className="chip-row">
                {Object.entries(agent.capabilities)
                  .filter(([, enabled]) => enabled)
                  .map(([capability]) => (
                    <span className="capability-chip" key={capability}>
                      {capability}
                    </span>
                  ))}
              </div>
            </article>
          ))}
        </section>
      )}
    </>
  );
}
