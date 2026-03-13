# Phase 4: Demo Flow

## Goal

Make the MVP demonstrable end to end without requiring a production-grade
planner or executor.

## Scope

- simple planner stub;
- simple executor stub;
- end-to-end demo flow from goal creation to completion.

## Work Breakdown

### 1. Planner Stub

- accept a goal as input;
- generate 3 to 7 tasks using deterministic or mock logic;
- assign priorities, types, and dependencies in a predictable format;
- send tasks through the same backend or MCP path planned for real execution.

### 2. Executor Stub

- fetch next task;
- fetch task context;
- write 2 to 3 log entries per task;
- attach at least one artifact where appropriate;
- complete the task on success;
- sometimes create a subtask;
- sometimes mark a task as blocked or failed based on a mode or flag.

### 3. Demo Orchestration

- create a simple local run flow;
- allow a user to create a goal and watch tasks appear;
- allow the executor stub to process tasks from the queue;
- surface progress updates in the UI.

### 4. Acceptance Pass

- verify goal creation;
- verify initial planning output;
- verify execution state changes;
- verify blocked and failed task paths;
- verify operator actions still work during the demo flow.

## Deliverables

- runnable planner stub;
- runnable executor stub;
- documented demo scenario for local MVP walkthrough;
- complete end-to-end flow across backend, UI, and MCP.

## Dependencies

- Phase 1 backend must be complete;
- Phase 2 UI must be usable;
- Phase 3 MCP adapter must expose required task tools.

## Exit Criteria

- a user can create a goal and see generated tasks;
- executor stub can process tasks from start to finish;
- logs and artifacts appear in the UI;
- subtasks can be generated during execution;
- blocked and failed paths are visible and recoverable.

## Manual Verification

- create a goal in the UI;
- run the planner stub and confirm tasks are created;
- run the executor stub and confirm task status transitions;
- verify at least one blocked or failed case;
- confirm the demo can be repeated on a fresh local environment.

## Local Walkthrough

Use this walkthrough to demonstrate the MVP on a fresh local checkout.

### 1. Start Services

- start the backend from `backend/`
- start the frontend from `frontend/`
- optionally start the MCP server from `mcp-task-server/`

Suggested local commands:

```bash
cd backend && UV_CACHE_DIR=.uv-cache uv run uvicorn app.main:app --reload --port 8010
cd frontend && npm run dev -- --host 127.0.0.1 --port 4173
cd mcp-task-server && UV_CACHE_DIR=.uv-cache uv run python -m mcp_task_server
```

### 2. Happy Path Demo

1. Open the goal details page in the UI and create a new goal.
2. Click `Run planner stub`.
3. Leave `Demo mode` set to `mixed`.
4. Click `Run executor step (Mixed)` until the verification task fails.
5. Open the failed task and confirm logs and artifacts were recorded.
6. Retry or continue execution as needed.

### 3. Approval Path Demo

1. Set `Demo mode` to `success`.
2. Run the executor until only the manual sign-off task remains.
3. Switch `Demo mode` to `mixed`.
4. Run one more executor step.
5. Confirm the task becomes blocked and a pending approval appears on the approvals page.
6. Approve the request and re-run execution to finish the walkthrough.

### 4. Forced Failure and Block Paths

- set `Demo mode` to `fail` and run one executor step to force a failed task
- set `Demo mode` to `block` and run one executor step to force a blocked task
- verify both states are visible from the goal board and task details view

### 5. Acceptance Checks

- planner creates 4 to 5 deterministic top-level tasks
- implementation can create a subtask during execution
- logs and artifacts appear on task details pages
- blocked, failed, and approval-gated paths are visible in the UI
- operator actions still work while demo tasks are active
