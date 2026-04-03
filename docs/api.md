# API v0.2

## Projects

- `GET /api/projects`
- `GET /api/projects/{project_id}`
- `POST /api/projects`

Example:

```bash
curl -X POST http://localhost:8010/api/projects \
  -H 'Content-Type: application/json' \
  -d '{"name":"Alpha","description":"Main project","settings":{}}'
```

## Agents

- `GET /api/agents`
- `GET /api/agents/{agent_id}`
- `POST /api/agents`
- `PATCH /api/agents/{agent_id}`

## Goals

- `GET /api/goals`
- `GET /api/goals/{goal_id}`
- `POST /api/goals`
- `POST /api/goals/{goal_id}/pause`
- `POST /api/goals/{goal_id}/resume`
- `POST /api/goals/{goal_id}/cancel`
- `POST /api/goals/{goal_id}/plan`

## Tasks

- `GET /api/tasks?status=&agent_id=&goal_id=&project_id=`
- `GET /api/tasks/{task_id}`
- `POST /api/tasks`
- `POST /api/tasks/{task_id}/approve`
- `POST /api/tasks/{task_id}/reject`
- `POST /api/tasks/{task_id}/retry`
- `POST /api/tasks/{task_id}/cancel`
- `POST /api/tasks/{task_id}/review`

## Runs

- `GET /api/tasks/{task_id}/runs`
- `GET /api/runs/{run_id}`
- `GET /api/runs/{run_id}/events`
- `POST /api/runs/{run_id}/execute`

## Artifacts

- `GET /api/artifacts?task_id=&run_id=`
- `GET /api/artifacts/{artifact_id}`
- `GET /api/artifacts/{artifact_id}/content`

## Scheduling and Metrics

- `POST /api/scheduler/dispatch`
- `GET /api/metrics`
- `GET /api/observability/metrics`
- `GET /api/observability/metrics-summary`
