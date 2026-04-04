import { AuditEvent, ExecutionProfileDescriptor, TaskRun } from "../lib/api/types";
import { titleCase } from "../lib/format";
import { StatusPill } from "./StatusPill";

interface PolicyPanelProps {
  run: TaskRun;
  events: AuditEvent[];
  profileDescriptor: ExecutionProfileDescriptor | null;
}

function formatActionLabel(name: string) {
  return titleCase(name.replace(/^can_/, "").replace(/_/g, " "));
}

export function PolicyPanel({ run, events, profileDescriptor }: PolicyPanelProps) {
  const deniedEvents = events.filter((event) => event.event_type === "policy_denied");
  const allowedActions = Object.entries(profileDescriptor?.allowed_actions ?? {});

  return (
    <section className="state-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Policy</p>
          <h2>Execution profile</h2>
        </div>
        <StatusPill value={run.execution_profile} />
      </div>
      <dl className="detail-list">
        <div>
          <dt>Profile</dt>
          <dd>{titleCase(run.execution_profile)}</dd>
        </div>
        <div>
          <dt>Allowed actions</dt>
          <dd>
            <div className="filter-chip-row">
              {allowedActions.length > 0 ? (
                allowedActions.map(([name, allowed]) => (
                  <span className={`filter-chip${allowed ? " active" : ""}`} key={name}>
                    {formatActionLabel(name)}
                  </span>
                ))
              ) : (
                <span className="placeholder-copy">No profile descriptor loaded</span>
              )}
            </div>
          </dd>
        </div>
      </dl>
      <div className="section-heading">
        <div>
          <p className="eyebrow">Policy denials</p>
          <h3>Blocked actions</h3>
        </div>
      </div>
      {deniedEvents.length === 0 ? (
        <p className="placeholder-copy">No policy denials recorded</p>
      ) : (
        <ul className="stack-list">
          {deniedEvents.map((event) => (
            <li className="inline-card" key={event.id}>
              <div>
                <strong>{event.reason ?? event.summary ?? event.event_type}</strong>
                <p className="microcopy">{event.summary ?? "No summary"}</p>
                <p className="microcopy">
                  Profile: {titleCase(String(event.payload_json?.execution_profile ?? run.execution_profile))}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
