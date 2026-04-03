import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AgentsPage } from "../AgentsPage";
import { renderWithProviders } from "../../test/render";

const useAgents = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useAgents: () => useAgents(),
}));

describe("AgentsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders agent list and capabilities", async () => {
    useAgents.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "agent-1",
            name: "Planner",
            agent_type: "planner",
            status: "online",
            last_seen_at: "2026-04-03T10:00:00Z",
            capabilities: { can_plan: true, can_execute: false },
          },
        ],
      },
      refetch: vi.fn(),
    });

    renderWithProviders(<AgentsPage />);

    expect(await screen.findByText("Planner")).toBeInTheDocument();
    expect(screen.getByText("can_plan")).toBeInTheDocument();
  });

  it("shows empty state", async () => {
    useAgents.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [] },
      refetch: vi.fn(),
    });

    renderWithProviders(<AgentsPage />);

    expect(await screen.findAllByText("No agents registered")).toHaveLength(2);
  });
});
