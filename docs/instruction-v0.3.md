# ShardOps — v0.3 Execution Workspaces and Controlled Delivery

**Status:** Draft roadmap for the next milestone after `v0.2`
**Last updated:** 2026-04-03

## Objective

Implement the next milestone of **ShardOps** after `v0.2 Task-Oriented Control Plane`.

At this point, ShardOps is expected to already have:

- domain entities for goals, tasks, runs, agents, artifacts
- task and run lifecycle handling
- planner → executor → reviewer workflow
- task board / operator UI
- artifact persistence
- basic scheduler / dispatcher
- minimal observability

The purpose of `v0.3` is to make ShardOps capable of producing **real execution outputs in isolated workspaces**, integrating with Git repositories, and supporting a **controlled delivery workflow**.

This milestone should move the system from “task orchestration” to “task execution with reproducible code artifacts”.

---

## Milestone

# `v0.3 Execution Workspaces and Controlled Delivery`

This milestone must introduce:

- per-run isolated workspaces
- repository integration
- patch/diff capture
- branch lifecycle per run
- controlled PR/MR-oriented delivery flow
- execution profiles and capability-aware assignment
- light policy guardrails for risky actions
- stronger artifact lineage
- improved auditability

Do not attempt to solve full enterprise governance, distributed execution, or production-grade deployment orchestration in this milestone.

---

## Working rules

1. Build incrementally on top of `v0.2`; do not rewrite working foundations.
2. Preserve debuggability and auditability over convenience abstractions.
3. Keep all critical execution facts persisted, not only logged.
4. Favor explicit models and boring flows over “smart” hidden automation.
5. Ensure the system remains usable in single-node self-hosted mode.
6. Every backend execution path must be testable locally.
7. Dangerous actions must become more controlled, not less.
8. Git integration must be deterministic and recoverable.
9. Update docs together with implementation.
10. Prefer a narrow but real end-to-end workflow over broad incomplete scaffolding.

---

# Product intent

After `v0.3`, a user should be able to:

1. select or register a repository for work
2. create or choose a task
3. execute the task in an isolated workspace
4. see what files changed
5. inspect patch/diff artifacts
6. optionally commit changes to a task/run branch
7. optionally create a PR/MR-ready delivery artifact or stub integration
8. review, approve, reject, retry, or re-run in a clean workspace
9. understand exactly what happened during execution

This milestone is about **controlled and inspectable agent-assisted implementation work**.

---

# Scope of this stage

## In scope

### Execution environment
- workspace allocation per run
- workspace lifecycle management
- workspace cleanup / retention policy
- execution context snapshotting

### Repository integration
- repository registration
- clone / fetch / checkout support
- branch per task or per run
- diff/patch generation
- commit support
- delivery metadata

### Policy / control
- execution profiles
- capability-aware routing
- approval points for risky actions
- basic policy checks before write operations

### UI
- repository/workspace visibility
- diff and changed files visibility
- execution profile visibility
- delivery action visibility

### Quality
- integration coverage
- smoke coverage for repo-backed execution
- stronger audit trail
- extended metrics

## Out of scope

Do **not** spend time on the following beyond thin scaffolding:

- full GitHub/GitLab marketplace-style integration breadth
- enterprise RBAC
- multi-node remote workers
- advanced sandbox virtualization
- Kubernetes deployment execution
- complex secret brokerage
- cost optimization engines
- advanced policy DSL
- full rollback orchestration
- CI/CD system replacement

---

# Required deliverables

You must deliver all of the following.

## 1. Repository model

Introduce or extend entities to support repository-backed execution.

At minimum, support a `Repository` entity or equivalent model.

### Repository fields
- id
- project_id
- name
- provider type
- remote_url
- default_branch
- auth mode metadata
- local cache path or reference
- status
- created_at
- updated_at

### Notes
- this milestone may support only local/self-hosted Git and one provider mode if needed
- design should not block future support for GitHub/GitLab/other providers
- do not hardcode provider-specific semantics into the core domain model

---

## 2. Workspace model

Introduce a first-class `Workspace` entity or equivalent persisted execution concept.

### Minimum workspace fields
- id
- run_id
- repository_id
- path
- base_revision
- branch_name
- status
- created_at
- last_used_at
- retention_policy
- cleanup_state

### Workspace semantics
A workspace is the isolated filesystem context in which a run executes.

Requirements:
- one run must have at most one active writable workspace
- workspaces must be inspectable after execution, at least through metadata
- retention/cleanup decisions must be visible
- retries should be able to use either a fresh workspace or explicit reuse mode
- default behavior should prefer clean execution over implicit reuse

