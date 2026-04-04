import { Agent, Project, TaskStatus } from "../lib/api/types";

interface TaskFiltersProps {
  status: string;
  agentId: string;
  projectId: string;
  agents: Agent[];
  projects: Project[];
  onStatusChange: (value: string) => void;
  onAgentChange: (value: string) => void;
  onProjectChange: (value: string) => void;
}

const taskStatuses: TaskStatus[] = [
  "new",
  "planned",
  "ready",
  "running",
  "blocked",
  "failed",
  "done",
  "cancelled",
];

export function TaskFilters({
  status,
  agentId,
  projectId,
  agents,
  projects,
  onStatusChange,
  onAgentChange,
  onProjectChange,
}: TaskFiltersProps) {
  return (
    <section className="toolbar-card filter-grid">
      <label className="search-field">
        <span>Status</span>
        <select value={status} onChange={(event) => onStatusChange(event.target.value)}>
          <option value="">All statuses</option>
          {taskStatuses.map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </select>
      </label>
      <label className="search-field">
        <span>Agent</span>
        <select value={agentId} onChange={(event) => onAgentChange(event.target.value)}>
          <option value="">All agents</option>
          {agents.map((agent) => (
            <option key={agent.id} value={agent.id}>
              {agent.name}
            </option>
          ))}
        </select>
      </label>
      <label className="search-field">
        <span>Project</span>
        <select value={projectId} onChange={(event) => onProjectChange(event.target.value)}>
          <option value="">All projects</option>
          {projects.map((project) => (
            <option key={project.id} value={project.id}>
              {project.name}
            </option>
          ))}
        </select>
      </label>
    </section>
  );
}
