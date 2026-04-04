# Architecture v0.3

## Overview

ShardOps v0.3 extends the task control plane with repository-backed execution:

- React operator UI
- FastAPI backend
- PostgreSQL for domain state and timelines
- filesystem workspaces under `data/workspaces/`
- filesystem repository cache under `data/repository-cache/`

```mermaid
flowchart LR
  UI[Operator UI] --> API[FastAPI API]
  API --> DB[(PostgreSQL)]
  API --> WS[(Workspace FS)]
  API --> RC[(Repository Cache FS)]
```

## What Changed In v0.3

v0.2 modeled task orchestration. v0.3 adds the execution surface needed to
produce inspectable code changes:

- `Repository` entities for registered source targets
- `Workspace` entities for per-run isolated execution directories
- `Delivery` entities for controlled handoff metadata
- execution profiles for read/write/commit/delivery policy
- artifact lineage that links outputs to repository/workspace/delivery context
- UI surfaces for repositories, workspaces, changed files, diffs, and delivery

## Backend Layers

- API routers expose projects, repositories, workspaces, deliveries, execution
  profiles, tasks, runs, artifacts, approvals, scheduler, metrics, and
  observability endpoints.
- Services own the business flow: repository registration, workspace lifecycle,
  repo-backed execution, delivery preparation, and runtime/audit handling.
- ORM models now include repository, workspace, delivery, and extended artifact
  lineage fields.

## Execution Model

The repository-backed path is intentionally explicit:

1. select a repository
2. allocate or reuse the workspace record for the run
3. clone into the workspace or use a local cache source
4. checkout the base revision
5. create a task/run branch
6. execute the run
7. detect changed files
8. capture a patch/diff artifact
9. optionally create a commit
10. prepare delivery metadata
11. expose all of it through API and UI

Read-only profiles are allowed to inspect and snapshot, but they must not write
or commit. Write-capable profiles are constrained by agent capability checks.

## Policy Model

Execution profiles describe what the run is allowed to do.

- `read_only_analysis`
- `repo_modify`
- `repo_modify_and_commit`
- `delivery_prepare`

The scheduler and execution path use these profiles to gate:

- repository modification
- git commit creation
- delivery preparation
- capability-compatible agent assignment

If a profile disallows an action, the run writes a policy-denial audit event and
surfaces that denial in the run timeline.

## Workspace Lifecycle

Workspaces are persisted because they are operationally meaningful.

- a workspace is created for a run
- the run stores base revision and branch metadata
- workspace state transitions through ready/active/completed or cleanup states
- retention policy controls whether cleanup is deferred
- cleanup metadata is persisted before removal of filesystem contents

## Delivery Lifecycle

Deliveries are the controlled handoff record for a repo-backed run.

- `branch_only` means the run produced a branch but not a commit handoff
- `commit_created` means the run created a commit on the workspace branch
- `pr_ready` and `mr_ready` describe review-ready delivery metadata
- review transitions are recorded explicitly as `reviewed`, `approved`, or
  `rejected`

Delivery artifacts are stored as `delivery_manifest` and linked back to the run,
repository, workspace, and delivery record.

## Audit Trail

The v0.3 flow is traceable through `RunEvent` records.

Key event types include:

- `workspace_created`
- `repository_cloned`
- `base_revision_selected`
- `branch_created`
- `workspace_modified`
- `diff_generated`
- `commit_created`
- `policy_denied`
- `delivery_prepared`
- `delivery_reviewed`
- `delivery_approved`
- `delivery_rejected`
- `workspace_cleanup_requested`

Audit events are visible in the UI run timeline and retrievable through API.

## Observability

Phase 4 hardening keeps the existing metrics endpoints and extends them with
repo-backed signals in the backend implementation.

Operationally relevant signals include:

- repository-backed runs started
- workspace creations and cleanup requests
- policy denials
- diff artifact creation
- commit creation
- delivery preparation
- repository-backed run timing

Structured logs should carry the repository/workspace/run identifiers so the
operator can correlate backend events with UI timeline entries.

## Storage

- PostgreSQL stores repository, workspace, delivery, run, event, and artifact
  metadata.
- Filesystem workspaces hold the checked-out source and any run-produced files.
- Filesystem repository cache is used as an optional local clone source.
- Artifact bytes remain on disk or inline depending on artifact type and size.

## Design Constraints

- keep the system single-node and inspectable
- persist important execution facts instead of relying on logs only
- prefer deterministic branch and workspace naming
- do not hide retries or reuse semantics from the operator
