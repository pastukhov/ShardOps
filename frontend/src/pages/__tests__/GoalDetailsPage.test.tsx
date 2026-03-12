import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { GoalDetailsPage } from "../GoalDetailsPage";
import { renderWithProviders } from "../../test/render";

const getGoal = vi.fn();
const listAllTasks = vi.fn();
const pauseGoal = vi.fn();
const resumeGoal = vi.fn();
const cancelGoal = vi.fn();
const createTask = vi.fn();
const runDemoPlanner = vi.fn();
const runDemoExecutorStep = vi.fn();
const runDemoBatch = vi.fn();

vi.mock("../../lib/api/endpoints", () => ({
  getGoal: (...args: unknown[]) => getGoal(...args),
  listAllTasks: (...args: unknown[]) => listAllTasks(...args),
  pauseGoal: (...args: unknown[]) => pauseGoal(...args),
  resumeGoal: (...args: unknown[]) => resumeGoal(...args),
  cancelGoal: (...args: unknown[]) => cancelGoal(...args),
  createTask: (...args: unknown[]) => createTask(...args),
  runDemoPlanner: (...args: unknown[]) => runDemoPlanner(...args),
  runDemoExecutorStep: (...args: unknown[]) => runDemoExecutorStep(...args),
  runDemoBatch: (...args: unknown[]) => runDemoBatch(...args),
}));

describe("GoalDetailsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows activation flow for planning goals and calls resume endpoint", async () => {
    getGoal.mockResolvedValue({
      id: "goal-1",
      created_at: "2026-03-12T17:00:00Z",
      updated_at: "2026-03-12T17:00:00Z",
      title: "Phase 2 UI",
      description: "Build operator frontend",
      status: "planning",
      last_activity_at: null,
      created_by: "operator-ui",
      paused: false,
      metadata_json: {},
    });
    listAllTasks.mockResolvedValue({ items: [], total: 0 });
    resumeGoal.mockResolvedValue({ id: "goal-1", status: "active" });

    renderWithProviders(<GoalDetailsPage />, {
      route: "/goals/goal-1",
      path: "/goals/:goalId",
    });

    expect(await screen.findByText("Phase 2 UI")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Activate goal" }));

    await waitFor(() => {
      expect(resumeGoal).toHaveBeenCalledWith("goal-1");
    });
  });

  it("runs planner stub from goal details", async () => {
    getGoal.mockResolvedValue({
      id: "goal-1",
      created_at: "2026-03-12T17:00:00Z",
      updated_at: "2026-03-12T17:00:00Z",
      title: "Phase 4 demo",
      description: "Build demo flow",
      status: "planning",
      last_activity_at: null,
      created_by: "operator-ui",
      paused: false,
      metadata_json: {},
    });
    listAllTasks.mockResolvedValue({ items: [], total: 0 });
    runDemoPlanner.mockResolvedValue({
      goal_id: "goal-1",
      goal_status: "active",
      created_tasks: [],
    });

    renderWithProviders(<GoalDetailsPage />, {
      route: "/goals/goal-1",
      path: "/goals/:goalId",
    });

    expect(await screen.findByText("Phase 4 demo")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Run planner stub" }));

    await waitFor(() => {
      expect(runDemoPlanner).toHaveBeenCalledWith("goal-1");
    });
    expect(
      await screen.findByText("Planner created 0 task(s) and moved goal to Active.")
    ).toBeInTheDocument();
  });
});
