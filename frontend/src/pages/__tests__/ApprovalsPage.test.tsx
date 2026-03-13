import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApprovalsPage } from "../ApprovalsPage";
import { renderWithProviders } from "../../test/render";

const listApprovalRequests = vi.fn();
const listAllTasks = vi.fn();
const approveRequest = vi.fn();
const rejectRequest = vi.fn();

vi.mock("../../lib/api/endpoints", () => ({
  listApprovalRequests: (...args: unknown[]) => listApprovalRequests(...args),
  listAllTasks: (...args: unknown[]) => listAllTasks(...args),
  approveRequest: (...args: unknown[]) => approveRequest(...args),
  rejectRequest: (...args: unknown[]) => rejectRequest(...args),
}));

describe("ApprovalsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.clear();
  });

  it("renders pending approval and resolves it through approve action", async () => {
    listApprovalRequests.mockResolvedValue({
      items: [
        {
          id: "approval-1",
          created_at: "2026-03-12T17:00:00Z",
          updated_at: "2026-03-12T17:00:00Z",
          task_id: "task-1",
          reason: "Need deploy confirmation",
          requested_action: "approve deployment",
          status: "pending",
          resolved_at: null,
          resolved_by: null,
        },
      ],
      total: 1,
    });
    listAllTasks.mockResolvedValue({
      items: [
        {
          id: "task-1",
          created_at: "2026-03-12T17:00:00Z",
          updated_at: "2026-03-12T17:00:00Z",
          goal_id: "goal-1",
          parent_task_id: null,
          title: "Deploy release",
          description: "Ship build",
          status: "todo",
          priority: 50,
          task_type: "manual",
          risk_level: "guarded",
          assignee_agent: null,
          retry_count: 0,
          max_retries: 3,
          blocked_reason: null,
          result_summary: null,
          context_snapshot: null,
          needs_approval: true,
          approval_status: "pending",
          started_at: null,
          finished_at: null,
          lease_until: null,
          metadata_json: {},
        },
      ],
      total: 1,
    });
    approveRequest.mockResolvedValue({
      id: "approval-1",
      created_at: "2026-03-12T17:00:00Z",
      updated_at: "2026-03-12T17:00:00Z",
      task_id: "task-1",
      reason: "Need deploy confirmation",
      requested_action: "approve deployment",
      status: "approved",
      resolved_at: "2026-03-12T17:05:00Z",
      resolved_by: "operator-ui",
    });

    renderWithProviders(<ApprovalsPage />);

    expect(await screen.findByText("Deploy release")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Approve" }));

    await waitFor(() => {
      expect(approveRequest).toHaveBeenCalledWith("approval-1", "operator-ui");
    });
  });

  it("renders russian labels when russian language is selected", async () => {
    window.localStorage.setItem("task-agent-language", "ru");

    listApprovalRequests.mockResolvedValue({
      items: [],
      total: 0,
    });
    listAllTasks.mockResolvedValue({
      items: [],
      total: 0,
    });

    renderWithProviders(<ApprovalsPage />);

    expect(await screen.findByText("Согласования")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Все" })).toBeInTheDocument();
    expect(await screen.findByText("Очередь согласований пуста")).toBeInTheDocument();
  });
});
