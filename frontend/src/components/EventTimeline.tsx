import { AuditEvent } from "../lib/api/types";
import { formatDateTime } from "../lib/format";
import { Language } from "../lib/i18n";

interface EventTimelineProps {
  events: AuditEvent[];
  language: Language;
}

export function EventTimeline({ events, language }: EventTimelineProps) {
  return (
    <ol className="timeline-list">
      {events.map((event) => (
        <li key={event.id} className="timeline-item">
          <div className="timeline-dot" />
          <div className="timeline-content">
            <div className="timeline-topline">
              <strong>{event.event_type}</strong>
              <span className="microcopy">
                {formatDateTime(event.created_at, language, "No signal")}
              </span>
            </div>
            <p>{event.summary ?? event.reason ?? "No summary"}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}
