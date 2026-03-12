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
