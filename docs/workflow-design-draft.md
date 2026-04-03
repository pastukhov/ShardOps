# Workflow Design Draft v0.2

## Flow

`Goal -> Planner -> Tasks -> Scheduler -> Run -> Review -> Done`

## Services

- `PlannerService.plan_goal(goal_id, plan)` creates tasks and dependency edges from a structured plan payload.
- `SchedulerService.dispatch_ready_tasks()` selects ready tasks without active runs, locks rows, finds a compatible online agent, and creates a pending run.
- `ExecutionService.execute_run(run_id)` advances a pending run to running, performs minimal execution, records step/audit events, stores an artifact, and finalizes task/run states.
- `TaskService.approve_task/reject_task/retry_task/cancel_task()` handles operator review and recovery transitions.
- `RuntimeService` owns task/run transitions, audit logging, dependency checks, and dependent auto-unblock.

## Happy Path

```mermaid
sequenceDiagram
  participant UI
  participant API
  participant Planner
  participant Scheduler
  participant Executor
  participant DB

  UI->>API: POST /goals/{id}/plan
  API->>Planner: plan_goal(goal_id, tasks)
  Planner->>DB: create tasks + dependencies
  Planner->>DB: mark dependency-free tasks ready

  UI->>API: POST /scheduler/dispatch
  API->>Scheduler: dispatch_ready_tasks()
  Scheduler->>DB: lock ready task + create pending run

  UI->>API: POST /runs/{id}/execute
  API->>Executor: execute_run(run_id)
  Executor->>DB: run_started + step_started
  Executor->>DB: artifact + audit events
  Executor->>DB: run_succeeded + task done/blocked

  UI->>API: POST /tasks/{id}/approve
  API->>DB: task done + unblock dependents
```

## Failure Paths

- Execution failure: `pending -> running -> failed`, task becomes `failed`.
- Human review required: successful run puts task into `blocked` with review reason.
- Review rejection: task returns to `ready`.
- Retry: `failed/blocked -> ready`, `retry_count` increments.
- Cancel: non-terminal task transitions to `cancelled`.

## Scheduler Notes

- Single-pass endpoint first, background loop optional later.
- Selection order: `priority desc`, then `created_at asc`.
- Uses row locking and active-run checks to avoid duplicate dispatch.
- Capability gate: only `online` agents with `can_execute=true`.
