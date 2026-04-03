import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TaskBoardPage } from "../TaskBoardPage";
import { renderWithProviders } from "../../test/render";

const useTasks = vi.fn();
const useProjects = vi.fn();
const useAgents = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useTasks: (...args: unknown[]) => useTasks(...args),
  useProjects: () => useProjects(),
  useAgents: () => useAgents(),
}));

describe("TaskBoardPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useProjects.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [{ id: "project-1", name: "Alpha" }] },
    });
    useAgents.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [{ id: "agent-1", name: "Worker 1" }] },
    });
  });

  it("renders task list", async () => {
    useTasks.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "task-1",
            goal_id: "goal-1",
            title: "Implement queue",
            description: "Ship the scheduler queue",
            status: "ready",
            priority: 10,
            assigned_agent_id: "agent-1",
            updated_at: "2026-04-03T10:00:00Z",
          },
        ],
      },
    });

    renderWithProviders(<TaskBoardPage />);

    expect(await screen.findByText("Implement queue")).toBeInTheDocument();
    expect(screen.getAllByText("Worker 1")).toHaveLength(2);
  });

  it("shows empty state", async () => {
    useTasks.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [] },
    });

    renderWithProviders(<TaskBoardPage />);

    expect(await screen.findAllByText("No tasks found")).toHaveLength(2);
  });

  it("shows error state", async () => {
    useTasks.mockReturnValue({
      isLoading: false,
      error: new Error("backend unavailable"),
      data: undefined,
      refetch: vi.fn(),
    });

    renderWithProviders(<TaskBoardPage />);

    expect(await screen.findByText("backend unavailable")).toBeInTheDocument();
  });
});
