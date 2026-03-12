import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TaskDetailsPage } from "../TaskDetailsPage";
import { renderWithProviders } from "../../test/render";

const getTask = vi.fn();
const getTaskContext = vi.fn();
const retryTask = vi.fn();
const cancelTask = vi.fn();

vi.mock("../../lib/api/endpoints", () => ({
  getTask: (...args: unknown[]) => getTask(...args),
  getTaskContext: (...args: unknown[]) => getTaskContext(...args),
  retryTask: (...args: unknown[]) => retryTask(...args),
  cancelTask: (...args: unknown[]) => cancelTask(...args),
}));

describe("TaskDetailsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders task context and retries a failed task", async () => {
    getTask.mockResolvedValue({
      id: "task-1",
      created_at: "2026-03-12T17:00:00Z",
      updated_at: "2026-03-12T17:00:00Z",
      goal_id: "goal-1",
      parent_task_id: null,
      title: "Verify deployment",
      description: "Investigate failure and recover",
      status: "failed",
      priority: 80,
      task_type: "verification",
      risk_level: "guarded",
      assignee_agent: null,
      retry_count: 1,
      max_retries: 3,
      blocked_reason: null,
      result_summary: "Health check failed",
      context_snapshot: null,
      needs_approval: false,
      approval_status: null,
      started_at: null,
      finished_at: null,
      lease_until: null,
      metadata_json: {},
    });
    getTaskContext.mockResolvedValue({
      goal: {
        id: "goal-1",
        title: "Release train",
        summary: "Ship the build to production",
      },
      task: {
        id: "task-1",
        title: "Verify deployment",
        description: "Investigate failure and recover",
      },
      dependencies: [
        {
          task_id: "task-0",
          summary: "Deploy build",
        },
      ],
      artifacts: [
        {
          id: "artifact-1",
          type: "report",
          summary: "Rollback report",
        },
      ],
      recent_logs_summary: ["error: probe failed"],
      constraints: ["Do not perform destructive actions without approval"],
      approval: {
        needs_approval: false,
        status: null,
      },
    });
    retryTask.mockResolvedValue({
      id: "task-1",
      status: "todo",
    });

    renderWithProviders(<TaskDetailsPage />, {
      route: "/tasks/task-1",
      path: "/tasks/:taskId",
    });

    expect(await screen.findByText("Verify deployment")).toBeInTheDocument();
    expect(screen.getByText("Release train")).toBeInTheDocument();
    expect(screen.getByText("Rollback report")).toBeInTheDocument();
    expect(screen.getByText("error: probe failed")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry task" }));

    await waitFor(() => {
      expect(retryTask).toHaveBeenCalledWith("task-1");
    });
  });
});
