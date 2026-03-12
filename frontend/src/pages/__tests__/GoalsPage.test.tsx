import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { GoalsPage } from "../GoalsPage";
import { renderWithProviders } from "../../test/render";

const listGoals = vi.fn();
const listAllTasks = vi.fn();
const createGoal = vi.fn();

vi.mock("../../lib/api/endpoints", () => ({
  listGoals: () => listGoals(),
  listAllTasks: () => listAllTasks(),
  createGoal: (...args: unknown[]) => createGoal(...args),
}));

describe("GoalsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders goal metrics and filters cards by text", async () => {
    listGoals.mockResolvedValue({
      items: [
        {
          id: "goal-1",
          created_at: "2026-03-12T17:00:00Z",
          updated_at: "2026-03-12T17:00:00Z",
          title: "Phase 2 UI",
          description: "Build operator frontend",
          status: "active",
          last_activity_at: null,
          created_by: "operator-ui",
          paused: false,
          metadata_json: {},
        },
        {
          id: "goal-2",
          created_at: "2026-03-12T17:00:00Z",
          updated_at: "2026-03-12T17:00:00Z",
          title: "MCP adapter",
          description: "Backend work",
          status: "planning",
          last_activity_at: null,
          created_by: "operator-ui",
          paused: false,
          metadata_json: {},
        },
      ],
      total: 2,
    });
    listAllTasks.mockResolvedValue({
      items: [
        {
          id: "task-1",
          created_at: "2026-03-12T17:00:00Z",
          updated_at: "2026-03-12T17:00:00Z",
          goal_id: "goal-1",
          parent_task_id: null,
          title: "Wire API",
          description: "Connect pages",
          status: "done",
          priority: 50,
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
          metadata_json: {},
        },
      ],
      total: 1,
    });

    renderWithProviders(<GoalsPage />);

    expect(await screen.findByText("Phase 2 UI")).toBeInTheDocument();
    expect(screen.getByText("MCP adapter")).toBeInTheDocument();
    expect(screen.getByText("100%")).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText("Search by title, status, or brief"), {
      target: { value: "phase 2" },
    });

    await waitFor(() => {
      expect(screen.getByText("Phase 2 UI")).toBeInTheDocument();
      expect(screen.queryByText("MCP adapter")).not.toBeInTheDocument();
    });
  });
});
