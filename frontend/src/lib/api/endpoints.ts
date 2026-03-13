import {
  AuditEventListResponse,
  ApprovalListResponse,
  ApprovalRequest,
  DemoExecuteResponse,
  DemoPlanResponse,
  DemoRunResponse,
  Goal,
  GoalCreateInput,
  GoalListResponse,
  GoalStatusResponse,
  Task,
  TaskContext,
  TaskCreateInput,
  TaskListResponse,
  TaskReviewInput,
} from "./types";
import { apiRequest } from "./client";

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
  return apiRequest<GoalStatusResponse>(`/goals/${goalId}/pause`, {
    method: "POST",
  });
}

export function resumeGoal(goalId: string) {
  return apiRequest<GoalStatusResponse>(`/goals/${goalId}/resume`, {
    method: "POST",
  });
}

export function cancelGoal(goalId: string) {
  return apiRequest<GoalStatusResponse>(`/goals/${goalId}/cancel`, {
    method: "POST",
  });
}

export function listTasks(params?: {
  goalId?: string;
  status?: string;
  parentTaskId?: string;
  limit?: number;
  offset?: number;
}) {
  const search = new URLSearchParams();
  if (params?.goalId) {
    search.set("goal_id", params.goalId);
  }
  if (params?.status) {
    search.set("status", params.status);
  }
  if (params?.parentTaskId) {
    search.set("parent_task_id", params.parentTaskId);
  }
  if (params?.limit) {
    search.set("limit", String(params.limit));
  }
  if (params?.offset) {
    search.set("offset", String(params.offset));
  }
  const suffix = search.size > 0 ? `?${search.toString()}` : "";
  return apiRequest<TaskListResponse>(`/tasks${suffix}`);
}

export async function listAllTasks(params?: {
  goalId?: string;
  status?: string;
  parentTaskId?: string;
}) {
  const limit = 200;
  let offset = 0;
  let total = 0;
  const items: Task[] = [];

  do {
    const page = await listTasks({ ...params, limit, offset });
    total = page.total;
    items.push(...page.items);
    offset += page.items.length;
    if (page.items.length === 0) {
      break;
    }
  } while (items.length < total);

  return {
    items,
    total,
  };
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

export function retryTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}/retry`, {
    method: "POST",
  });
}

export function cancelTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}/cancel`, {
    method: "POST",
  });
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

export function runDemoExecutorStep(goalId: string, mode: "mixed" | "success" | "block" | "fail" = "mixed") {
  return apiRequest<DemoExecuteResponse>(`/demo/goals/${goalId}/execute-step`, {
    method: "POST",
    body: JSON.stringify({ mode, agent_id: "operator-ui-demo" }),
  });
}

export function runDemoBatch(goalId: string, maxSteps = 5, mode: "mixed" | "success" | "block" | "fail" = "mixed") {
  return apiRequest<DemoRunResponse>(`/demo/goals/${goalId}/run`, {
    method: "POST",
    body: JSON.stringify({ mode, max_steps: maxSteps, agent_id: "operator-ui-demo" }),
  });
}
