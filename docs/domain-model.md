# Domain Model v0.2

```mermaid
erDiagram
  PROJECT ||--o{ GOAL : contains
  PROJECT ||--o{ TASK : groups
  GOAL ||--o{ TASK : owns
  TASK ||--o{ TASK_RUN : executes
  TASK ||--o{ TASK_DEPENDENCY : depends
  TASK ||--o{ ARTIFACT : emits
  TASK ||--o{ AUDIT_EVENT : logs
  TASK_RUN ||--o{ STEP_RUN : contains
  TASK_RUN ||--o{ ARTIFACT : emits
  TASK_RUN ||--o{ AUDIT_EVENT : logs
  AGENT ||--o{ TASK_RUN : performs
  AGENT ||--o{ TASK : assigned
```

## Core Entities

- `Project`: top-level operational container.
- `Goal`: operator intent within a project.
- `Task`: schedulable unit of work, optionally dependent on other tasks.
- `TaskRun`: concrete execution attempt for a task.
- `StepRun`: step-level execution trace within a run.
- `Artifact`: persisted output metadata and optional inline content.
- `AuditEvent`: timeline event for task/run transitions.
- `Agent`: planner/executor/reviewer/generalist worker with capabilities.

## Task State Machine

```mermaid
stateDiagram-v2
  [*] --> new
  new --> planned
  new --> ready
  planned --> ready
  ready --> running
  ready --> blocked
  running --> done
  running --> failed
  running --> blocked
  new --> cancelled
  planned --> cancelled
  ready --> cancelled
  running --> cancelled
  blocked --> ready
  blocked --> done
  blocked --> cancelled
  failed --> ready
  failed --> cancelled
```

## Run State Machine

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> running
  running --> succeeded
  running --> failed
  pending --> cancelled
```

## Lifecycle Notes

- Tasks with unresolved dependencies remain `planned`.
- Completing a dependency can auto-promote dependents to `ready`.
- Retries create a new run attempt while preserving task identity.