---

## 3. Execution profiles

Introduce explicit execution profiles.

### Minimum profiles
Use at least these or equivalents:

- `read_only_analysis`
- `repo_modify`
- `repo_modify_and_commit`
- `delivery_prepare`

### Execution profile semantics
Profiles constrain what a run is allowed to do.

Each profile should define at least:
- file read permission
- file write permission
- shell permission
- git commit permission
- delivery action permission
- MCP/tool usage allowances

### Notes
- profiles should be visible in API and UI
- assignment logic should consider profile compatibility with agent capabilities
- avoid hidden escalations of privileges mid-run

---

## 4. Capability-aware agent routing

Extend the agent model so the scheduler/dispatcher can choose agents based on execution needs.

### Required capability dimensions
In addition to existing flags, support at least:

- `can_manage_workspace`
- `can_clone_repo`
- `can_modify_repo`
- `can_commit_changes`
- `can_prepare_delivery`
- `can_generate_diff`
- `can_run_profile:<profile>` or equivalent mapping

### Requirements
- a task/run requiring repository modification cannot be assigned to an incompatible agent
- assignment failure should be explicit and inspectable
- capability mismatch should surface clearly in UI/API

---

## 5. Git-backed run flow

Implement a real repository-backed execution path.

## Minimum flow
1. select a repository
2. allocate workspace
3. clone or reuse local cached source safely
4. checkout default branch or configured base revision
5. create branch for task/run
6. execute run in workspace
7. capture modified files
8. generate patch/diff artifact
9. optionally commit changes
10. persist delivery metadata
11. expose results in UI/API

### Branching guidance
Use a deterministic branch naming convention, for example:

- `shardops/task/<task-id>`
- `shardops/run/<run-id>`
- or equivalent documented format

The naming strategy must be documented and stable.

### Requirements
- branch creation must be idempotent or safely recoverable
- base revision must be stored
- changed file list must be persisted or derivable reliably
- patch/diff must be persisted as an artifact
- commit metadata must be captured if commit occurs

---

## 6. Delivery model

Introduce a lightweight delivery concept.

At minimum, support a `Delivery` entity or equivalent metadata representation.

### Minimum delivery fields
- id
- run_id
- repository_id
- branch_name
- commit_sha nullable
- delivery_type
- status
- target_ref or target_branch
- created_at
- updated_at

### Minimum delivery types
- `branch_only`
- `commit_created`
- `pr_ready`
- `mr_ready`

This milestone does **not** require full native PR/MR creation against every provider.
A provider-backed implementation is acceptable if already easy, but a structured `pr_ready`/`mr_ready` delivery artifact is sufficient as the minimum.

### PR/MR-ready semantics
A delivery marked as `pr_ready` or `mr_ready` must contain enough information for a human or later integration layer to create the request:
- source branch
- target branch
- summary
- changed files summary
- review notes
- linkable artifacts

---

## 7. Artifact lineage

Extend artifact persistence so outputs are traceable through the whole execution chain.

Each artifact should be attributable to:
- project
- goal
- task
- run
- workspace if relevant
- repository if relevant
- delivery if relevant

### Required new artifact types
Add at least:
- `changed_files_json`
- `patch_diff`
- `commit_metadata_json`
- `delivery_manifest`
- `workspace_snapshot_metadata`

Do not store only opaque blobs with no metadata.

---

## 8. Policy guardrails

Introduce a lightweight policy layer for risky actions.

This is **not** a full policy engine.
Keep it small and explicit.

### Required policy checks
At minimum, control whether a run may:
- modify files
- execute shell commands
- commit to git
- prepare delivery artifacts
- act on protected/default branches directly

### Required behavior
- direct writes to default/protected branch must be blocked
- repository modification must require a compatible execution profile
- commit creation must require explicit allowed mode
- policy denials must be persisted as events and shown in UI/API

### Notes
- a static config-backed policy layer is acceptable
- do not hide denials inside logs only

---

## 9. Audit trail expansion

Strengthen auditability.

Persist clear records for:
- workspace creation
- base revision selection
- branch creation
- modified files detection
- diff generation
- commit creation
- delivery preparation
- policy denials
- cleanup actions

This information must be visible through `RunEvent` or equivalent structured timeline records.

---

# Required workflow

Implement the minimum useful repository-backed workflow:

## Task → Workspace → Execution → Delivery Preparation

### Step 1: task selection
- choose a task eligible for repository-backed execution
- ensure repository association exists
- ensure execution profile is valid

### Step 2: workspace preparation
- create workspace for the run
- establish repository base state
- create working branch
- record preparation events

