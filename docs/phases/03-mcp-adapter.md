# Phase 3: MCP Adapter

## Goal

Expose backend task operations to the agent runtime through a thin MCP adapter
without duplicating backend orchestration logic.

## Scope

- standalone `mcp-task-server`;
- MCP tools for goals, tasks, execution, subtasks, and approvals;
- argument validation and backend error propagation.

## Work Breakdown

### 1. MCP Service Skeleton

- create standalone Python service;
- configure backend base URL and authentication strategy if needed later;
- define MCP server entrypoint and tool registration.

### 2. Goal Tools

- implement `goal_create(title, description)`;
- implement `goal_get(goal_id)`.

### 3. Task Tools

- implement `task_next(agent_id)`;
- implement `task_get(task_id)`;
- implement `task_get_context(task_id)`;
- implement `task_append_log(task_id, level, message)`;
- implement `task_attach_artifact(task_id, artifact)`;
- implement `task_complete(task_id, summary, artifacts?, new_tasks?,
  needs_replan?)`;
- implement `task_fail(task_id, summary)`;
- implement `task_block(task_id, reason)`;
- implement `task_create_subtasks(task_id, subtasks[])`.

### 4. Approval Tools

- implement `task_request_approval(task_id, reason, requested_action)`.

### 5. Validation and Error Handling

- validate required arguments before backend calls;
- return backend validation errors clearly;
- preserve backend failure semantics;
- avoid direct database access from MCP service.

## Deliverables

- runnable `mcp-task-server`;
- minimum MCP tool set connected to backend API;
- clear error behavior for invalid requests and backend failures.

## Dependencies

- Phase 1 backend API must be complete;
- API contracts for task execution and approvals must be stable.

## Exit Criteria

- agent can create and inspect goals through MCP;
- agent can fetch tasks and context through MCP;
- agent can write logs, attach artifacts, and finalize tasks through MCP;
- agent can request approval through MCP;
- MCP server stays thin and contains no duplicated orchestration logic.

## Manual Verification

- call each MCP tool against a local backend;
- confirm invalid arguments return clear tool errors;
- confirm backend failures surface without being hidden or rewritten.
