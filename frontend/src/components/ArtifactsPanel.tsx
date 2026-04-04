import { useState } from "react";

import { getArtifactContent } from "../lib/api/endpoints";
import { useArtifacts } from "../lib/hooks/useControlPlane";
import { formatDateTime, titleCase } from "../lib/format";
import { Language } from "../lib/i18n";
import { StatePanel } from "./StatePanel";

interface ArtifactsPanelProps {
  taskId?: string;
  runId?: string;
  title?: string;
  language?: Language;
}

export function ArtifactsPanel({
  taskId,
  runId,
  title = "Artifacts",
  language = "en",
}: ArtifactsPanelProps) {
  const artifactsQuery = useArtifacts({ taskId, runId });
  const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(null);
  const [selectedContent, setSelectedContent] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);

  async function previewArtifact(artifactId: string) {
    try {
      const content = await getArtifactContent(artifactId);
      setSelectedArtifactId(artifactId);
      setSelectedContent(content);
      setPreviewError(null);
    } catch (error) {
      setPreviewError(error instanceof Error ? error.message : "Failed to load artifact");
    }
  }

  if (artifactsQuery.isLoading) {
    return (
      <StatePanel title={title} description="Loading artifacts">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (artifactsQuery.error) {
    return (
      <StatePanel title={title} description={artifactsQuery.error.message}>
        <button className="ghost-button" onClick={() => artifactsQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const artifacts = artifactsQuery.data?.items ?? [];
  if (artifacts.length === 0) {
    return (
      <StatePanel title={title} description="No artifacts">
        <div className="placeholder-copy">No artifacts</div>
      </StatePanel>
    );
  }

  const selectedArtifact = artifacts.find((artifact) => artifact.id === selectedArtifactId);

  return (
    <section className="state-panel artifacts-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Outputs</p>
          <h2>{title}</h2>
        </div>
      </div>
      <div className="artifacts-layout">
        <div className="artifacts-list">
          {artifacts.map((artifact) => (
            <article className="artifact-row" key={artifact.id}>
              <div>
                <strong>{artifact.name}</strong>
                <p className="microcopy">
                  {titleCase(artifact.artifact_type)} · {artifact.size ?? "?"} bytes ·{" "}
                  {formatDateTime(artifact.created_at, language, "No signal")}
                </p>
                {artifact.workspace_id || artifact.delivery_id ? (
                  <p className="microcopy">
                    {artifact.workspace_id ? `Workspace ${artifact.workspace_id}` : ""}
                    {artifact.workspace_id && artifact.delivery_id ? " · " : ""}
                    {artifact.delivery_id ? `Delivery ${artifact.delivery_id}` : ""}
                  </p>
                ) : null}
              </div>
              <div className="split-actions">
                <button
                  className="ghost-button"
                  onClick={() => previewArtifact(artifact.id)}
                  type="button"
                >
                  View
                </button>
                {artifact.uri ? (
                  <a className="primary-button" href={artifact.uri} download>
                    Download
                  </a>
                ) : null}
              </div>
            </article>
          ))}
        </div>
        <div className="artifact-preview" data-testid="artifact-preview">
          {previewError ? <p>{previewError}</p> : null}
          {!selectedArtifact && !previewError ? (
            <p className="placeholder-copy">Select an artifact to preview</p>
          ) : null}
          {selectedArtifact && selectedContent ? (
            selectedArtifact.mime_type?.includes("markdown") ? (
              <article className="markdown-preview">
                {selectedContent.split("\n").map((line, index) => {
                  if (line.startsWith("# ")) {
                    return <h3 key={`${selectedArtifact.id}-${index}`}>{line.replace(/^# /, "")}</h3>;
                  }
                  return <p key={`${selectedArtifact.id}-${index}`}>{line || " "}</p>;
                })}
              </article>
            ) : selectedArtifact.mime_type?.includes("json") ? (
              <pre>{selectedContent}</pre>
            ) : (
              <pre>{selectedContent}</pre>
            )
          ) : null}
        </div>
      </div>
    </section>
  );
}
