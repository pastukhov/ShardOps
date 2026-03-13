# Technical Specification

MVP for ShardOps, a task-driven AI agent platform with UI and MCP integration.

## Objective

Build an MVP system where an AI agent can:

- accept a high-level goal from a user;
- decompose that goal into tasks;
- store tasks in an external persistent system;
- execute tasks one at a time or in small batches to avoid context overload;
- update task statuses, logs, and artifacts;
- create subtasks during execution;
- be monitored and controlled by a user through a web UI;
- integrate with the agent runtime through an MCP server that exposes
  task-related tools.

The MVP must be suitable for local development and later extension.

## Core Concept

The architecture must clearly separate:

- `Task Backend`: source of truth for goals, tasks, logs, artifacts, and
  approvals;
- `Web UI`: monitoring and operator control;
- `MCP Task Server`: adapter layer between the agent and the task backend;
- `Agent Runtime`: planner and executor using MCP tools.

Key principle:

The agent must not keep the entire project plan or full execution history in
prompt context. For each execution step, it should only receive:

- a short goal summary;
- the current task;
- dependency summaries;
- relevant artifacts;
- constraints and policy information.

## MVP Scope

### In Scope

- create goals;
- automatically decompose a goal into initial tasks;
- store tasks in a database;
- implement a task execution loop;
- manage task statuses and transitions;
- store execution logs;
- store task artifacts;
- provide a basic UI for monitoring and operator actions;
- support manual intervention by the operator;
- provide MCP tools for reading and updating tasks;
- run one planner and one executor;
- add basic guardrails using approvals and task states.

### Out of Scope

- multi-tenancy;
- full authentication and authorization;
- advanced role model;
- distributed execution across many nodes;
- advanced policy engine;
- complex dependency scheduling;
- vector memory / RAG;
- event bus architecture;
- prompt versioning system;
- collaborative real-time editing.

## Recommended Tech Stack

### Backend

- Python 3.12+;
- FastAPI;
- SQLAlchemy 2.x;
- Alembic;
- PostgreSQL.

### Queue and Locking

- Redis.

### Frontend Stack

- React;
- Vite or Next.js;
- TypeScript;
- `shadcn/ui` or another lightweight component set;
- TanStack Query;
- TanStack Table (optional).

### MCP

- Separate Python service: `mcp-task-server`;
- communication with backend over HTTP API.

### Local Environment

Docker Compose with:

- backend;
- UI;
- PostgreSQL;
- Redis;
- MCP server.

## Architecture

### Components

#### Task Backend

Responsible for:

- goals;
- tasks;
- artifacts;
- logs;
- approvals;
- orchestration API for planner and executor;
- task selection;
- task state transitions;
- context assembly for executor.

#### Web UI

Responsible for:

- showing goals;
- showing progress;
- showing tasks in tree or kanban form;
- showing task details;
- showing logs and artifacts;
- providing operator control actions.

#### MCP Task Server

Exposes tools to the agent for:

- fetching the next task;
- getting task context;
- writing logs;
- completing, failing, or blocking tasks;
- creating subtasks;
- requesting approval.

#### Agent Runtime

In MVP this may be external. The system must support the following interaction
model:

- planner receives a high-level goal;
- planner creates tasks through tools;
- executor fetches the next task;
- executor works only from task context;
- executor writes back results, logs, and artifacts through MCP.

## Core Entities

### Goal

A top-level objective provided by the user.

Fields:

- `id: UUID`
- `title: string`
- `description: text`
- `status: enum`
- `created_at: datetime`
- `updated_at: datetime`
- `last_activity_at: datetime | null`
- `created_by: string | null`
- `paused: bool`
- `metadata_json: jsonb`

Statuses:

- `new`
- `planning`
- `active`
- `paused`
- `done`
- `failed`
- `canceled`

### Task

The smallest unit of work.

Fields:

- `id: UUID`
- `goal_id: UUID`
- `parent_task_id: UUID | null`
- `title: string`
- `description: text`
- `status: enum`
- `priority: int`
- `task_type: enum`
- `risk_level: enum`
- `assignee_agent: string | null`
- `retry_count: int`
- `max_retries: int`
- `blocked_reason: text | null`
- `result_summary: text | null`
- `context_snapshot: jsonb | null`
- `needs_approval: bool`
- `approval_status: enum | null`
- `created_at: datetime`
- `updated_at: datetime`
- `started_at: datetime | null`
- `finished_at: datetime | null`
- `lease_until: datetime | null`
- `metadata_json: jsonb`

Statuses:

- `planned`
- `todo`
- `in_progress`
- `blocked`
- `done`
- `failed`
- `canceled`

`task_type`:

- `research`
- `implementation`
- `verification`
- `manual`
- `other`

