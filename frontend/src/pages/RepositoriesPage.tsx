import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { PageHeader } from "../components/PageHeader";
import { StatePanel } from "../components/StatePanel";
import { StatusPill } from "../components/StatusPill";
import {
  useCheckRepository,
  useCreateRepository,
  useProjects,
  useRepositories,
} from "../lib/hooks/useControlPlane";
import { formatDateTime } from "../lib/format";
import { useI18n } from "../lib/i18n";

export function RepositoriesPage() {
  const { language } = useI18n();
  const navigate = useNavigate();
  const repositoriesQuery = useRepositories();
  const projectsQuery = useProjects();
  const createRepositoryMutation = useCreateRepository();
  const checkRepositoryMutation = useCheckRepository();
  const [projectId, setProjectId] = useState("");
  const [name, setName] = useState("");
  const [remoteUrl, setRemoteUrl] = useState("");
  const [defaultBranch, setDefaultBranch] = useState("main");
  const [notes, setNotes] = useState("");

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!projectId || !name || !remoteUrl) {
      return;
    }
    createRepositoryMutation.mutate({
      project_id: projectId,
      name,
      remote_url: remoteUrl,
      default_branch: defaultBranch,
      notes: notes || null,
    }, {
      onSuccess: (repository) => {
        setName("");
        setRemoteUrl("");
        setDefaultBranch("main");
        setNotes("");
        navigate(`/repositories/${repository.id}`);
      },
    });
  }

  if (repositoriesQuery.isLoading || projectsQuery.isLoading) {
    return (
      <StatePanel title="Repositories" description="Loading repository registry">
        <div className="loading-bar" />
      </StatePanel>
    );
  }

  if (repositoriesQuery.error || projectsQuery.error) {
    return (
      <StatePanel
        title="Repositories"
        description={repositoriesQuery.error?.message ?? projectsQuery.error?.message ?? "Failed to load"}
      >
        <button className="ghost-button" onClick={() => repositoriesQuery.refetch()} type="button">
          Retry
        </button>
      </StatePanel>
    );
  }

  const repositories = repositoriesQuery.data?.items ?? [];
  const projects = projectsQuery.data?.items ?? [];

  useEffect(() => {
    if (!projectId && projects.length > 0) {
      setProjectId(projects[0].id);
    }
  }, [projectId, projects]);

  return (
    <>
      <PageHeader
        eyebrow="Repository Registry"
        title="Repositories"
        description="Register execution targets, validate access, and inspect repository-backed work."
      />
      <section className="two-column-grid">
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Register</p>
              <h2>Add repository</h2>
            </div>
          </div>
          <form className="compact-form" onSubmit={onSubmit}>
            <label>
              <span>Project</span>
              <select value={projectId} onChange={(event) => setProjectId(event.target.value)}>
                <option value="">Select project</option>
                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Name</span>
              <input value={name} onChange={(event) => setName(event.target.value)} />
            </label>
            <label>
              <span>Remote URL</span>
              <input value={remoteUrl} onChange={(event) => setRemoteUrl(event.target.value)} />
            </label>
            <label>
              <span>Default branch</span>
              <input value={defaultBranch} onChange={(event) => setDefaultBranch(event.target.value)} />
            </label>
            <label>
              <span>Notes</span>
              <textarea rows={3} value={notes} onChange={(event) => setNotes(event.target.value)} />
            </label>
            <button className="primary-button" disabled={createRepositoryMutation.isPending} type="submit">
              {createRepositoryMutation.isPending ? "Registering..." : "Register repository"}
            </button>
          </form>
        </article>
        <article className="state-panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Inventory</p>
              <h2>Registered repositories</h2>
            </div>
          </div>
          {repositories.length === 0 ? (
            <p className="placeholder-copy">No repositories registered</p>
          ) : (
            <div className="stack-list">
              {repositories.map((repository) => {
                const project = projects.find((item) => item.id === repository.project_id);
                return (
                  <article className="inline-card" key={repository.id}>
                    <div>
                      <div className="goal-card-topline">
                        <StatusPill value={repository.status} />
                        <span className="microcopy">{repository.provider_type}</span>
                      </div>
                      <strong>{repository.name}</strong>
                      <p className="microcopy">
                        {project?.name ?? repository.project_id} · {repository.default_branch} · last access{" "}
                        {formatDateTime(repository.last_accessed_at, language, "No signal")}
                      </p>
                      <p>{repository.remote_url}</p>
                    </div>
                    <div className="split-actions">
                      <button
                        className="ghost-button"
                        onClick={() => checkRepositoryMutation.mutate({ repositoryId: repository.id })}
                        type="button"
                      >
                        Check access
                      </button>
                      <Link className="primary-button" to={`/repositories/${repository.id}`}>
                        Inspect
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </article>
      </section>
      {checkRepositoryMutation.data ? (
        <StatePanel title="Repository check" description={checkRepositoryMutation.data.detail}>
          <StatusPill value={checkRepositoryMutation.data.accessible ? "approved" : "rejected"} />
        </StatePanel>
      ) : null}
    </>
  );
}
