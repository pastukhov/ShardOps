from __future__ import annotations

import subprocess
from pathlib import Path


def _init_local_git_repository(tmp_path: Path) -> Path:
    repository_path = tmp_path / "fixture-repository"
    repository_path.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repository_path, check=True)
    subprocess.run(["git", "config", "user.email", "fixture@example.local"], cwd=repository_path, check=True)
    subprocess.run(["git", "config", "user.name", "Fixture"], cwd=repository_path, check=True)
    (repository_path / "README.md").write_text("# Fixture\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repository_path, check=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=repository_path, check=True)
    return repository_path


def _create_repo_capable_agent(client) -> dict:
    response = client.post(
        "/api/agents",
        json={
            "name": "repo-worker",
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


def test_repo_backed_execution_generates_workspace_and_diff_artifacts(client, tmp_path):
    repository_path = _init_local_git_repository(tmp_path)
    project = client.post(
        "/api/projects",
        json={"name": "repo execution", "description": "phase 2", "settings": {}},
    ).json()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "fixture",
            "provider_type": "local",
            "remote_url": str(repository_path),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "local"},
        },
    ).json()
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project["id"],
            "title": "Repo task",
            "description": "Modify repository",
            "metadata_json": {},
        },
    ).json()
    task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Patch repository",
            "description": "Create a repository-backed change",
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

    run_response = client.post(f"/api/runs/{run_id}/execute")
    assert run_response.status_code == 200
    run = run_response.json()
    assert run["status"] == "succeeded"
    assert run["execution_profile"] == "repo_modify_and_commit"

    workspace_response = client.get(f"/api/workspaces?run_id={run_id}")
    assert workspace_response.status_code == 200
    workspaces = workspace_response.json()["items"]
    assert len(workspaces) == 1
    assert workspaces[0]["status"] == "completed"
    assert workspaces[0]["branch_name"].startswith("shardops/run/")

    artifacts_response = client.get(f"/api/artifacts?run_id={run_id}")
    assert artifacts_response.status_code == 200
    artifact_types = {item["artifact_type"] for item in artifacts_response.json()["items"]}
    assert "changed_files_json" in artifact_types
    assert "patch_diff" in artifact_types
    assert "commit_metadata_json" in artifact_types

    events_response = client.get(f"/api/runs/{run_id}/events")
    assert events_response.status_code == 200
    event_types = {item["event_type"] for item in events_response.json()["items"]}
    assert "workspace_created" in event_types
    assert "branch_created" in event_types
    assert "diff_generated" in event_types
    assert "commit_created" in event_types

    task_response = client.get(f"/api/tasks/{task['id']}")
    assert task_response.status_code == 200
    assert task_response.json()["status"] == "done"


def test_repo_backed_read_only_execution_records_policy_denial(client, tmp_path):
    repository_path = _init_local_git_repository(tmp_path)
    project = client.post(
        "/api/projects",
        json={"name": "policy project", "description": "phase 4", "settings": {}},
    ).json()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "policy-repo",
            "provider_type": "local",
            "remote_url": str(repository_path),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "local"},
        },
    ).json()
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project["id"],
            "title": "Policy goal",
            "description": "exercise policy denial",
            "metadata_json": {},
        },
    ).json()
    task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Read-only repository task",
            "description": "Should stop before modifying files",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "guarded",
            "metadata_json": {
                "repository_id": repository["id"],
                "execution_profile": "read_only_analysis",
            },
        },
    ).json()

    client.post(
        "/api/agents",
        json={
            "name": "policy-agent",
            "agent_type": "executor",
            "status": "online",
            "capabilities": {"can_execute": True},
        },
    )

    dispatch = client.post("/api/scheduler/dispatch")
    assert dispatch.status_code == 200
    assert dispatch.json()["count"] == 1
    run_id = dispatch.json()["dispatched"][0]["run_id"]

    run_response = client.post(f"/api/runs/{run_id}/execute")
    assert run_response.status_code == 200
    run = run_response.json()
    assert run["status"] == "succeeded"
    assert run["execution_profile"] == "read_only_analysis"

    artifacts_response = client.get(f"/api/artifacts?run_id={run_id}")
    assert artifacts_response.status_code == 200
    artifact_types = {item["artifact_type"] for item in artifacts_response.json()["items"]}
    assert "workspace_snapshot_metadata" in artifact_types

    events_response = client.get(f"/api/runs/{run_id}/events")
    assert events_response.status_code == 200
    event_types = {item["event_type"] for item in events_response.json()["items"]}
    assert "policy_denied" in event_types
    assert "workspace_created" in event_types
    assert "base_revision_selected" in event_types
    assert "branch_created" in event_types

    summary = client.get("/api/observability/metrics/summary")
    assert summary.status_code == 200
    assert summary.json()["policy_denials_total"] >= 1


def test_repo_task_without_compatible_agent_is_not_dispatched(client, tmp_path):
    repository_path = _init_local_git_repository(tmp_path)
    project = client.post(
        "/api/projects",
        json={"name": "dispatch project", "description": "phase 2", "settings": {}},
    ).json()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "dispatch-repo",
            "provider_type": "local",
            "remote_url": str(repository_path),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "local"},
        },
    ).json()
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project["id"],
            "title": "Dispatch gate",
            "description": "Need repo-modify agent",
            "metadata_json": {},
        },
    ).json()
    client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Needs repo capabilities",
            "description": "Do not dispatch to basic executor",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "guarded",
            "metadata_json": {
                "repository_id": repository["id"],
                "execution_profile": "repo_modify",
            },
        },
    )
    client.post(
        "/api/agents",
        json={
            "name": "basic-executor",
            "agent_type": "executor",
            "status": "online",
            "capabilities": {"can_execute": True},
        },
    )

    dispatch = client.post("/api/scheduler/dispatch")
    assert dispatch.status_code == 200
    assert dispatch.json()["count"] == 0


def test_execution_profiles_endpoint(client):
    response = client.get("/api/execution-profiles")
    assert response.status_code == 200
    profiles = {item["profile"] for item in response.json()["items"]}
    assert profiles == {
        "read_only_analysis",
        "repo_modify",
        "repo_modify_and_commit",
        "delivery_prepare",
    }