`risk_level`:

- `safe`
- `guarded`
- `dangerous`

`approval_status`:

- `pending`
- `approved`
- `rejected`

### TaskDependency

Represents a dependency between tasks.

Fields:

- `id: UUID`
- `task_id: UUID`
- `depends_on_task_id: UUID`

### Artifact

An output produced during task execution.

Fields:

- `id: UUID`
- `task_id: UUID`
- `artifact_type: enum`
- `name: string`
- `uri: string`
- `summary: text | null`
- `content_text: text | null`
- `created_at: datetime`
- `metadata_json: jsonb`

`artifact_type`:

- `text`
- `file`
- `link`
- `json`
- `report`
- `patch`
- `other`

For MVP, text artifacts may be stored in the database, while file artifacts may
be represented as file paths or URLs.

### ExecutionLog

A log record attached to a task.

Fields:

- `id: UUID`
- `task_id: UUID`
- `level: enum`
- `message: text`
- `created_at: datetime`
- `source: enum`
- `metadata_json: jsonb`

`level`:

- `debug`
- `info`
- `warning`
- `error`

`source`:

- `system`
- `planner`
- `executor`
- `tool`
- `operator`

### ApprovalRequest

A request for human approval before performing a guarded or dangerous action.

Fields:

- `id: UUID`
- `task_id: UUID`
- `reason: text`
- `requested_action: text`
- `status: enum`
- `created_at: datetime`
- `resolved_at: datetime | null`
- `resolved_by: string | null`

`status`:

- `pending`
- `approved`
- `rejected`

## Lifecycle Rules

### Goal Lifecycle

Allowed transitions:

- `new -> planning`
- `planning -> active`
- `active -> paused`
- `paused -> active`
- `active -> done`
- `active -> failed`
- `active -> canceled`
- `paused -> canceled`

Rules:

- a goal becomes `done` when all required tasks are completed;
- a goal becomes `failed` when a terminal failure condition is reached;
- a goal becomes `paused` when paused by the operator.

### Task Lifecycle

Allowed transitions:

- `planned -> todo`
- `todo -> in_progress`
- `todo -> blocked`
- `in_progress -> done`
- `in_progress -> failed`
- `in_progress -> blocked`
- `failed -> todo`
- `blocked -> todo`
- `planned -> canceled`
- `todo -> canceled`
- `blocked -> canceled`

Rules:

- a task cannot move to `in_progress` if dependencies are not completed;
- a task with `needs_approval=true` cannot start until approved;
- when a task is assigned to an executor, a lease must be set;
- if the lease expires, recovery logic may move the task back to `todo`.

## Main User Flows

### Create Goal

The user creates a goal in the UI with:

- `title`
- `description`

System behavior:

- create goal with status `new`;
- transition goal to `planning`;
- invoke planner;
- receive initial tasks;
- store tasks with status `planned`;
- move ready tasks to `todo`;
- set goal status to `active`.

### Execute Task

Executor flow:

- request the next available task;
- receive the task and a lease;
- fetch task context;
- execute the task;
- write logs;
- attach artifacts;
- complete the task with status `done`, `failed`, or `blocked`;
- optionally create subtasks.

### Manual Intervention

Operator actions from the UI:

- pause goal;
- cancel goal;
- change task priority;
- edit task description;
- move `blocked -> todo`;
- retry failed task;
- approve or reject approval request;
- cancel a single task.

## Context Model

Critical requirement:

The backend must build a compressed task context rather than exposing the full
goal history.

### Task Context Must Include

- `goal_summary`
- `task`
- `dependency_summaries`
- `relevant_artifacts`
- `recent_logs_summary`
- `constraints`
- `approval_state`

Example:

```json
{
  "goal": {
    "id": "uuid",
    "title": "Build MVP",
    "summary": "Build ShardOps, an MVP task-driven AI agent platform"
  },
  "task": {
    "id": "uuid",
    "title": "Design API",
    "description": "Prepare REST API for goals/tasks/logs"
  },
  "dependencies": [
    {
      "task_id": "uuid",
      "summary": "Database schema has been approved"
    }
  ],
  "artifacts": [
    {
      "id": "uuid",
      "type": "text",
      "summary": "Draft database schema"
    }
  ],
  "constraints": [
    "Do not perform destructive actions without approval",
    "Do not include full goal history in prompt context"
  ],
  "approval": {
    "needs_approval": false,
    "status": null
  }
}
```

### Context Constraints

Implement:

- maximum 10 artifacts in context;
- maximum 20 recent logs to summarize;
- summaries preferred over raw full text where possible;
- a dedicated context-building endpoint, not client-side context assembly.

## Planner

### Planner Requirement

The planner does not need to be implemented as a built-in LLM runtime inside
the backend. However, the backend must support the following contract:

