import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DeliveryPanel } from "../DeliveryPanel";
import { renderWithProviders } from "../../test/render";

describe("DeliveryPanel", () => {
  it("renders prepare actions and retry action", async () => {
    const onPrepareBranchOnly = vi.fn();
    const onPreparePullRequest = vi.fn();
    const onRetry = vi.fn();

    renderWithProviders(
      <DeliveryPanel
        delivery={null}
        repository={{
          id: "repo-1",
          created_at: "2026-04-04T10:00:00Z",
          updated_at: "2026-04-04T10:00:00Z",
          project_id: "project-1",
          name: "control-room",
          provider_type: "local",
          remote_url: "/tmp/control-room.git",
          default_branch: "main",
          auth_mode_metadata: {},
          local_cache_path: null,
          status: "ready",
          last_accessed_at: null,
          notes: null,
        }}
        workspace={null}
        onPrepareBranchOnly={onPrepareBranchOnly}
        onPreparePullRequest={onPreparePullRequest}
        onRetry={onRetry}
      />,
    );

    fireEvent.click(await screen.findByRole("button", { name: "Prepare PR-ready" }));
    fireEvent.click(screen.getByRole("button", { name: "Retry run in fresh workspace" }));

    expect(onPreparePullRequest).toHaveBeenCalledTimes(1);
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
