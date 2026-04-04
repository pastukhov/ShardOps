import { apiRequest } from "./client";
import {
  Agent,
  AgentListResponse,
  ApprovalListResponse,
  ApprovalRequest,
  ArtifactListResponse,
  AuditEventListResponse,
  DeliveryCreateInput,
  DeliveryListResponse,
  DeliveryPrepareInput,
  DeliveryResponse,
  DeliveryReviewInput,
  DemoExecuteResponse,
  DemoPlanResponse,
  DemoRunResponse,
  DispatchResponse,
  ExecutionProfileListResponse,
  Goal,
  GoalCreateInput,
  GoalListResponse,
  GoalStatusResponse,
  PlanResponse,
  Project,
  ProjectListResponse,
  RepositoryCreateInput,
  RepositoryCheckResponse,
  RepositoryListResponse,
  RepositoryResponse,
  RepositoryUpdateInput,
  Task,
  TaskContext,
  TaskCreateInput,
  TaskListResponse,
  TaskReviewInput,
  TaskRun,
  TaskRunListResponse,
  WorkspaceCreateInput,
  WorkspaceListResponse,
  WorkspaceResponse,
  WorkspaceRetainInput,
  WorkspaceUpdateInput,
} from "./types";

function buildSearch(params: Record<string, string | number | undefined | null>) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  });
  return search.toString() ? `?${search.toString()}` : "";
}

export function listProjects() {
  return apiRequest<ProjectListResponse>("/projects");
}

export function getProject(projectId: string) {
  return apiRequest<Project>(`/projects/${projectId}`);
}

export function createProject(payload: {
  name: string;
  description?: string;
  settings?: Record<string, unknown>;
}) {
  return apiRequest<Project>("/projects", {
    method: "POST",
    body: JSON.stringify({
      name: payload.name,
      description: payload.description ?? null,
      settings: payload.settings ?? {},
    }),
  });
}

export function listAgents() {
  return apiRequest<AgentListResponse>("/agents");
}

export function listRepositories(params?: { projectId?: string; status?: string }) {
  const suffix = buildSearch({
    project_id: params?.projectId,
    status: params?.status,
  });
  return apiRequest<RepositoryListResponse>(`/repositories${suffix}`);
}

export function getRepository(repositoryId: string) {
  return apiRequest<RepositoryResponse>(`/repositories/${repositoryId}`);
}

export function createRepository(payload: RepositoryCreateInput) {
  return apiRequest<RepositoryResponse>("/repositories", {
    method: "POST",
    body: JSON.stringify({
      provider_type: "local",
      default_branch: "main",
      auth_mode_metadata: {},
      ...payload,
    }),
  });
}