- send goal input to planner;
- receive proposed tasks;
- validate task output;
- persist tasks to the database.

### Task Decomposition Format

Expected JSON:

```json
{
  "tasks": [
    {
      "title": "Design database schema",
      "description": "Define tables and indexes",
      "priority": 100,
      "task_type": "implementation",
      "risk_level": "safe",
      "depends_on": []
    },
    {
      "title": "Implement backend API",
      "description": "Build CRUD endpoints",
      "priority": 90,
      "task_type": "implementation",
      "risk_level": "safe",
      "depends_on": ["Design database schema"]
    }
  ]
}
```

### Planner Constraints

The planner must:

- create between 1 and 20 initial tasks;
- avoid empty tasks;
- avoid obvious duplicates;
- avoid vague tasks like `do everything`;
- explicitly declare dependencies when needed.

The backend must validate planner output.

## Executor

### Executor Behavior

Executor loop:

- fetch next task;
- fetch task context;
- execute task;
- write logs;
- attach artifacts;
- finalize task;
- optionally create subtasks.

### Execution Result Format

```json
{
  "status": "done",
  "summary": "REST API for goals and tasks has been implemented",
  "artifacts": [
    {
      "artifact_type": "text",
      "name": "api-summary",
      "content_text": "Implemented endpoints for goals and tasks..."
    }
  ],
  "new_tasks": [
    {
      "title": "Write integration tests",
      "description": "Validate goal creation flow",
      "priority": 80,
      "task_type": "verification",
      "risk_level": "safe",
      "depends_on": []
    }
  ],
  "needs_replan": false
}
```

### Error Handling

Support:

- `failed`: execution failed;
- `blocked`: requires human input or external dependency;
- `retry`: operator-triggered retry from UI;
- incrementing `retry_count`.

For MVP, manual retry is enough. No advanced backoff is needed.

## Backend API

All endpoints must be implemented in the task backend.

### Goals

`POST /api/goals`

Create a new goal.

Request:

```json
{
  "title": "Build MVP",
  "description": "Create ShardOps with UI and MCP"
}
```

Response:

```json
{
  "id": "uuid",
  "status": "planning"
}
```

`GET /api/goals`

List goals with filters.

Query params:

- `status`
- `limit`
- `offset`

`GET /api/goals/{goal_id}`

Get goal details.

`POST /api/goals/{goal_id}/pause`

Pause a goal.

`POST /api/goals/{goal_id}/resume`

Resume a goal.

`POST /api/goals/{goal_id}/cancel`

Cancel a goal.

### Tasks

`GET /api/tasks`

List tasks with filters:

- `goal_id`
- `status`
- `parent_task_id`

`GET /api/tasks/{task_id}`

Get task details.

`PATCH /api/tasks/{task_id}`

Update a task.

Supported editable fields:

- `title`
- `description`
- `priority`
- `status` only for valid operator-triggered transitions

`POST /api/tasks/{task_id}/retry`

Move a failed or blocked task back to `todo`.

`POST /api/tasks/{task_id}/cancel`

Cancel a task.

`POST /api/tasks/{task_id}/subtasks`

Create subtasks.

### Task Execution

`POST /api/executor/next-task`

Return the next available task and acquire a lease.

Request:

```json
{
  "agent_id": "executor-1"
}
```

Response:

```json
{
  "task_id": "uuid",
  "lease_until": "2026-03-12T18:00:00Z"
}
```

If no tasks are available:

```json
{
  "task_id": null
}
```

`GET /api/tasks/{task_id}/context`

Return task context.

`POST /api/tasks/{task_id}/logs`

Append a log entry.

`POST /api/tasks/{task_id}/artifacts`

Attach an artifact.

`POST /api/tasks/{task_id}/complete`

Complete a task.

`POST /api/tasks/{task_id}/fail`

Mark a task as failed.

`POST /api/tasks/{task_id}/block`

Mark a task as blocked.

### Approvals

`POST /api/tasks/{task_id}/approval-request`

Create an approval request.

`GET /api/approval-requests`

List approval requests.

`POST /api/approval-requests/{approval_id}/approve`

Approve request.

`POST /api/approval-requests/{approval_id}/reject`

Reject request.

## MCP Server

The MCP server must be a separate service and must not contain core
orchestration business logic. It should be a thin adapter over the backend API.

### Minimum MCP Tools

Goal tools:

- `goal_create(title, description)`
- `goal_get(goal_id)`

Task tools:

- `task_next(agent_id)`
- `task_get(task_id)`
- `task_get_context(task_id)`
- `task_append_log(task_id, level, message)`
- `task_attach_artifact(task_id, artifact)`
- `task_complete(task_id, summary, artifacts?, new_tasks?, needs_replan?)`
- `task_fail(task_id, summary)`
- `task_block(task_id, reason)`
- `task_create_subtasks(task_id, subtasks[])`

