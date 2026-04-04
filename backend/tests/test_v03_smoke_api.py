from __future__ import annotations

import subprocess
from pathlib import Path


def _init_local_git_repository(tmp_path: Path) -> Path:
    repository_path = tmp_path / "smoke-repository"
    repository_path.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repository_path, check=True)
    subprocess.run(["git", "config", "user.email", "fixture@example.local"], cwd=repository_path, check=True)
    subprocess.run(["git", "config", "user.name", "Fixture"], cwd=repository_path, check=True)
    (repository_path / "README.md").write_text("# Smoke fixture\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repository_path, check=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=repository_path, check=True)
    return repository_path


def _create_repo_capable_agent(client) -> dict:
    response = client.post(
        "/api/agents",
        json={
            "name": "smoke-repo-worker",
            "agent_type": "executor",
            "status": "online",
            "capabilities": {
                "can_execute": True,
                "can_manage_workspace": True,
                "can_clone_repo": True,
                "can_modify_repo": True,
                "can_commit_changes": True,
                "can_prepare_delivery": True,
                "can_generate_diff": True,
                "can_edit_files": True,
                "can_run_shell": True,
                "can_emit_artifacts": True,
            },
        },
    )
    assert response.status_code == 201
    return response.json()


def test_v03_repository_backed_happy_path_smoke(client, tmp_path):
    repository_path = _init_local_git_repository(tmp_path)
    project = client.post(
        "/api/projects",
        json={"name": "smoke project", "description": "v0.3 smoke", "settings": {}},
    ).json()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "smoke-fixture",
            "provider_type": "local",
            "remote_url": str(repository_path),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "local"},
            "notes": "Smoke repository",
        },
    ).json()
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project["id"],
            "title": "Smoke goal",
            "description": "Drive one repo-backed happy path",
            "metadata_json": {},
        },
    ).json()
    task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Smoke repo task",
            "description": "Produce a repository-backed change and prepare delivery",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "guarded",
            "metadata_json": {
                "repository_id": repository["id"],
                "execution_profile": "repo_modify_and_commit",
                "commit_changes": True,
            },
        },
    ).json()

    _create_repo_capable_agent(client)

    dispatch = client.post("/api/scheduler/dispatch")
    assert dispatch.status_code == 200
    assert dispatch.json()["count"] == 1
    run_id = dispatch.json()["dispatched"][0]["run_id"]

    execute = client.post(f"/api/runs/{run_id}/execute")
    assert execute.status_code == 200
    run = execute.json()
    assert run["status"] == "succeeded"
    assert run["execution_profile"] == "repo_modify_and_commit"

    workspace_list = client.get(f"/api/workspaces?run_id={run_id}")
    assert workspace_list.status_code == 200
    workspace = workspace_list.json()["items"][0]
    workspace_path = Path(workspace["path"])
    assert workspace["branch_name"].startswith("shardops/run/")
    assert workspace["base_revision"]

    artifacts = client.get(f"/api/artifacts?run_id={run_id}")
    assert artifacts.status_code == 200
    artifact_map = {item["artifact_type"]: item for item in artifacts.json()["items"]}
    assert "changed_files_json" in artifact_map
    assert "patch_diff" in artifact_map
    assert "commit_metadata_json" in artifact_map

    patch_content = client.get(f"/api/artifacts/{artifact_map['patch_diff']['id']}/content")
    assert patch_content.status_code == 200
    assert "diff --git" in patch_content.text

    delivery = client.post(
        "/api/deliveries",
        json={
            "run_id": run_id,
            "delivery_type": "pr_ready",
            "target_ref": "main",
            "summary": "Smoke delivery",
            "review_notes": "Prepared in smoke test",
        },
    )
    assert delivery.status_code == 201
    delivery_json = delivery.json()
    assert delivery_json["status"] == "prepared"
    assert delivery_json["delivery_type"] == "pr_ready"

    approve = client.post(
        f"/api/deliveries/{delivery_json['id']}/approve",
        json={"review_notes": "Approved in smoke test"},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    cleanup_request = client.post(f"/api/workspaces/{workspace['id']}/cleanup")
    assert cleanup_request.status_code == 200
    assert cleanup_request.json()["status"] == "cleanup_pending"
    assert cleanup_request.json()["cleanup_state"] == "requested"

    cleanup_execute = client.post(f"/api/workspaces/{workspace['id']}/cleanup/execute")
    assert cleanup_execute.status_code == 200
    cleanup_json = cleanup_execute.json()
    assert cleanup_json["status"] == "cleaned"
    assert cleanup_json["cleanup_state"] == "completed"
    assert cleanup_json["cleanup_deleted_path"] is True
    assert not workspace_path.exists()

    cleanup_artifacts = client.get(f"/api/artifacts?workspace_id={workspace['id']}")
    assert cleanup_artifacts.status_code == 200
    cleanup_items = cleanup_artifacts.json()["items"]
    cleanup_types = {item["artifact_type"] for item in cleanup_items}
    assert "workspace_snapshot_metadata" in cleanup_types
    snapshot_artifact = next(
        item for item in cleanup_items if item["artifact_type"] == "workspace_snapshot_metadata"
    )
    snapshot_content = client.get(f"/api/artifacts/{snapshot_artifact['id']}/content")
    assert snapshot_content.status_code == 200
    assert '"path_exists_before_cleanup": true' in snapshot_content.text

    events = client.get(f"/api/runs/{run_id}/events")
    assert events.status_code == 200
    event_types = {item["event_type"] for item in events.json()["items"]}
    assert {"workspace_created", "base_revision_selected", "branch_created", "diff_generated"}.issubset(
        event_types
    )
    assert "commit_created" in event_types
    assert "delivery_prepared" in event_types
    assert {"workspace_cleanup_requested", "workspace_cleanup_started", "workspace_cleanup_completed"}.issubset(
        event_types
    )

    summary = client.get("/api/observability/metrics/summary")
    assert summary.status_code == 200
    assert summary.json()["repo_backed_runs_started"] >= 1
    assert summary.json()["deliveries_prepared_total"] >= 1
    assert summary.json()["workspace_cleanup_total"] >= 1

    prometheus = client.get("/api/metrics/prometheus")
    assert prometheus.status_code == 200
    assert "shardops_repo_backed_runs_started_total" in prometheus.text
    assert "shardops_deliveries_prepared_total" in prometheus.text
    assert "shardops_workspace_cleanup_total" in prometheus.text

    task_response = client.get(f"/api/tasks/{task['id']}")
    assert task_response.status_code == 200
    assert task_response.json()["status"] == "done"
