import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TaskDetailsPage } from "../TaskDetailsPage";
import { renderWithProviders } from "../../test/render";

const getTask = vi.fn();
const getTaskContext = vi.fn();
const listTaskAuditEvents = vi.fn();
const listTasks = vi.fn();
const retryTask = vi.fn();
const cancelTask = vi.fn();
const reviewTask = vi.fn();

vi.mock("../../lib/api/endpoints", () => ({
  getTask: (...args: unknown[]) => getTask(...args),
  getTaskContext: (...args: unknown[]) => getTaskContext(...args),
  listTaskAuditEvents: (...args: unknown[]) => listTaskAuditEvents(...args),
  listTasks: (...args: unknown[]) => listTasks(...args),
  retryTask: (...args: unknown[]) => retryTask(...args),
  cancelTask: (...args: unknown[]) => cancelTask(...args),
  reviewTask: (...args: unknown[]) => reviewTask(...args),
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
      goal_achieved: null,
      plan_quality: null,
      memory_usefulness: null,
      manual_rescue_needed: null,
      unnecessary_subtask_count: null,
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
      current_run: {
        id: "run-1",
        run_number: 1,
        status: "failed",
        final_outcome: "Health check failed",
        replan_count: 0,
        started_at: "2026-03-12T17:00:00Z",
        finished_at: "2026-03-12T17:10:00Z",
        trace_summary: {
          retrieved_memory_ids: ["memory-1"],
          proposed_memory_ids: ["memory-2"],
          artifact_ids: ["artifact-1"],
          final_outcome: "Health check failed",
        },
      },
      latest_step: {
        id: "step-1",
        step_order: 1,
        step_type: "executor",
        status: "failed",
        input_summary: "Investigate failure and recover",
        output_summary: "Health check failed",
        retry_count: 1,
        started_at: "2026-03-12T17:00:00Z",
        finished_at: "2026-03-12T17:10:00Z",
        error_code: "probe_failed",
        error_message: "probe failed",
        requires_human: false,
        suggested_next_action: "retry_task",
        tool_names: [],
        artifact_ids: ["artifact-1"],
        result_payload: {},
      },
      memory_used: [],
      memory_proposed: [],
    });
    listTasks.mockResolvedValue({
      items: [
        {
          id: "subtask-1",
          created_at: "2026-03-12T17:00:00Z",
          updated_at: "2026-03-12T17:00:00Z",
          goal_id: "goal-1",
          parent_task_id: "task-1",
          title: "Generated rollback step",
          description: "Agent-created subtask",
          status: "ready",
          priority: 20,
          task_type: "implementation",
          risk_level: "safe",
          assignee_agent: null,
          retry_count: 0,
          max_retries: 3,
          blocked_reason: null,
          result_summary: null,
          context_snapshot: null,
          needs_approval: false,
          approval_status: null,
          started_at: null,
          finished_at: null,
          lease_until: null,
          goal_achieved: null,
          plan_quality: null,
          memory_usefulness: null,
          manual_rescue_needed: null,
          unnecessary_subtask_count: null,
          metadata_json: { created_via: "agent", edited_by_human: true },
        },
      ],
      total: 1,
    });
    listTaskAuditEvents.mockResolvedValue({
      items: [
        {
          id: "event-1",
          task_id: "task-1",
          task_run_id: "run-1",
          step_run_id: "step-1",
          event_type: "task_failed",
          actor_type: "agent",
          actor_id: "demo-executor",
          reason: "Health check failed",
          summary: "Task failed",
          payload_json: {},
          created_at: "2026-03-12T17:10:00Z",
        },
      ],
    });
    retryTask.mockResolvedValue({
      id: "task-1",
      status: "ready",
    });
    reviewTask.mockResolvedValue({
      id: "task-1",
      status: "failed",
    });

    renderWithProviders(<TaskDetailsPage />, {
      route: "/tasks/task-1",
      path: "/tasks/:taskId",
    });

    expect(await screen.findByText("Verify deployment")).toBeInTheDocument();
    expect(screen.getByText("Release train")).toBeInTheDocument();
    expect(screen.getByText("Rollback report")).toBeInTheDocument();
    expect(screen.getByText("error: probe failed")).toBeInTheDocument();
    expect(screen.getByText("Task failed")).toBeInTheDocument();
    expect(screen.getAllByText("Generated rollback step")).toHaveLength(2);
    expect(screen.getByText("No original plan snapshot recorded.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Goal achieved"), {
      target: { value: "partial" },
    });
    fireEvent.change(screen.getByLabelText("Plan quality"), {
      target: { value: "acceptable" },
    });
    fireEvent.change(screen.getByLabelText("Memory usefulness"), {
      target: { value: "useful" },
    });
    fireEvent.click(screen.getByLabelText("Manual rescue needed"));
    fireEvent.change(screen.getByLabelText("Unnecessary subtask count"), {
      target: { value: "2" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save review" }));

    await waitFor(() => {
      expect(reviewTask).toHaveBeenCalledWith("task-1", {
        goal_achieved: "partial",
        plan_quality: "acceptable",
        memory_usefulness: "useful",
        manual_rescue_needed: true,
        unnecessary_subtask_count: 2,
      });
    });

    fireEvent.click(screen.getByRole("button", { name: "Retry task" }));

    await waitFor(() => {
      expect(retryTask).toHaveBeenCalledWith("task-1");
    });
  });
});