### Step 3: execution
- run the supported agent in the workspace
- allow file modifications according to profile
- collect structured run events

### Step 4: result capture
- detect changed files
- generate diff/patch
- persist artifacts
- optionally create commit

### Step 5: review / delivery preparation
- show summary in UI
- allow human approval/rejection
- allow delivery preparation or mark as branch-only
- persist delivery record

At least one real end-to-end backend-backed repository workflow must work.

---

# API requirements

Implement or extend API endpoints to support this milestone.

## Minimum endpoint groups

### Repositories
- list repositories
- register repository
- get repository details
- update repository metadata
- test/access-check repository if supported

### Workspaces
- list workspaces
- get workspace details
- inspect workspace metadata
- request cleanup or mark retained if supported

### Runs
- start run with execution profile and repository context
- get run workspace metadata
- get changed files
- get diff artifact
- get commit/delivery metadata

### Deliveries
- list deliveries
- get delivery details
- create delivery record or prepare delivery
- mark delivery reviewed/approved/rejected if modeled

### Policies / profiles
- list execution profiles
- show allowed actions per profile
- surface policy denials in run details

## API quality
- define explicit schemas
- do not overload unrelated endpoints with hidden behavior
- document all execution profile enums
- document repository-backed run lifecycle

If an OpenAPI schema exists, update it.

---

# UI requirements

Extend the operator console to support repository-backed execution.

## Required views or sections

### 1. Repository view
Show at least:
- repository name
- provider
- default branch
- status
- last sync / last access if available
- linked project

Actions:
- register repository
- inspect repository details

### 2. Workspace section
For a run, show:
- workspace id
- repository
- base revision
- branch name
- profile
- status
- retention / cleanup state

### 3. Changed files and diff view
For a run, show:
- changed file list
- patch/diff artifact access
- commit metadata if created
- clear distinction between uncommitted and committed changes

### 4. Delivery section
Show:
- delivery type
- branch name
- target branch
- commit sha if any
- review summary
- readiness status

Actions:
- prepare delivery
- approve/reject delivery readiness
- mark branch-only
- retry run in fresh workspace

### 5. Policy visibility
For denied or restricted actions, show:
- what was blocked
- why it was blocked
- what profile or policy caused it

## UI constraints
- do not fake diffs in frontend state
- do not hide repository execution behind generic “completed” labels
- show execution profile clearly
- make risky actions visually explicit and reviewable

---

# Persistence and migrations

Introduce schema migrations for all new persisted structures.

## Requirements
- migrations must be reproducible locally
- existing `v0.2` data should migrate safely
- repository/workspace/delivery relationships must be explicit
- cleanup-related state must be persistable

If the project already has a migration system, use it.

---

# Observability requirements

Extend observability beyond `v0.2`.

## Metrics
Expose at least:
- repository-backed runs started
- workspace creations total
- workspace cleanup total
- policy denials total
- diff artifacts generated total
- commits created total
- deliveries prepared total
- repository-backed run duration histogram

## Logging
Use structured logs for:
- repository_id
- workspace_id
- run_id
- task_id
- agent_id
- branch_name
- base_revision
- delivery_id

## Guidance
Do not log secrets, credentials, or sensitive raw tokens.

---

# Testing requirements

You must add or update tests.

## Required backend tests
- workspace allocation tests
- branch naming and creation tests
- base revision persistence tests
- changed files detection tests
- diff artifact generation tests
- policy denial tests
- execution profile compatibility tests
- commit metadata persistence tests
- delivery record tests
- repository-backed run API tests

## Required UI tests
- repository view rendering
- workspace metadata rendering
- changed files list rendering
- diff access rendering
- delivery section rendering
- policy denial rendering
- retry in fresh workspace action flow

## Required smoke test
Create one repository-backed happy-path smoke test that validates:

1. a repository is registered
2. a task is selected for repo-backed work
3. a workspace is created
4. a branch is created from a known base revision
5. a run modifies files
6. changed files are detected
7. a patch/diff artifact is stored
8. an optional commit is created or delivery is marked branch-ready
9. UI/API can retrieve the execution results

Use a local test repository fixture if possible.
Do not rely on fragile external dependencies for the primary smoke path.

---

# Documentation requirements

Update docs as part of implementation.

## Required docs
- `docs/architecture-v0.3.md`
- `docs/repository-execution.md`
- `docs/workspaces.md`
- `docs/api.md`
- `docs/local-development.md`

## Documentation content

### architecture-v0.3
- repository-backed execution overview
- workspace lifecycle
- delivery preparation flow
- policy and profile model
- audit trail model

