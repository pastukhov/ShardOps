import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  approveDelivery,
  approveTask,
  cancelTask,
  checkRepository,
  cleanupWorkspace,
  createRepository,
  dispatch,
  getDelivery,
  getRepository,
  getTask,
  getRun,
  getRunEvents,
  getWorkspace,
  listAgents,
  listArtifacts,
  listDeliveries,
  listExecutionProfiles,
  listProjects,
  listRepositories,
  listRuns,
  listTasks,
  listWorkspaces,
  prepareDelivery,
  rejectDelivery,
  rejectTask,
  retainWorkspace,
  retryTask,
  reviewDelivery,
} from "../api/endpoints";
import { DeliveryPrepareInput, WorkspaceRetentionPolicy } from "../api/types";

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

export function useRepositories(filters?: { projectId?: string; status?: string }) {
  return useQuery({
    queryKey: ["repositories", filters ?? {}],
    queryFn: () => listRepositories(filters),
  });
}

export function useRepository(repositoryId: string) {
  return useQuery({
    queryKey: ["repository", repositoryId],
    queryFn: () => getRepository(repositoryId),
    enabled: Boolean(repositoryId),
  });
}

export function useTask(taskId: string) {
  return useQuery({
    queryKey: ["task", taskId],
    queryFn: () => getTask(taskId),
    enabled: Boolean(taskId),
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

export function useArtifacts(params: {
  taskId?: string;
  runId?: string;
  projectId?: string;
  goalId?: string;
  repositoryId?: string;
  workspaceId?: string;
  deliveryId?: string;
}) {
  return useQuery({
    queryKey: ["artifacts", params],
    queryFn: () => listArtifacts(params),
    enabled: Boolean(
      params.taskId ||
        params.runId ||
        params.projectId ||
        params.goalId ||
        params.repositoryId ||
        params.workspaceId ||
        params.deliveryId,
    ),
  });
}

export function useWorkspaces(filters?: { runId?: string; repositoryId?: string; status?: string }) {
  return useQuery({
    queryKey: ["workspaces", filters ?? {}],
    queryFn: () => listWorkspaces(filters),
    enabled: Boolean(filters?.runId || filters?.repositoryId || filters?.status),
  });
}

export function useWorkspace(workspaceId: string) {
  return useQuery({
    queryKey: ["workspace", workspaceId],
    queryFn: () => getWorkspace(workspaceId),
    enabled: Boolean(workspaceId),
  });
}

export function useWorkspaceByRun(runId: string) {
  return useQuery({
    queryKey: ["workspace-by-run", runId],
    queryFn: async () => {
      const response = await listWorkspaces({ runId });
      return response.items[0] ?? null;
    },
    enabled: Boolean(runId),
  });
}

export function useDeliveries(filters?: { runId?: string; repositoryId?: string; status?: string }) {
  return useQuery({
    queryKey: ["deliveries", filters ?? {}],
    queryFn: () => listDeliveries(filters),
    enabled: Boolean(filters?.runId || filters?.repositoryId || filters?.status),
  });
}

export function useDelivery(deliveryId: string) {
  return useQuery({
    queryKey: ["delivery", deliveryId],
    queryFn: () => getDelivery(deliveryId),
    enabled: Boolean(deliveryId),
  });
}

export function useDeliveryByRun(runId: string) {
  return useQuery({
    queryKey: ["delivery-by-run", runId],
    queryFn: async () => {
      const response = await listDeliveries({ runId });
      return response.items[0] ?? null;
    },
    enabled: Boolean(runId),
  });
}

export function useExecutionProfiles() {
  return useQuery({
    queryKey: ["execution-profiles"],
    queryFn: listExecutionProfiles,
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

function invalidateRepositoryQueries(queryClient: ReturnType<typeof useQueryClient>, repositoryId?: string) {
  queryClient.invalidateQueries({ queryKey: ["repositories"] });
  if (repositoryId) {
    queryClient.invalidateQueries({ queryKey: ["repository", repositoryId] });
    queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    queryClient.invalidateQueries({ queryKey: ["deliveries"] });
    queryClient.invalidateQueries({ queryKey: ["artifacts"] });
  }
}

function invalidateWorkspaceQueries(queryClient: ReturnType<typeof useQueryClient>, workspaceId?: string) {
  queryClient.invalidateQueries({ queryKey: ["workspaces"] });
  queryClient.invalidateQueries({ queryKey: ["workspace-by-run"] });
  if (workspaceId) {
    queryClient.invalidateQueries({ queryKey: ["workspace", workspaceId] });
  }
  queryClient.invalidateQueries({ queryKey: ["artifacts"] });
}

function invalidateDeliveryQueries(queryClient: ReturnType<typeof useQueryClient>, deliveryId?: string) {
  queryClient.invalidateQueries({ queryKey: ["deliveries"] });
  queryClient.invalidateQueries({ queryKey: ["delivery-by-run"] });
  if (deliveryId) {
    queryClient.invalidateQueries({ queryKey: ["delivery", deliveryId] });
  }
  queryClient.invalidateQueries({ queryKey: ["artifacts"] });
  queryClient.invalidateQueries({ queryKey: ["run-events"] });
}

export function useApproveTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, note }: { id: string; note?: string }) => approveTask(id, note),
    onSuccess: (_, variables) => invalidateTaskQueries(queryClient, variables.id),
  });
}

export function useCreateRepository() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createRepository,
    onSuccess: (repository) => invalidateRepositoryQueries(queryClient, repository.id),
  });
}

export function useCheckRepository() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ repositoryId }: { repositoryId: string }) => checkRepository(repositoryId),
    onSuccess: (_, variables) => invalidateRepositoryQueries(queryClient, variables.repositoryId),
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

export function useRetainWorkspace() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      workspaceId,
      retentionPolicy,
    }: {
      workspaceId: string;
      retentionPolicy?: WorkspaceRetentionPolicy;
    }) => retainWorkspace(workspaceId, { retention_policy: retentionPolicy }),
    onSuccess: (workspace) => invalidateWorkspaceQueries(queryClient, workspace.id),
  });
}

export function useCleanupWorkspace() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ workspaceId }: { workspaceId: string }) => cleanupWorkspace(workspaceId),
    onSuccess: (workspace) => invalidateWorkspaceQueries(queryClient, workspace.id),
  });
}

export function usePrepareDelivery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: DeliveryPrepareInput) => prepareDelivery(payload),
    onSuccess: (delivery) => invalidateDeliveryQueries(queryClient, delivery.id),
  });
}

export function useReviewDelivery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ deliveryId, reviewNotes }: { deliveryId: string; reviewNotes?: string | null }) =>
      reviewDelivery(deliveryId, { review_notes: reviewNotes ?? null }),
    onSuccess: (delivery) => invalidateDeliveryQueries(queryClient, delivery.id),
  });
}

export function useApproveDelivery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ deliveryId, reviewNotes }: { deliveryId: string; reviewNotes?: string | null }) =>
      approveDelivery(deliveryId, { review_notes: reviewNotes ?? null }),
    onSuccess: (delivery) => invalidateDeliveryQueries(queryClient, delivery.id),
  });
}

export function useRejectDelivery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ deliveryId, reviewNotes }: { deliveryId: string; reviewNotes?: string | null }) =>
      rejectDelivery(deliveryId, { review_notes: reviewNotes ?? null }),
    onSuccess: (delivery) => invalidateDeliveryQueries(queryClient, delivery.id),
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
