import { useMemo, useState } from "react";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { TaskCard } from "../components/TaskCard";
import { TaskFilters } from "../components/TaskFilters";
import { useAgents, useProjects, useTasks } from "../lib/hooks/useControlPlane";
import { useI18n } from "../lib/i18n";

export function TaskBoardPage() {
  const { language } = useI18n();
  const [status, setStatus] = useState("");
  const [agentId, setAgentId] = useState("");
  const [projectId, setProjectId] = useState("");

  const tasksQuery = useTasks({
    status: status || undefined,
    agentId: agentId || undefined,
    projectId: projectId || undefined,
  });
  const projectsQuery = useProjects();
  const agentsQuery = useAgents();

  const agentNames = useMemo(
    () => new Map((agentsQuery.data?.items ?? []).map((agent) => [agent.id, agent.name])),
    [agentsQuery.data?.items],
  );

  if (tasksQuery.isLoading || projectsQuery.isLoading || agentsQuery.isLoading) {
    return (
      <StatePanel title="Task board" description="Loading tasks">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (tasksQuery.error || projectsQuery.error || agentsQuery.error) {
    return (
      <StatePanel
        title="Task board"
        description={
          tasksQuery.error?.message ?? projectsQuery.error?.message ?? agentsQuery.error?.message
        }
      >
        <button className="ghost-button" onClick={() => tasksQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const tasks = tasksQuery.data?.items ?? [];

  return (
    <>
      <PageHeader
        eyebrow="Operator Queue"
        title="Task Board"
        description="Filter ready, blocked, and running work across projects and agents."
      />
      <TaskFilters
        status={status}
        agentId={agentId}
        projectId={projectId}
        agents={agentsQuery.data?.items ?? []}
        projects={projectsQuery.data?.items ?? []}
        onStatusChange={setStatus}
        onAgentChange={setAgentId}
        onProjectChange={setProjectId}
      />
      {tasks.length === 0 ? (
        <StatePanel title="Task board" description="No tasks found">
          <div className="placeholder-copy">No tasks found</div>
        </StatePanel>
      ) : (
        <section className="goals-grid" data-testid="task-board-list">
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              agentName={task.assigned_agent_id ? agentNames.get(task.assigned_agent_id) : null}
              language={language}
              hasDependencies={task.status === "planned"}
            />
          ))}
        </section>
      )}
    </>
  );
}
