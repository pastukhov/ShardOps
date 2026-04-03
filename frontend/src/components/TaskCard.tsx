import { Link } from "react-router-dom";

import { Task } from "../lib/api/types";
import { formatDateTime } from "../lib/format";
import { Language } from "../lib/i18n";
import { StatusPill } from "./StatusPill";

interface TaskCardProps {
  task: Task;
  agentName?: string | null;
  language: Language;
  hasDependencies?: boolean;
}

export function TaskCard({ task, agentName, language, hasDependencies = false }: TaskCardProps) {
  return (
    <Link className="task-card" to={`/tasks/${task.id}`}>
      <div className="task-card-topline">
        <StatusPill value={task.status} />
        <span className="microcopy">P{task.priority}</span>
      </div>
      <div>
        <h3>{task.title}</h3>
        <p>{task.description}</p>
      </div>
      <dl className="detail-list dense-list">
        <div>
          <dt>Agent</dt>
          <dd>{agentName ?? "Unassigned"}</dd>
        </div>
        <div>
          <dt>Dependencies</dt>
          <dd>{hasDependencies ? "Blocked by deps" : "Independent"}</dd>
        </div>
        <div>
          <dt>Updated</dt>
          <dd>{formatDateTime(task.updated_at, language, "No signal")}</dd>
        </div>
      </dl>
    </Link>
  );
}
