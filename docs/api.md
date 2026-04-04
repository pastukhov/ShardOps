# API v0.3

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

## Repositories

- `GET /api/repositories?project_id=&status=`
- `GET /api/repositories/{repository_id}`
- `POST /api/repositories`
- `PATCH /api/repositories/{repository_id}`
- `POST /api/repositories/{repository_id}/check`

Repository create payload:

```json
{
  "project_id": "uuid",
  "name": "control-room",
  "provider_type": "local",
  "remote_url": "/tmp/control-room.git",
  "default_branch": "main",
  "auth_mode_metadata": {},
  "local_cache_path": "data/repository-cache/control-room",
  "notes": "Local test repo"
}
```

## Workspaces

- `GET /api/workspaces?run_id=&repository_id=&status=`
- `GET /api/workspaces/{workspace_id}`
- `POST /api/workspaces`
- `PATCH /api/workspaces/{workspace_id}`
- `POST /api/workspaces/{workspace_id}/retain`
- `POST /api/workspaces/{workspace_id}/cleanup`

## Execution Profiles

- `GET /api/execution-profiles`

Profiles currently include:

- `read_only_analysis`
- `repo_modify`
- `repo_modify_and_commit`
- `delivery_prepare`

## Deliveries

- `GET /api/deliveries?run_id=&repository_id=&status=`
- `GET /api/deliveries/{delivery_id}`
- `POST /api/deliveries`
- `POST /api/deliveries/{delivery_id}/review`
- `POST /api/deliveries/{delivery_id}/approve`
- `POST /api/deliveries/{delivery_id}/reject`

## Goals

- `GET /api/goals`
- `GET /api/goals/{goal_id}`
- `POST /api/goals`
- `POST /api/goals/{goal_id}/pause`
- `POST /api/goals/{goal_id}/resume`
- `POST /api/goals/{goal_id}/cancel`
- `POST /api/goals/{goal_id}/plan`

## Tasks

- `GET /api/tasks?status=&agent_id=&goal_id=&project_id=&parent_task_id=`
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

Run responses now include `execution_profile`.

## Artifacts

- `GET /api/artifacts?task_id=&run_id=&project_id=&goal_id=&repository_id=&workspace_id=&delivery_id=`
- `GET /api/artifacts/{artifact_id}`
- `GET /api/artifacts/{artifact_id}/content`

Artifact types now include:

- `changed_files_json`
- `patch_diff`
- `commit_metadata_json`
- `delivery_manifest`
- `workspace_snapshot_metadata`

Artifact responses now include lineage fields:

- `project_id`
- `goal_id`
- `repository_id`
- `workspace_id`
- `delivery_id`

Workspace responses include:

- `repository_id`
- `base_revision`
- `branch_name`
- `retention_policy`
- `cleanup_state`

Delivery responses include:

- `repository_id`
- `branch_name`
- `commit_sha`
- `delivery_type`
- `status`
- `target_ref`
- `changed_files_summary`

## Scheduling And Metrics

- `POST /api/scheduler/dispatch`
- `GET /api/metrics`
- `GET /api/observability/metrics`
- `GET /api/observability/metrics-summary`

## Example Repo-Backed Flow

```bash
curl -X POST http://localhost:8010/api/repositories \
  -H 'Content-Type: application/json' \
  -d '{"project_id":"...","name":"control-room","provider_type":"local","remote_url":"/tmp/control-room.git","default_branch":"main","auth_mode_metadata":{}}'

curl -X POST http://localhost:8010/api/scheduler/dispatch
curl -X POST http://localhost:8010/api/runs/{run_id}/execute
curl http://localhost:8010/api/workspaces?run_id={run_id}
curl http://localhost:8010/api/artifacts?run_id={run_id}
curl http://localhost:8010/api/deliveries?run_id={run_id}
```
