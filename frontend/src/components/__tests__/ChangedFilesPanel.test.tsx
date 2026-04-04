import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ChangedFilesPanel } from "../ChangedFilesPanel";
import { renderWithProviders } from "../../test/render";

describe("ChangedFilesPanel", () => {
  it("renders changed files, commit metadata, and patch diff", async () => {
    renderWithProviders(
      <ChangedFilesPanel
        artifacts={[
          {
            id: "artifact-1",
            task_id: "task-1",
            run_id: "run-1",
            artifact_type: "changed_files_json",
            name: "changed-files.json",
            uri: null,
            mime_type: "application/json",
            size: 10,
            summary: "Changed files",
            content_text: JSON.stringify({ files: ["M README.md", "?? src/new.ts"] }),
            created_at: "2026-04-04T12:00:00Z",
          },
          {
            id: "artifact-2",
            task_id: "task-1",
            run_id: "run-1",
            artifact_type: "commit_metadata_json",
            name: "commit-metadata.json",
            uri: null,
            mime_type: "application/json",
            size: 10,
            summary: "Commit metadata",
            content_text: JSON.stringify({ commit_sha: "abc123", branch_name: "feat/v03" }),
            created_at: "2026-04-04T12:00:00Z",
          },
          {
            id: "artifact-3",
            task_id: "task-1",
            run_id: "run-1",
            artifact_type: "patch_diff",
            name: "changes.patch",
            uri: null,
            mime_type: "text/x-diff",
            size: 10,
            summary: "Patch diff",
            content_text: "diff --git a/README.md b/README.md",
            created_at: "2026-04-04T12:00:00Z",
          },
        ]}
      />,
    );

    expect(await screen.findByText("README.md")).toBeInTheDocument();
    expect(screen.getByText("abc123")).toBeInTheDocument();
    expect(screen.getByText("diff --git a/README.md b/README.md")).toBeInTheDocument();
  });
});