Approval tools:

- `task_request_approval(task_id, reason, requested_action)`

### MCP Tool Behavior

Each tool must:

- validate required arguments;
- propagate backend errors clearly;
- never access the database directly;
- never hide validation errors from the backend.

## UI

### Required Views

#### Goals List

Show:

- `title`
- `status`
- task counts
- progress
- last activity

#### Goal Details View

Show:

- summary
- goal status
- task tree or kanban board
- buttons for pause, resume, and cancel

#### Task Details

Show:

- title
- description
- status
- priority
- dependencies
- result summary
- logs
- artifacts
- approval state
- operator actions

#### Approvals View

Show pending approval requests.

### Required UI Actions

The operator must be able to:

- create a goal;
- open goal details;
- open task details;
- pause and resume a goal;
- change task priority;
- retry failed or blocked tasks;
- approve or reject approval requests;
- cancel a task.

## Task Selection Logic

The backend must choose the next task using these rules:

- only tasks belonging to goals with status `active`;
- only tasks with status `todo`;
- all dependencies must be completed;
- tasks requiring approval must not be issued.

Ordering:

- `priority DESC`
- `created_at ASC`

For MVP, a single next-task selector is enough. No advanced fairness policy is
required.

## Lease and Recovery

### Lease Behavior

When a task is assigned to an executor:

- set task status to `in_progress`;
- set `lease_until`;
- set `assignee_agent`.

### Recovery Behavior

For MVP, implement a simple recovery mechanism:

- if task status is `in_progress` and `lease_until < now()`, it may be moved
  back to `todo`;
- log this event with source `system`.

A periodic background job in backend is acceptable.

## Metrics and Observability

Minimum required:

### Metrics

- `goals_total`
- `goals_active`
- `tasks_total`
- `tasks_in_progress`
- `tasks_failed_total`
- `tasks_blocked_total`
- `task_duration_seconds`
- `task_retries_total`
- `approval_requests_pending`

### Logging

- structured JSON logs in backend.

Correlation fields:

- `goal_id`
- `task_id`
- `agent_id`

### Health Endpoints

- `GET /healthz`
- `GET /readyz`

## Non-Functional Requirements

- application must run locally through Docker Compose;
- backend must be covered by Alembic migrations;
- backend must use typed Pydantic schemas;
- errors must return clear HTTP status codes;
- backend code must be split into layers: API, service, repository, and
  models.

Avoid a giant god-file full of mixed concerns, because LLMs adore creating
those and then everyone suffers.

## Suggested Project Structure

```text
/shardops
  /backend
    /app
      /api
      /models
      /schemas
      /services
      /repositories
      /workers
      /core
    alembic.ini
    /alembic
    Dockerfile
  /ui
    /src
      /pages
      /components
      /lib
    Dockerfile
  /mcp-server
    /app
    Dockerfile
  docker-compose.yml
  README.md
```

## Implementation Phases

### Phase 1: Backend Core

Implement:

- database models;
- migrations;
- CRUD for goals and tasks;
- lifecycle transitions;
- logs and artifacts;
- next-task selector;
- task context builder.

### Phase 2: UI

Implement:

- goals list;
- goal details;
- task details;
- approvals list;
- operator actions.

### Phase 3: MCP Adapter

Implement:

- `mcp-task-server`;
- MCP tools backed by backend API;
- error handling.

### Phase 4: Demo Flow

Implement:

- simple planner stub;
- simple executor stub;
- end-to-end demo scenario from goal creation to completion.

## Planner and Executor Stubs for MVP

To make the MVP testable without a real production-grade agent runtime, add:

### Planner Stub

- accepts a goal;
- creates 3 to 7 tasks using simple deterministic or mock logic.

### Executor Stub

- fetches next task;
- writes 2 to 3 log entries;
- completes the task;
- sometimes creates a subtask;
- sometimes marks a task as blocked or failed based on a mode or flag.

This is necessary for demonstrating orchestration and UI behavior. Otherwise
you end up with the classic industry masterpiece: "everything is ready except
the part that actually works."

## Acceptance Criteria

The MVP is accepted when:

- a goal can be created via the UI;
- initial tasks appear after goal creation;
- tasks are visible in the UI;
- the backend can return the next available task.

The executor can:

- fetch a task;
- fetch task context;
- write logs;
- attach artifacts;
- complete the task.

Also required:

- subtasks can be created;
- the UI allows pausing a goal;
- the UI allows resuming a goal;
- the UI allows canceling a goal;
- the UI allows retrying a task;
- the UI allows approving or rejecting an approval request;
- the MCP server exposes working tools for core operations.
