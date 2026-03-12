# Phase 1: Backend Core

## Goal

Build the backend foundation that stores goals and tasks, enforces lifecycle
rules, and serves executor-facing task context.

## Scope

- database schema for goals, tasks, dependencies, artifacts, logs, and
  approval requests;
- Alembic migrations for all backend entities;
- CRUD APIs for goals and tasks;
- lifecycle transition rules for goals and tasks;
- storage and retrieval for logs and artifacts;
- next-task selection logic;
- task context builder endpoint.

## Work Breakdown

### 1. Project Skeleton

- create FastAPI application structure;
- configure settings, database session management, and app startup;
- define API, service, repository, and model layers.

### 2. Data Model

- implement `Goal`;
- implement `Task`;
- implement `TaskDependency`;
- implement `Artifact`;
- implement `ExecutionLog`;
- implement `ApprovalRequest`;
- add indexes for common lookup paths such as goal, task status, parent task,
  and lease expiration.

### 3. Migrations

- create initial Alembic migration;
- verify schema can be created from scratch;
- verify migrations can be reapplied on a clean database.

### 4. Goal API

- create goal;
- list goals with filters;
- get goal details;
- pause goal;
- resume goal;
- cancel goal.

### 5. Task API

- list tasks with filters;
- get task details;
- patch editable task fields;
- retry task;
- cancel task;
- create subtasks.

### 6. Task Execution API

- implement `POST /api/executor/next-task`;
- implement `GET /api/tasks/{task_id}/context`;
- implement log append endpoint;
- implement artifact attach endpoint;
- implement complete, fail, and block endpoints.

### 7. Lifecycle and Validation

- enforce allowed goal transitions;
- enforce allowed task transitions;
- block execution when dependencies are incomplete;
- block execution when approval is required;
- validate planner and executor payloads.

### 8. Task Selection and Context Assembly

- select only tasks from active goals;
- select only tasks in `todo`;
- enforce dependency completion;
- exclude tasks pending approval;
- sort by priority descending and creation time ascending;
- build compressed task context from summaries, artifacts, and constraints.

## Deliverables

- runnable FastAPI backend;
- PostgreSQL schema managed by Alembic;
- complete core REST API for goals, tasks, execution, and approvals;
- working next-task selection logic;
- working context builder endpoint.

## Dependencies

- Docker Compose local environment;
- PostgreSQL and Redis available locally.

## Exit Criteria

- backend starts locally;
- database is created through migrations;
- goal and task flows work through the API;
- executor can fetch a task and context;
- logs and artifacts can be written and retrieved;
- lifecycle validation rejects invalid transitions.

## Manual Verification

- create a goal and confirm it persists;
- create tasks and dependencies;
- fetch the next task and confirm lease issuance;
- confirm blocked tasks are not returned;
- confirm context payload contains summaries instead of full history.
