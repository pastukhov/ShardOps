import { Link } from "react-router-dom";

import { Repository, Workspace } from "../lib/api/types";
import { formatDateTime, titleCase } from "../lib/format";
import { Language } from "../lib/i18n";
import { StatusPill } from "./StatusPill";

interface WorkspacePanelProps {
  workspace: Workspace;
  repository: Repository | null;
  executionProfile: string;
  language: Language;
}

export function WorkspacePanel({
  workspace,
  repository,
  executionProfile,
  language,
}: WorkspacePanelProps) {
  return (
    <section className="state-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Workspace</p>
          <h2>Execution workspace</h2>
        </div>
        <StatusPill value={workspace.status} />
      </div>
      <dl className="detail-list">
        <div>
          <dt>Workspace id</dt>
          <dd>{workspace.id}</dd>
        </div>
        <div>
          <dt>Repository</dt>
          <dd>
            {repository ? (
              <Link className="inline-link" to={`/repositories/${repository.id}`}>
                {repository.name}
              </Link>
            ) : (
              "Unknown repository"
            )}
          </dd>
        </div>
        <div>
          <dt>Branch</dt>
          <dd>{workspace.branch_name ?? "No branch yet"}</dd>
        </div>
        <div>
          <dt>Base revision</dt>
          <dd>{workspace.base_revision ?? "Not selected"}</dd>
        </div>
        <div>
          <dt>Execution profile</dt>
          <dd>{titleCase(executionProfile)}</dd>
        </div>
        <div>
          <dt>Path</dt>
          <dd>{workspace.path}</dd>
        </div>
        <div>
          <dt>Retention policy</dt>
          <dd>{titleCase(workspace.retention_policy)}</dd>
        </div>
        <div>
          <dt>Cleanup state</dt>
          <dd>{titleCase(workspace.cleanup_state)}</dd>
        </div>
        <div>
          <dt>Last used</dt>
          <dd>{formatDateTime(workspace.last_used_at, language, "No signal")}</dd>
        </div>
        <div>
          <dt>Metadata</dt>
          <dd>{workspace.metadata_summary ?? "No metadata summary"}</dd>
        </div>
      </dl>
    </section>
  );
}
