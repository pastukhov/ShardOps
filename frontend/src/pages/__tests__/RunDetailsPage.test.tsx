import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RunDetailsPage } from "../RunDetailsPage";
import { renderWithProviders } from "../../test/render";

const useRun = vi.fn();
const useRunEvents = vi.fn();
const useAgents = vi.fn();
const useWorkspaceByRun = vi.fn();
const useDeliveryByRun = vi.fn();
const useExecutionProfiles = vi.fn();
const useRepository = vi.fn();
const useTask = vi.fn();
const useArtifacts = vi.fn();
const usePrepareDelivery = vi.fn();
const useReviewDelivery = vi.fn();
const useApproveDelivery = vi.fn();
const useRejectDelivery = vi.fn();
const useRetryTask = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useRun: (...args: unknown[]) => useRun(...args),
  useRunEvents: (...args: unknown[]) => useRunEvents(...args),
  useAgents: () => useAgents(),
  useWorkspaceByRun: (...args: unknown[]) => useWorkspaceByRun(...args),
  useDeliveryByRun: (...args: unknown[]) => useDeliveryByRun(...args),
  useExecutionProfiles: () => useExecutionProfiles(),
  useRepository: (...args: unknown[]) => useRepository(...args),
  useTask: (...args: unknown[]) => useTask(...args),
  useArtifacts: (...args: unknown[]) => useArtifacts(...args),
  usePrepareDelivery: () => usePrepareDelivery(),
  useReviewDelivery: () => useReviewDelivery(),
  useApproveDelivery: () => useApproveDelivery(),
  useRejectDelivery: () => useRejectDelivery(),
  useRetryTask: () => useRetryTask(),
}));

vi.mock("../../components/ArtifactsPanel", () => ({
  ArtifactsPanel: ({ title }: { title: string }) => <div>{title}</div>,
}));
vi.mock("../../components/WorkspacePanel", () => ({
  WorkspacePanel: () => <div>Workspace panel</div>,
}));
vi.mock("../../components/ChangedFilesPanel", () => ({
  ChangedFilesPanel: () => <div>Changed files panel</div>,
}));
vi.mock("../../components/DeliveryPanel", () => ({
  DeliveryPanel: () => <div>Delivery panel</div>,
}));
vi.mock("../../components/PolicyPanel", () => ({
  PolicyPanel: () => <div>Policy panel</div>,
}));

describe("RunDetailsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAgents.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [{ id: "agent-1", name: "Executor", agent_type: "executor" }] },
    });
    useWorkspaceByRun.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        id: "workspace-1",
        run_id: "run-1",
        repository_id: "repo-1",
        path: "/tmp/workspace",
        base_revision: "abc123",
        branch_name: "feat/test",
        status: "completed",
        last_used_at: null,
        retention_policy: "retain_until_cleanup",
        cleanup_state: "none",
        cleanup_requested_at: null,
        cleanup_completed_at: null,
        metadata_summary: "Workspace ready",
      },
    });
    useDeliveryByRun.mockReturnValue({
      isLoading: false,
      error: null,
      data: null,
    });
    useExecutionProfiles.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [{ profile: "repo_modify_and_commit", allowed_actions: { can_commit_changes: true } }],
      },
    });
    useRepository.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        id: "repo-1",
        project_id: "project-1",
        name: "control-room",
        provider_type: "local",
        remote_url: "/tmp/control-room.git",
        default_branch: "main",
        auth_mode_metadata: {},
        local_cache_path: null,
        status: "ready",
        last_accessed_at: null,
        notes: null,
      },
    });
    useTask.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        id: "task-1",
        goal_id: "goal-1",
        title: "Implement repo flow",
        description: "Task description",
        status: "running",
        priority: 3,
        task_type: "implementation",
        risk_level: "guarded",
        assigned_agent_id: "agent-1",
        assignee_agent: "Executor",
        retry_count: 0,
        max_retries: 3,
        blocked_reason: null,
        result_summary: null,
        acceptance_criteria: null,
        execution_summary: null,
        context_snapshot: null,
        original_plan: null,
        current_plan: null,
        needs_approval: false,
        approval_status: null,
        started_at: null,
        finished_at: null,
        lease_until: null,
        metadata_json: {},
        created_at: "2026-04-04T10:00:00Z",
        updated_at: "2026-04-04T10:00:00Z",
      },
    });
    useArtifacts.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [] },
    });
    usePrepareDelivery.mockReturnValue({ mutate: vi.fn(), isPending: false });
    useReviewDelivery.mockReturnValue({ mutate: vi.fn(), isPending: false });
    useApproveDelivery.mockReturnValue({ mutate: vi.fn(), isPending: false });
    useRejectDelivery.mockReturnValue({ mutate: vi.fn(), isPending: false });
    useRetryTask.mockReturnValue({ mutate: vi.fn(), isPending: false });
  });

  it("renders run status and times", async () => {
    useRun.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        id: "run-1",
        task_id: "task-1",
        agent_id: "agent-1",
        run_number: 3,
        status: "succeeded",
        execution_profile: "repo_modify_and_commit",
        input_payload: {},
        exit_summary: "done",
        error_summary: null,
        started_at: "2026-04-03T10:00:00Z",
        finished_at: "2026-04-03T10:05:00Z",
      },
      refetch: vi.fn(),
    });
    useRunEvents.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "event-1",
            task_id: "task-1",
            task_run_id: "run-1",
            event_type: "run_started",
            actor_type: "system",
            reason: null,
            summary: "started",
            created_at: "2026-04-03T10:00:00Z",
          },
        ],
      },
    });

    renderWithProviders(<RunDetailsPage />, {
      route: "/runs/run-1",
      path: "/runs/:runId",
    });

    expect(await screen.findByText("Run #3")).toBeInTheDocument();
    expect(screen.getByText("Linked artifacts")).toBeInTheDocument();
    expect(screen.getByText("run_started")).toBeInTheDocument();
    expect(screen.getByText("Workspace panel")).toBeInTheDocument();
    expect(screen.getByText("Changed files panel")).toBeInTheDocument();
    expect(screen.getByText("Delivery panel")).toBeInTheDocument();
    expect(screen.getByText("Policy panel")).toBeInTheDocument();
  });
});
