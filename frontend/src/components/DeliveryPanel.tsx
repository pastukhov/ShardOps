import { Link } from "react-router-dom";

import { Delivery, Repository, Workspace } from "../lib/api/types";
import { titleCase } from "../lib/format";
import { StatusPill } from "./StatusPill";

interface DeliveryPanelProps {
  delivery: Delivery | null;
  repository: Repository | null;
  workspace: Workspace | null;
  busy?: boolean;
  onPrepareBranchOnly?: () => void;
  onPreparePullRequest?: () => void;
  onReview?: () => void;
  onApprove?: () => void;
  onReject?: () => void;
  onRetry?: () => void;
}

export function DeliveryPanel({
  delivery,
  repository,
  workspace,
  busy = false,
  onPrepareBranchOnly,
  onPreparePullRequest,
  onReview,
  onApprove,
  onReject,
  onRetry,
}: DeliveryPanelProps) {
  const targetBranch = delivery?.target_ref ?? repository?.default_branch ?? "main";

  return (
    <section className="state-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Delivery</p>
          <h2>Operator handoff</h2>
        </div>
        {delivery ? <StatusPill value={delivery.status} /> : <StatusPill value="pending" />}
      </div>
      <dl className="detail-list">
        <div>
          <dt>Repository</dt>
          <dd>
            {repository ? (
              <Link className="inline-link" to={`/repositories/${repository.id}`}>
                {repository.name}
              </Link>
            ) : (
              "No repository loaded"
            )}
          </dd>
        </div>
        <div>
          <dt>Branch</dt>
          <dd>{delivery?.branch_name ?? workspace?.branch_name ?? "No branch yet"}</dd>
        </div>
        <div>
          <dt>Target ref</dt>
          <dd>{targetBranch}</dd>
        </div>
        <div>
          <dt>Type</dt>
          <dd>{delivery ? titleCase(delivery.delivery_type) : "Not prepared"}</dd>
        </div>
        <div>
          <dt>Commit</dt>
          <dd>{delivery?.commit_sha ?? "No commit created"}</dd>
        </div>
        <div>
          <dt>Summary</dt>
          <dd>{delivery?.summary ?? "No delivery summary yet"}</dd>
        </div>
        <div>
          <dt>Review notes</dt>
          <dd>{delivery?.review_notes ?? "No review notes"}</dd>
        </div>
        <div>
          <dt>Changed files summary</dt>
          <dd>
            <pre className="code-block">{JSON.stringify(delivery?.changed_files_summary ?? {}, null, 2)}</pre>
          </dd>
        </div>
      </dl>
      <div className="stacked-actions">
        {!delivery ? (
          <div className="split-actions">
            {onPrepareBranchOnly ? (
              <button className="ghost-button" disabled={busy} onClick={onPrepareBranchOnly} type="button">
                Prepare branch-only
              </button>
            ) : null}
            {onPreparePullRequest ? (
              <button className="primary-button" disabled={busy} onClick={onPreparePullRequest} type="button">
                Prepare PR-ready
              </button>
            ) : null}
          </div>
        ) : (
          <div className="split-actions">
            {onReview ? (
              <button className="ghost-button" disabled={busy} onClick={onReview} type="button">
                Review
              </button>
            ) : null}
            {onApprove ? (
              <button className="primary-button" disabled={busy} onClick={onApprove} type="button">
                Approve
              </button>
            ) : null}
            {onReject ? (
              <button className="danger-button" disabled={busy} onClick={onReject} type="button">
                Reject
              </button>
            ) : null}
          </div>
        )}
        {onRetry ? (
          <button className="ghost-button" disabled={busy} onClick={onRetry} type="button">
            Retry run in fresh workspace
          </button>
        ) : null}
      </div>
    </section>
  );
}