export function updateRepository(repositoryId: string, payload: RepositoryUpdateInput) {
  return apiRequest<RepositoryResponse>(`/repositories/${repositoryId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function checkRepository(repositoryId: string) {
  return apiRequest<RepositoryCheckResponse>(`/repositories/${repositoryId}/check`, {
    method: "POST",
  });
}

export function getAgent(agentId: string) {
  return apiRequest<Agent>(`/agents/${agentId}`);
}

export function createAgent(payload: {
  name: string;
  agent_type: string;
  status?: string;
  capabilities?: Record<string, boolean>;
}) {
  return apiRequest<Agent>("/agents", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateAgent(
  agentId: string,
  payload: { status?: string; capabilities?: Record<string, boolean>; last_seen_at?: string | null },
) {
  return apiRequest<Agent>(`/agents/${agentId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listGoals() {
  return apiRequest<GoalListResponse>("/goals");
}

export function createGoal(payload: GoalCreateInput) {
  return apiRequest<Goal>("/goals", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getGoal(goalId: string) {
  return apiRequest<Goal>(`/goals/${goalId}`);
}

export function pauseGoal(goalId: string) {
  return apiRequest<GoalStatusResponse>(`/goals/${goalId}/pause`, { method: "POST" });
}

export function resumeGoal(goalId: string) {
  return apiRequest<GoalStatusResponse>(`/goals/${goalId}/resume`, { method: "POST" });
}

export function cancelGoal(goalId: string) {
  return apiRequest<GoalStatusResponse>(`/goals/${goalId}/cancel`, { method: "POST" });
}

export function planGoal(goalId: string, tasks: Array<Record<string, unknown>>) {
  return apiRequest<PlanResponse>(`/goals/${goalId}/plan`, {
    method: "POST",
    body: JSON.stringify({ tasks }),
  });
}

export function listTasks(params?: {
  goalId?: string;
  goal_id?: string;
  projectId?: string;
  project_id?: string;
  agentId?: string;
  agent_id?: string;
  status?: string;
  parentTaskId?: string;
  parent_task_id?: string;
  limit?: number;
  offset?: number;
}) {
  const suffix = buildSearch({
    goal_id: params?.goal_id ?? params?.goalId,
    project_id: params?.project_id ?? params?.projectId,
    agent_id: params?.agent_id ?? params?.agentId,
    status: params?.status,
    parent_task_id: params?.parent_task_id ?? params?.parentTaskId,
    limit: params?.limit,
    offset: params?.offset,
  });
  return apiRequest<TaskListResponse>(`/tasks${suffix}`);
}

export async function listAllTasks(params?: {
  goalId?: string;
  projectId?: string;
  agentId?: string;
  status?: string;
  parentTaskId?: string;
}) {
  const limit = 200;
  let offset = 0;
  let total = 0;
  const items: Task[] = [];
  do {
    const page = await listTasks({
      goalId: params?.goalId,
      projectId: params?.projectId,
      agentId: params?.agentId,
      status: params?.status,
      parentTaskId: params?.parentTaskId,
      limit,
      offset,
    });
    total = page.total;
    items.push(...page.items);
    offset += page.items.length;
    if (page.items.length === 0) {
      break;
    }
  } while (items.length < total);
  return { items, total };
}

export function createTask(payload: TaskCreateInput) {
  return apiRequest<Task>("/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}`);
}

export function approveTask(taskId: string, note?: string) {
  return apiRequest<Task>(`/tasks/${taskId}/approve`, {
    method: "POST",
    body: JSON.stringify({ note: note ?? null }),
  });
}

export function rejectTask(taskId: string, reason: string) {
  return apiRequest<Task>(`/tasks/${taskId}/reject`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function retryTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}/retry`, { method: "POST" });
}

export function cancelTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}/cancel`, { method: "POST" });
}

export function reviewTask(taskId: string, payload: TaskReviewInput) {
  return apiRequest<Task>(`/tasks/${taskId}/review`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getTaskContext(taskId: string) {
  return apiRequest<TaskContext>(`/tasks/${taskId}/context`);
}

export function listTaskAuditEvents(taskId: string) {
  return apiRequest<AuditEventListResponse>(`/tasks/${taskId}/audit-events`);
}

export function listRuns(taskId: string) {
  return apiRequest<TaskRunListResponse>(`/tasks/${taskId}/runs`);
}

export function getRun(runId: string) {
  return apiRequest<TaskRun>(`/runs/${runId}`);
}

export function getRunEvents(runId: string) {
  return apiRequest<AuditEventListResponse>(`/runs/${runId}/events`);
}

export function executeRun(runId: string) {
  return apiRequest<TaskRun>(`/runs/${runId}/execute`, { method: "POST" });
}

export function listWorkspaces(params?: {
  runId?: string;
  repositoryId?: string;
  status?: string;
}) {
  const suffix = buildSearch({
    run_id: params?.runId,
    repository_id: params?.repositoryId,
    status: params?.status,
  });
  return apiRequest<WorkspaceListResponse>(`/workspaces${suffix}`);
}

export function getWorkspace(workspaceId: string) {
  return apiRequest<WorkspaceResponse>(`/workspaces/${workspaceId}`);
}

export function createWorkspace(payload: WorkspaceCreateInput) {
  return apiRequest<WorkspaceResponse>("/workspaces", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateWorkspace(workspaceId: string, payload: WorkspaceUpdateInput) {
  return apiRequest<WorkspaceResponse>(`/workspaces/${workspaceId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function retainWorkspace(workspaceId: string, payload?: WorkspaceRetainInput) {
  return apiRequest<WorkspaceResponse>(`/workspaces/${workspaceId}/retain`, {
    method: "POST",
    body: JSON.stringify(payload ?? { retention_policy: "retain" }),
  });
}

export function cleanupWorkspace(workspaceId: string) {
  return apiRequest<WorkspaceResponse>(`/workspaces/${workspaceId}/cleanup`, {
    method: "POST",
  });
}

export function listDeliveries(params?: {
  runId?: string;
  repositoryId?: string;
  status?: string;
}) {
  const suffix = buildSearch({
    run_id: params?.runId,
    repository_id: params?.repositoryId,
    status: params?.status,
  });
  return apiRequest<DeliveryListResponse>(`/deliveries${suffix}`);
}

export function getDelivery(deliveryId: string) {
  return apiRequest<DeliveryResponse>(`/deliveries/${deliveryId}`);
}

export function prepareDelivery(payload: DeliveryCreateInput | DeliveryPrepareInput) {
  return apiRequest<DeliveryResponse>("/deliveries", {
    method: "POST",
    body: JSON.stringify({
      delivery_type: "branch_only",
      changed_files_summary: {},
      ...payload,
    }),
  });
}

export function reviewDelivery(deliveryId: string, payload?: DeliveryReviewInput) {
  return apiRequest<DeliveryResponse>(`/deliveries/${deliveryId}/review`, {
    method: "POST",
    body: JSON.stringify(payload ?? {}),
  });
}

export function approveDelivery(deliveryId: string, payload?: DeliveryReviewInput) {
  return apiRequest<DeliveryResponse>(`/deliveries/${deliveryId}/approve`, {
    method: "POST",
    body: JSON.stringify(payload ?? {}),
  });
}

export function rejectDelivery(deliveryId: string, payload?: DeliveryReviewInput) {
  return apiRequest<DeliveryResponse>(`/deliveries/${deliveryId}/reject`, {
    method: "POST",
    body: JSON.stringify(payload ?? {}),
  });
}

export function listExecutionProfiles() {
  return apiRequest<ExecutionProfileListResponse>("/execution-profiles");
}

export function listArtifacts(params: {
  taskId?: string;
  runId?: string;
  projectId?: string;
  goalId?: string;
  repositoryId?: string;
  workspaceId?: string;
  deliveryId?: string;
} = {}) {
  const suffix = buildSearch({
    task_id: params.taskId,
    run_id: params.runId,
    project_id: params.projectId,
    goal_id: params.goalId,
    repository_id: params.repositoryId,
    workspace_id: params.workspaceId,
    delivery_id: params.deliveryId,
  });
  return apiRequest<ArtifactListResponse>(`/artifacts${suffix}`);
}

export async function getArtifactContent(artifactId: string) {
  const response = await fetch(
    `${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api"}/artifacts/${artifactId}/content`,
  );
  if (!response.ok) {
    throw new Error(`Failed to load artifact ${artifactId}`);
  }
  return response.text();
}

export function dispatch() {
  return apiRequest<DispatchResponse>("/scheduler/dispatch", { method: "POST" });
}

export function listApprovalRequests(status?: string) {
  const suffix = status ? `?status=${encodeURIComponent(status)}` : "";
  return apiRequest<ApprovalListResponse>(`/approval-requests${suffix}`);
}

export function approveRequest(approvalId: string, resolvedBy: string) {
  return apiRequest<ApprovalRequest>(`/approval-requests/${approvalId}/approve`, {
    method: "POST",
    body: JSON.stringify({ resolved_by: resolvedBy || null }),
  });
}

export function rejectRequest(approvalId: string, resolvedBy: string) {
  return apiRequest<ApprovalRequest>(`/approval-requests/${approvalId}/reject`, {
    method: "POST",
    body: JSON.stringify({ resolved_by: resolvedBy || null }),
  });
}

export function runDemoPlanner(goalId: string) {
  return apiRequest<DemoPlanResponse>(`/demo/goals/${goalId}/plan`, {
    method: "POST",
  });
}

export function runDemoExecutorStep(
  goalId: string,
  mode: "mixed" | "success" | "block" | "fail" = "mixed",
) {
  return apiRequest<DemoExecuteResponse>(`/demo/goals/${goalId}/execute-step`, {
    method: "POST",
    body: JSON.stringify({ mode, agent_id: "operator-ui-demo" }),
  });
}

export function runDemoBatch(
  goalId: string,
  maxSteps = 5,
  mode: "mixed" | "success" | "block" | "fail" = "mixed",
) {
  return apiRequest<DemoRunResponse>(`/demo/goals/${goalId}/run`, {
    method: "POST",
    body: JSON.stringify({ mode, max_steps: maxSteps, agent_id: "operator-ui-demo" }),
  });
}
