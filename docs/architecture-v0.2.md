# Architecture v0.2

## Overview

ShardOps v0.2 is a task-oriented control plane with:

- React operator UI
- FastAPI backend
- PostgreSQL for primary state
- filesystem storage under `data/artifacts/` for artifact payloads

```mermaid
flowchart LR
  UI[Frontend UI] --> API[FastAPI API]
  API --> DB[(PostgreSQL)]
  API --> FS[(Artifact FS)]
```

## Backend Components

- API layer: thin routers under `backend/app/api/routes`
- Service layer: planner, scheduler, execution, task, approval, observability
- ORM layer: project, agent, goal, task, run, artifact, audit event, step run
- Persistence: SQLAlchemy ORM + Alembic migrations

## Execution Model

- Planning creates tasks plus dependency graph.
- Scheduler dispatches only runnable work.
- Execution records runs, steps, events, and artifacts.
- Human review can complete or re-open work after execution.

## Storage

- PostgreSQL stores metadata, state machines, and timelines.
- Filesystem stores artifact bytes; DB keeps metadata and URI.
