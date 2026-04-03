import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TaskDetailsPage } from "../TaskDetailsPage";
import { renderWithProviders } from "../../test/render";

const getTask = vi.fn();
const getTaskContext = vi.fn();
const listTasks = vi.fn();
const useTaskRuns = vi.fn();
const useApproveTask = vi.fn();
const useRejectTask = vi.fn();
const useRetryTask = vi.fn();
const useCancelTask = vi.fn();

const approveMutate = vi.fn();
const rejectMutate = vi.fn();
const retryMutate = vi.fn();
const cancelMutate = vi.fn();

vi.mock("../../lib/api/endpoints", () => ({
  getTask: (...args: unknown[]) => getTask(...args),
  getTaskContext: (...args: unknown[]) => getTaskContext(...args),
  listTasks: (...args: unknown[]) => listTasks(...args),
}));

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useTaskRuns: (...args: unknown[]) => useTaskRuns(...args),
  useApproveTask: () => useApproveTask(),
  useRejectTask: () => useRejectTask(),
  useRetryTask: () => useRetryTask(),
  useCancelTask: () => useCancelTask(),
}));

vi.mock("../../components/ArtifactsPanel", () => ({
  ArtifactsPanel: ({ title }: { title: string }) => <div>{title}</div>,
}));

describe("TaskDetailsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useTaskRuns.mockReturnValue({
      isLoading: false,
      data: {
        items: [
          {
            id: "run-1",
            run_number: 1,
            status: "succeeded",
            started_at: "2026-04-03T10:00:00Z",
            finished_at: "2026-04-03T10:05:00Z",
          },
        ],
      },
    });
    useApproveTask.mockReturnValue({ mutate: approveMutate });
    useRejectTask.mockReturnValue({ mutate: rejectMutate });
    useRetryTask.mockReturnValue({ mutate: retryMutate });
    useCancelTask.mockReturnValue({ mutate: cancelMutate });
  });

  it("renders acceptance criteria and related runs", async () => {
    getTask.mockResolvedValue({
      id: "task-1",
      goal_id: "goal-1",
      title: "Ship v0.2",
      description: "Close the milestone",
      status: "blocked",
      priority: 10,
      assigned_agent_id: "agent-1",
      retry_count: 1,
      max_retries: 3,
      blocked_reason: "Awaiting human review",
      result_summary: null,
      acceptance_criteria: "All tests pass",
      execution_summary: "Implementation completed",
      needs_approval: true,
      approval_status: "pending",
      created_at: "2026-04-03T10:00:00Z",
      updated_at: "2026-04-03T10:05:00Z",
      parent_task_id: null,
      task_type: "implementation",
      risk_level: "guarded",
      context_snapshot: null,
      started_at: null,
      finished_at: null,
      lease_until: null,
      metadata_json: {},
    });
    getTaskContext.mockResolvedValue({
      goal: { id: "goal-1", title: "Goal", summary: "Summary" },
      task: { id: "task-1", title: "Ship v0.2", description: "Close the milestone" },
      dependencies: [{ task_id: "task-dep", summary: "Prepare branch" }],
      artifacts: [],
      recent_logs_summary: [],
      constraints: [],
      approval: { needs_approval: true, status: "pending" },
      plans: { original_plan: null, current_plan: null, history: [], diff: {} },
      memory_used: [],
      memory_proposed: [],
    });
    listTasks.mockResolvedValue({
      items: [{ id: "task-dep", status: "done" }],
      total: 1,
    });

    renderWithProviders(<TaskDetailsPage />, {
      route: "/tasks/task-1",
      path: "/tasks/:taskId",
    });

    expect(await screen.findByText("All tests pass")).toBeInTheDocument();
    expect(screen.getByText("Related runs")).toBeInTheDocument();
    expect(screen.getByText("Artifacts summary")).toBeInTheDocument();
    expect(screen.getByText("Prepare branch")).toBeInTheDocument();
  });

  it("approve and reject actions call mutations", async () => {
    getTask.mockResolvedValue({
      id: "task-1",
      goal_id: "goal-1",
      title: "Ship v0.2",
      description: "Close the milestone",
      status: "blocked",
      priority: 10,
      assigned_agent_id: null,
      retry_count: 1,
      max_retries: 3,
      blocked_reason: "Awaiting human review",
      result_summary: null,
      acceptance_criteria: null,
      execution_summary: null,
      needs_approval: true,
      approval_status: "pending",
      created_at: "2026-04-03T10:00:00Z",
      updated_at: "2026-04-03T10:05:00Z",
      parent_task_id: null,
      task_type: "implementation",
      risk_level: "guarded",
      context_snapshot: null,
      started_at: null,
      finished_at: null,
      lease_until: null,
      metadata_json: {},
    });
    getTaskContext.mockResolvedValue({
      goal: { id: "goal-1", title: "Goal", summary: "Summary" },
      task: { id: "task-1", title: "Ship v0.2", description: "Close the milestone" },
      dependencies: [],
      artifacts: [],
      recent_logs_summary: [],
      constraints: [],
      approval: { needs_approval: true, status: "pending" },
      plans: { original_plan: null, current_plan: null, history: [], diff: {} },
      memory_used: [],
      memory_proposed: [],
    });
    listTasks.mockResolvedValue({ items: [], total: 0 });

    renderWithProviders(<TaskDetailsPage />, {
      route: "/tasks/task-1",
      path: "/tasks/:taskId",
    });

    expect(await screen.findByText("Ship v0.2")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(approveMutate).toHaveBeenCalledWith({ id: "task-1", note: "Approved from UI" });

    fireEvent.click(screen.getByRole("button", { name: "Reject" }));
    fireEvent.change(screen.getByLabelText("Reject reason"), {
      target: { value: "Needs rewrite" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Confirm reject" }));

    await waitFor(() => {
      expect(rejectMutate).toHaveBeenCalledWith({ id: "task-1", reason: "Needs rewrite" });
    });
  });
});
