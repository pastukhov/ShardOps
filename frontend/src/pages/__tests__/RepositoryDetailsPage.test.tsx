import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RepositoryDetailsPage } from "../RepositoryDetailsPage";
import { renderWithProviders } from "../../test/render";

const useRepository = vi.fn();
const useProjects = vi.fn();
const useWorkspaces = vi.fn();
const useRepositories = vi.fn();
const useCheckRepository = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useRepository: (...args: unknown[]) => useRepository(...args),
  useProjects: () => useProjects(),
  useWorkspaces: (...args: unknown[]) => useWorkspaces(...args),
  useRepositories: () => useRepositories(),
  useCheckRepository: () => useCheckRepository(),
}));

describe("RepositoryDetailsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useProjects.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [{ id: "project-1", name: "ShardOps" }] },
    });
    useRepositories.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [] },
    });
    useCheckRepository.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
    });
  });

  it("renders repository metadata and linked runs", async () => {
    useRepository.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        id: "repo-1",
        project_id: "project-1",
        name: "control-room",
        provider_type: "local",
        remote_url: "/tmp/control-room.git",
        default_branch: "main",
        auth_mode_metadata: {},
        local_cache_path: "/tmp/cache",
        status: "ready",
        last_accessed_at: "2026-04-04T12:00:00Z",
        notes: "Main operator repo",
      },
      refetch: vi.fn(),
    });
    useWorkspaces.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "workspace-1",
            run_id: "run-1",
            repository_id: "repo-1",
            path: "/tmp/workspaces/run-1",
            base_revision: "abc123",
            branch_name: "shardops/run/run-1",
            status: "completed",
            last_used_at: null,
            retention_policy: "retain_until_cleanup",
            cleanup_state: "none",
            cleanup_requested_at: null,
            cleanup_completed_at: null,
            metadata_summary: "Workspace",
          },
        ],
      },
    });

    renderWithProviders(<RepositoryDetailsPage />, {
      route: "/repositories/repo-1",
      path: "/repositories/:repositoryId",
    });

    expect(await screen.findByText("control-room")).toBeInTheDocument();
    expect(screen.getByText("Main operator repo")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open run" })).toHaveAttribute("href", "/runs/run-1");
  });
});
