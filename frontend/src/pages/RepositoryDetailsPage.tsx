import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import {
  useCheckRepository,
  useProjects,
  useRepositories,
  useRepository,
  useWorkspaces,
} from "../lib/hooks/useControlPlane";
import { formatDateTime } from "../lib/format";
import { useI18n } from "../lib/i18n";

export function RepositoryDetailsPage() {
  const { repositoryId } = useParams();
  const { language } = useI18n();
  const repositoryQuery = useRepository(repositoryId ?? "");
  const projectsQuery = useProjects();
  const workspacesQuery = useWorkspaces({ repositoryId: repositoryId ?? "" });
  const repositoriesQuery = useRepositories();
  const checkRepositoryMutation = useCheckRepository();
  const [accessResult, setAccessResult] = useState<{ accessible: boolean; detail: string } | null>(null);

  if (!repositoryId) {
    return (
      <StatePanel title="Missing repository id" description="Open a repository from the registry.">
        <Link className="ghost-button" to="/repositories">
          Back to repositories
        </Link>
      </StatePanel>
    );
  }

  if (
    repositoryQuery.isLoading ||
    projectsQuery.isLoading ||
    workspacesQuery.isLoading ||
    repositoriesQuery.isLoading
  ) {
    return (
      <StatePanel title="Repository details" description="Loading repository inventory">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (
    repositoryQuery.error ||
    !repositoryQuery.data ||
    projectsQuery.error ||
    workspacesQuery.error ||
    repositoriesQuery.error
  ) {
    return (
      <StatePanel
        title="Repository details"
        description={
          repositoryQuery.error?.message ??
          projectsQuery.error?.message ??
          workspacesQuery.error?.message ??
          repositoriesQuery.error?.message ??
          "Repository not found"
        }
      >
        <button className="ghost-button" onClick={() => repositoryQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const repository = repositoryQuery.data;
  const project = (projectsQuery.data?.items ?? []).find((item) => item.id === repository.project_id);
  const workspaces = workspacesQuery.data?.items ?? [];
  const relatedRepositories = (repositoriesQuery.data?.items ?? []).filter(
    (item) => item.project_id === repository.project_id && item.id !== repository.id,
  );

  return (
    <>
      <PageHeader
        eyebrow="Repository Details"
        title={repository.name}
        description={repository.remote_url}
      >
        <div className="metric-ribbon">
          <div>
            <strong>
              <StatusPill value={repository.status} />
            </strong>
            <span>Status</span>
          </div>
          <div>
            <strong>{repository.default_branch}</strong>
            <span>Default branch</span>
          </div>
          <div>
            <strong>{project?.name ?? repository.project_id}</strong>
            <span>Linked project</span>
          </div>
          <div>
            <strong>{formatDateTime(repository.last_accessed_at, language, "No signal")}</strong>
            <span>Last access</span>
          </div>
        </div>
      </PageHeader>
      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Metadata</p>
              <h2>Repository contract</h2>
            </div>
            <button
              className="ghost-button"
              disabled={checkRepositoryMutation.isPending}
              onClick={() =>
                checkRepositoryMutation.mutate(
                  { repositoryId: repository.id },
                  {
                    onSuccess: (result) => setAccessResult(result),
                  },
                )
              }
              type="button"
            >
              Check access
            </button>
          </div>
          <dl className="detail-list dense-list">
            <div>
              <dt>Provider</dt>
              <dd>{repository.provider_type}</dd>
            </div>
            <div>
              <dt>Cache</dt>
              <dd>{repository.local_cache_path ?? "Not cached"}</dd>
            </div>
          </dl>
          {repository.notes ? <p>{repository.notes}</p> : <p className="placeholder-copy">No notes.</p>}
          {accessResult ? (
            <p className="microcopy">
              {accessResult.accessible ? "Accessible" : "Blocked"}: {accessResult.detail}
            </p>
          ) : null}
        </article>
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Linked runs</p>
              <h2>Workspace lineage</h2>
            </div>
          </div>
          {workspaces.length === 0 ? (
            <p className="placeholder-copy">No runs linked yet.</p>
          ) : (
            <ul className="stack-list">
              {workspaces.map((workspace) => (
                <li className="inline-card" key={workspace.id}>
                  <div>
                    <strong>{workspace.branch_name ?? workspace.id}</strong>
                    <p className="microcopy">
                      {workspace.base_revision ?? "Base revision pending"} · {workspace.path}
                    </p>
                  </div>
                  <div className="split-actions">
                    <StatusPill value={workspace.status} />
                    <Link className="ghost-button" to={`/runs/${workspace.run_id}`}>
                      Open run
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </article>
      </section>
      {relatedRepositories.length > 0 ? (
        <section className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Project scope</p>
              <h2>Related repositories</h2>
            </div>
          </div>
          <div className="chip-row">
            {relatedRepositories.map((item) => (
              <Link className="capability-chip" key={item.id} to={`/repositories/${item.id}`}>
                {item.name}
              </Link>
            ))}
          </div>
        </section>
      ) : null}
    </>
  );
}
