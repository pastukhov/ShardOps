import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RunDetailsPage } from "../RunDetailsPage";
import { renderWithProviders } from "../../test/render";

const useRun = vi.fn();
const useRunEvents = vi.fn();
const useAgents = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useRun: (...args: unknown[]) => useRun(...args),
  useRunEvents: (...args: unknown[]) => useRunEvents(...args),
  useAgents: () => useAgents(),
}));

vi.mock("../../components/ArtifactsPanel", () => ({
  ArtifactsPanel: ({ title }: { title: string }) => <div>{title}</div>,
}));

describe("RunDetailsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAgents.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [{ id: "agent-1", name: "Executor", agent_type: "executor" }] },
    });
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
  });
});