### repository-execution
- repository registration
- branch strategy
- base revision handling
- diff and commit handling
- delivery metadata semantics

### workspaces
- workspace lifecycle
- retention and cleanup behavior
- retry behavior
- clean vs reused workspace semantics

### api
- new endpoints
- schema changes
- enum definitions
- example repository-backed run flow

### local-development
- how to register local test repo
- how to run repo-backed execution
- how to inspect artifacts
- how to execute smoke test

---

# Suggested implementation order

Follow this order unless there is a strong reason to change it.

## Phase 1 — Repository and workspace foundations
Implement:
- repository model
- workspace model
- migrations
- workspace lifecycle basics
- branch/base revision metadata
- core CRUD/read APIs

### Exit criteria
- repositories can be registered
- workspaces can be created and persisted
- branch/base revision metadata is retrievable
- migrations apply cleanly

---

## Phase 2 — Repo-backed execution
Implement:
- execution profiles
- capability-aware routing
- workspace preparation
- repo-backed execution path
- changed files detection
- diff artifact generation
- optional commit support

### Exit criteria
- a run can execute in a repository workspace
- changed files are visible
- diff artifact is persisted
- policy restrictions are enforced

---

## Phase 3 — Delivery preparation and UI
Implement:
- delivery model
- delivery preparation flow
- repository/workspace/diff/delivery UI
- policy visibility in UI
- branch-only vs commit-created handling

### Exit criteria
- operator can inspect repo-backed runs from UI
- operator can inspect changed files and delivery readiness
- UI tests pass

---

## Phase 4 — Hardening
Implement:
- smoke test
- metrics
- audit trail completion
- cleanup handling
- docs

### Exit criteria
- smoke test passes
- local setup is reproducible
- core execution facts are auditable
- docs are sufficient for a new developer

---

# Acceptance criteria for the whole milestone

The milestone is complete only if all points below are true.

## Functional
- a repository can be registered and linked to project/task flow
- a run can execute in an isolated workspace
- base revision and branch are persisted
- file changes are detected
- a diff/patch artifact is generated
- risky actions are controlled by execution profile/policy
- optional commit creation works if enabled
- delivery metadata is created and inspectable
- operator can review repository-backed results in UI

## Technical
- migrations work cleanly
- policy denials are explicit and persisted
- capability-aware assignment works
- workspace lifecycle is persisted
- core endpoints are tested
- repository-backed smoke test passes
- metrics exist
- structured logs exist

## UX
- repository context is visible
- workspace context is visible
- changed files are visible
- diff access is available
- policy denials are understandable
- delivery readiness is visible and actionable

## Documentation
- architecture doc updated
- repository execution documented
- workspace lifecycle documented
- API documented
- local run instructions updated

---

# Non-goals and anti-patterns

Do not do the following:

1. Do not execute directly on the default/protected branch.
2. Do not keep critical execution context only in ephemeral workspace state.
3. Do not hide policy denials or capability mismatches inside logs.
4. Do not tightly couple repository logic to a single provider.
5. Do not make cleanup destructive without persisted metadata.
6. Do not produce diff artifacts that cannot be traced to run/workspace/repository.
7. Do not reuse dirty workspaces implicitly.
8. Do not build a full enterprise approval/governance system in this milestone.

---

# Implementation notes

## Prefer clean execution
Fresh workspaces are the safer default.
Reuse should be explicit, rare, and visible.

## Preserve reproducibility
A later operator must be able to understand:
- which repository was used
- which revision was the base
- which branch was created
- what changed
- whether anything was committed
- what delivery object was prepared

## Keep provider integration thin
The system should own the core execution model.
External Git provider integrations should remain adapters.

## Keep future expansion possible
The models introduced here should support later milestones such as:
- PR/MR native creation
- remote execution workers
- stronger policy enforcement
- richer CI/CD integration

But do not implement those future milestones now.

---

# Expected output from the agent

The implementation should result in:

1. code changes
2. migrations
3. tests
4. updated docs
5. a short implementation summary containing:
   - what was added
   - what remains intentionally deferred
   - how to run and verify locally

---

# Final instruction

Implement `v0.3 Execution Workspaces and Controlled Delivery` fully within the scope above.

When making tradeoffs:
- prefer isolated execution
- preserve explicit state
- favor auditability
- prioritize a real repository-backed happy path over broad integration surface area

If something is ambiguous, choose the option that best supports:
**single-node self-hosted execution, reproducible workspace-based runs, controlled repository modification, and later evolution toward native PR/MR-driven agent delivery**.
