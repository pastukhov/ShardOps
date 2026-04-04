import { fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RepositoriesPage } from "../RepositoriesPage";
import { renderWithProviders } from "../../test/render";

const useRepositories = vi.fn();
const useProjects = vi.fn();
const useCreateRepository = vi.fn();
const useCheckRepository = vi.fn();

vi.mock("../../lib/hooks/useControlPlane", () => ({
  useRepositories: () => useRepositories(),
  useProjects: () => useProjects(),
  useCreateRepository: () => useCreateRepository(),
  useCheckRepository: () => useCheckRepository(),
}));

describe("RepositoriesPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useProjects.mockReturnValue({
      isLoading: false,
      error: null,
      data: { items: [{ id: "project-1", name: "ShardOps" }] },
    });
    useCreateRepository.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
    });
    useCheckRepository.mockReturnValue({
      mutate: vi.fn(),
      data: null,
    });
  });

  it("renders repository inventory and form", async () => {
    useRepositories.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "repo-1",
            project_id: "project-1",
            name: "control-room",
            provider_type: "local",
            remote_url: "/tmp/control-room.git",
            default_branch: "main",
            auth_mode_metadata: {},
            local_cache_path: null,
            status: "ready",
            last_accessed_at: "2026-04-04T12:00:00Z",
            notes: null,
          },
        ],
      },
      refetch: vi.fn(),
    });

    renderWithProviders(<RepositoriesPage />);

    expect(await screen.findByText("control-room")).toBeInTheDocument();
    expect(screen.getByText("Register repository")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Inspect" })).toHaveAttribute(
      "href",
      "/repositories/repo-1",
    );
  });

  it("triggers repository check action", async () => {
    const mutate = vi.fn();
    useRepositories.mockReturnValue({
      isLoading: false,
      error: null,
      data: {
        items: [
          {
            id: "repo-1",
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
          },
        ],
      },
      refetch: vi.fn(),
    });
    useCheckRepository.mockReturnValue({
      mutate,
      data: null,
    });

    renderWithProviders(<RepositoriesPage />);

    fireEvent.click(await screen.findByRole("button", { name: "Check access" }));
    expect(mutate).toHaveBeenCalledWith({ repositoryId: "repo-1" });
  });
});
