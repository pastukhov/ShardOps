import { useMemo } from "react";

import { Artifact } from "../lib/api/types";
import { titleCase } from "../lib/format";

interface ChangedFilesPanelProps {
  artifacts: Artifact[];
}

interface ChangedFileEntry {
  raw: string;
  path: string;
  status: string | null;
}

function parseJson(content: string | null | undefined): unknown | null {
  if (!content) {
    return null;
  }
  try {
    return JSON.parse(content) as unknown;
  } catch {
    return null;
  }
}

function parseChangedFiles(content: string | null | undefined): ChangedFileEntry[] {
  const parsed = parseJson(content);
  const rawEntries: unknown[] = Array.isArray(parsed)
    ? parsed
    : Array.isArray((parsed as { files?: unknown } | null)?.files)
      ? ((parsed as { files: unknown[] }).files ?? [])
      : Array.isArray((parsed as { changed_files?: unknown } | null)?.changed_files)
        ? ((parsed as { changed_files: unknown[] }).changed_files ?? [])
        : Array.isArray((parsed as { items?: unknown } | null)?.items)
          ? ((parsed as { items: unknown[] }).items ?? [])
          : [];

  return rawEntries.map((entry) => {
    if (typeof entry === "string") {
      const trimmed = entry.trim();
      const status = /^([ACDMRTU\?\s][MD\?\s]?)[\s\t]+/.exec(trimmed)?.[1]?.trim() ?? null;
      const path = trimmed.replace(/^[ACDMRTU\?\s][MD\?\s]?\s+/, "").trim() || trimmed;
      return { raw: trimmed, path, status };
    }
    if (entry && typeof entry === "object") {
      const record = entry as Record<string, unknown>;
      const path =
        String(record.path ?? record.file ?? record.filename ?? record.name ?? record.target ?? "")
          .trim() || JSON.stringify(record);
      const status = typeof record.status === "string" ? record.status : null;
      return { raw: JSON.stringify(record), path, status };
    }
    return { raw: String(entry), path: String(entry), status: null };
  });
}

export function ChangedFilesPanel({ artifacts }: ChangedFilesPanelProps) {
  const changedFilesArtifact = artifacts.find((artifact) => artifact.artifact_type === "changed_files_json");
  const patchArtifact = artifacts.find((artifact) => artifact.artifact_type === "patch_diff");
  const commitArtifact = artifacts.find((artifact) => artifact.artifact_type === "commit_metadata_json");
  const snapshotArtifact = artifacts.find(
    (artifact) => artifact.artifact_type === "workspace_snapshot_metadata",
  );

  const changedFiles = useMemo(
    () => parseChangedFiles(changedFilesArtifact?.content_text),
    [changedFilesArtifact?.content_text],
  );
  const commitMetadata = useMemo(
    () => parseJson(commitArtifact?.content_text) as Record<string, unknown> | null,
    [commitArtifact?.content_text],
  );
  const snapshotMetadata = useMemo(
    () => parseJson(snapshotArtifact?.content_text) as Record<string, unknown> | null,
    [snapshotArtifact?.content_text],
  );

  return (
    <section className="state-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Changes</p>
          <h2>Changed files and diff</h2>
        </div>
      </div>
      <div className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Files</p>
              <h3>Changed files</h3>
            </div>
          </div>
          {changedFiles.length === 0 ? (
            <p className="placeholder-copy">No changed files recorded</p>
          ) : (
            <ul className="stack-list">
              {changedFiles.map((file) => (
                <li className="inline-card" key={file.raw}>
                  <div>
                    <strong>{file.path}</strong>
                    <p className="microcopy">{file.status ? titleCase(file.status) : "Modified"}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </article>
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Commit</p>
              <h3>Delivery shape</h3>
            </div>
          </div>
          {commitMetadata ? (
            <dl className="detail-list dense-list">
              <div>
                <dt>Branch</dt>
                <dd>{String(commitMetadata.branch_name ?? "No branch")}</dd>
              </div>
              <div>
                <dt>Commit SHA</dt>
                <dd>{String(commitMetadata.commit_sha ?? "No commit created")}</dd>
              </div>
              <div>
                <dt>Commit state</dt>
                <dd>{commitMetadata.commit_sha ? "Committed" : "Uncommitted"}</dd>
              </div>
            </dl>
          ) : (
            <p className="placeholder-copy">No commit metadata recorded</p>
          )}
          {snapshotMetadata ? (
            <>
              <p className="eyebrow">Snapshot</p>
              <pre className="code-block">{JSON.stringify(snapshotMetadata, null, 2)}</pre>
            </>
          ) : null}
        </article>
      </div>
      <article className="state-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Patch</p>
            <h3>Diff artifact</h3>
          </div>
        </div>
        {patchArtifact?.content_text ? (
          <pre className="code-block">{patchArtifact.content_text}</pre>
        ) : (
          <p className="placeholder-copy">No patch artifact recorded</p>
        )}
      </article>
    </section>
  );
}
