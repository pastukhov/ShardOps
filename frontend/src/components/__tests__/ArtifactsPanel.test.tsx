import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ArtifactsPanel } from "../ArtifactsPanel";
import { renderWithProviders } from "../../test/render";

const useArtifacts = vi.fn();
const getArtifactContent = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useArtifacts: (...args: unknown[]) => useArtifacts(...args),
}));

vi.mock("../../lib/api/endpoints", () => ({
  getArtifactContent: (...args: unknown[]) => getArtifactContent(...args),
}));

describe("ArtifactsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders artifact list and previews markdown", async () => {
    useArtifacts.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "artifact-1",
            task_id: "task-1",
            run_id: null,
            artifact_type: "report_markdown",
            name: "report.md",
            uri: "/tmp/report.md",
            mime_type: "text/markdown",
            size: 12,
            summary: "report",
            created_at: "2026-04-03T10:00:00Z",
          },
        ],
      },
      refetch: vi.fn(),
    });
    getArtifactContent.mockResolvedValue("# Hello\nBody");

    renderWithProviders(<ArtifactsPanel taskId="task-1" />);

    expect(await screen.findByText("report.md")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "View" }));

    await waitFor(() => {
      expect(screen.getByText("Hello")).toBeInTheDocument();
      expect(screen.getByText("Body")).toBeInTheDocument();
    });
  });
});
