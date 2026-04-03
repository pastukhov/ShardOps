import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  approveTask,
  cancelTask,
  dispatch,
  getRun,
  getRunEvents,
  listAgents,
  listArtifacts,
  listProjects,
  listRuns,
  listTasks,
  rejectTask,
  retryTask,
} from "../api/endpoints";

export function useProjects() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
  });
}

export function useAgents() {
  return useQuery({
    queryKey: ["agents"],
    queryFn: listAgents,
  });
}

export function useTasks(filters?: {
  status?: string;
  goalId?: string;
  projectId?: string;
  agentId?: string;
  parentTaskId?: string;
}) {
  return useQuery({
    queryKey: ["tasks", filters ?? {}],
    queryFn: () =>
      listTasks({
        status: filters?.status,
        goalId: filters?.goalId,
        projectId: filters?.projectId,
        agentId: filters?.agentId,
        parentTaskId: filters?.parentTaskId,
      }),
  });
}

export function useTaskRuns(taskId: string) {
  return useQuery({
    queryKey: ["task-runs", taskId],
    queryFn: () => listRuns(taskId),
    enabled: Boolean(taskId),
  });
}

export function useRun(runId: string) {
  return useQuery({
    queryKey: ["run", runId],
    queryFn: () => getRun(runId),
    enabled: Boolean(runId),
  });
}

export function useRunEvents(runId: string) {
  return useQuery({
    queryKey: ["run-events", runId],
    queryFn: () => getRunEvents(runId),
    enabled: Boolean(runId),
  });
}

export function useArtifacts(params: { taskId?: string; runId?: string }) {
  return useQuery({
    queryKey: ["artifacts", params],
    queryFn: () => listArtifacts(params),
    enabled: Boolean(params.taskId || params.runId),
  });
}

function invalidateTaskQueries(queryClient: ReturnType<typeof useQueryClient>, taskId?: string) {
  queryClient.invalidateQueries({ queryKey: ["tasks"] });
  if (taskId) {
    queryClient.invalidateQueries({ queryKey: ["task", taskId] });
    queryClient.invalidateQueries({ queryKey: ["task", taskId, "context"] });
    queryClient.invalidateQueries({ queryKey: ["task-runs", taskId] });
    queryClient.invalidateQueries({ queryKey: ["artifacts"] });
  }
}

export function useApproveTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, note }: { id: string; note?: string }) => approveTask(id, note),
    onSuccess: (_, variables) => invalidateTaskQueries(queryClient, variables.id),
  });
}

export function useRejectTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) => rejectTask(id, reason),
    onSuccess: (_, variables) => invalidateTaskQueries(queryClient, variables.id),
  });
}

export function useRetryTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id }: { id: string }) => retryTask(id),
    onSuccess: (_, variables) => invalidateTaskQueries(queryClient, variables.id),
  });
}

export function useCancelTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id }: { id: string }) => cancelTask(id),
    onSuccess: (_, variables) => invalidateTaskQueries(queryClient, variables.id),
  });
}

export function useDispatch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: dispatch,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tasks"] });
      queryClient.invalidateQueries({ queryKey: ["agents"] });
    },
  });
}
