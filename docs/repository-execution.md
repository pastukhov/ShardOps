# Repository Execution

## Registration

Repositories are registered per project. A repository record stores:

- project linkage
- human-readable name
- provider type
- remote URL
- default branch
- auth metadata
- local cache path
- status
- last access timestamp
- operator notes

Typical API flow:

```bash
curl -X POST http://localhost:8010/api/repositories \
  -H 'Content-Type: application/json' \
  -d '{
    "project_id":"<project-id>",
    "name":"control-room",
    "provider_type":"local",
    "remote_url":"/tmp/control-room.git",
    "default_branch":"main",
    "auth_mode_metadata":{},
    "notes":"Local test repo"
  }'
```

## Branch Strategy

The execution path creates a dedicated workspace branch for a run. The branch
name is derived from the run identifier so it stays deterministic and easy to
inspect.

Recommended semantics:

- base from the repository default branch unless a base revision is supplied
- record the resolved base revision after checkout
- keep branch naming deterministic per run
- do not silently reuse a branch across unrelated runs

## Base Revision Handling

The base revision is the starting point for execution.

- if the run provides a base revision, the workspace checks it out
- otherwise the repository default branch is used
- the resolved commit SHA is stored on the workspace record
- the selected base revision is visible in the run timeline

This makes it possible to reproduce exactly what the run started from.

## Changed Files And Diff

Repository-backed runs generate inspectable change artifacts:

- `changed_files_json`
- `patch_diff`
- `workspace_snapshot_metadata` for read-only policy-denied runs
- `commit_metadata_json` when a commit is created

The operator UI treats these artifacts as first-class signals:

- changed files are listed explicitly
- patch content can be viewed directly
- commit metadata distinguishes committed from uncommitted changes
- policy-denied runs still emit a workspace snapshot artifact

## Commit Handling

Commit creation is optional and profile-gated.

- `repo_modify` allows file changes but not commits
- `repo_modify_and_commit` allows commits
- `delivery_prepare` allows commits and delivery preparation

When a commit is created, the run stores commit metadata and emits a
`commit_created` audit event.

## Delivery Metadata

Delivery metadata is a persisted record separate from the workspace and the
commit itself. It captures:

- delivery type
- source branch
- target ref
- commit SHA if available
- summary
- changed files summary
- review notes

This allows branch-only, commit-created, and review-ready handoff flows to be
represented without overloading the task/run model.

## Operational Semantics

- repository-backed runs should prefer clean execution over implicit reuse
- reuse must be explicit through workspace state and retention policy
- retry behavior should be visible in the UI and API
- if a profile blocks modification, the run should still be inspectable

## Local Repository Fixture

For development, use a local Git repository fixture rather than an external
service dependency. That keeps the repo-backed path reproducible in compose and
CI-style test runs.

Suggested local fixture pattern:

- initialize a bare repository under `/tmp` or the repo’s test fixtures
- point `remote_url` at that fixture
- configure the repository cache path locally if you want a faster clone source
- run a repository-backed execution against a task with the repository id
