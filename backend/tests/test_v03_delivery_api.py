from __future__ import annotations

import subprocess
from pathlib import Path


def _init_local_git_repository(tmp_path: Path) -> Path:
    repository_path = tmp_path / "delivery-fixture-repository"
    repository_path.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repository_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "fixture@example.local"],
        cwd=repository_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Fixture"],
        cwd=repository_path,
        check=True,
        capture_output=True,
    )
    (repository_path / "README.md").write_text("# Delivery Fixture\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repository_path, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=repository_path, check=True, capture_output=True)
    return repository_path


def _create_repo_capable_agent(client) -> dict:
    response = client.post(
        "/api/agents",
        json={
            "name": "delivery-worker",
            "agent_type": "executor",
            "status": "online",
            "capabilities": {
                "can_plan": False,
                "can_execute": True,
                "can_review": False,
                "can_use_mcp": False,
                "can_edit_files": True,
                "can_run_shell": True,
                "can_emit_artifacts": True,
                "can_manage_workspace": True,
                "can_clone_repo": True,
                "can_modify_repo": True,
                "can_commit_changes": True,
                "can_prepare_delivery": True,
                "can_generate_diff": True,
                "can_run_profile:read_only_analysis": True,
                "can_run_profile:repo_modify": True,
                "can_run_profile:repo_modify_and_commit": True,
                "can_run_profile:delivery_prepare": True,
            },
        },
    )
    assert response.status_code == 201
    return response.json()


def test_delivery_prepare_and_review_flow(client, tmp_path):
    repository_path = _init_local_git_repository(tmp_path)
    project = client.post(
        "/api/projects",
        json={"name": "delivery project", "description": "phase 3", "settings": {}},
    ).json()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "delivery-fixture",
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
            "title": "Delivery goal",
            "description": "Prepare a delivery from repo-backed execution",
            "metadata_json": {},
        },
    ).json()
    task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Prepare branch delivery",
            "description": "Run repo-backed work and prepare delivery",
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
    run_id = dispatch.json()["dispatched"][0]["run_id"]

    run_response = client.post(f"/api/runs/{run_id}/execute")
    assert run_response.status_code == 200
    assert run_response.json()["status"] == "succeeded"

    workspace = client.get(f"/api/workspaces?run_id={run_id}").json()["items"][0]
    commit_artifacts = client.get(f"/api/artifacts?run_id={run_id}").json()["items"]
    commit_metadata = next(
        item for item in commit_artifacts if item["artifact_type"] == "commit_metadata_json"
    )

    delivery = client.post(
        "/api/deliveries",
        json={
            "run_id": run_id,
            "delivery_type": "pr_ready",
            "target_ref": "main",
            "summary": "Ready for PR review",
            "review_notes": "Initial delivery prep",
        },
    )
    assert delivery.status_code == 201
    prepared = delivery.json()
    assert prepared["status"] == "prepared"
    assert prepared["delivery_type"] == "pr_ready"
    assert prepared["target_ref"] == "main"
    assert prepared["branch_name"].startswith("shardops/run/")
    assert prepared["commit_sha"] is not None

    reviewed = client.post(
        f"/api/deliveries/{prepared['id']}/review",
        json={"review_notes": "Looks coherent"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "reviewed"

    approved = client.post(
        f"/api/deliveries/{prepared['id']}/approve",
        json={"review_notes": "Approved for handoff"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    deliveries = client.get(f"/api/deliveries?run_id={run_id}&repository_id={repository['id']}")
    assert deliveries.status_code == 200
    assert deliveries.json()["total"] == 1

    manifest_artifacts = client.get(
        f"/api/artifacts?delivery_id={prepared['id']}&repository_id={repository['id']}&workspace_id={workspace['id']}"
    )
    assert manifest_artifacts.status_code == 200
    items = manifest_artifacts.json()["items"]
    assert any(item["artifact_type"] == "delivery_manifest" for item in items)
    manifest = next(item for item in items if item["artifact_type"] == "delivery_manifest")
    assert manifest["delivery_id"] == prepared["id"]
    assert manifest["repository_id"] == repository["id"]
    assert manifest["workspace_id"] == workspace["id"]
    assert manifest["project_id"] == project["id"]
    assert manifest["goal_id"] == goal["id"]

    commit_artifact_filtered = client.get(
        f"/api/artifacts?run_id={run_id}&repository_id={repository['id']}&workspace_id={workspace['id']}"
    )
    assert commit_artifact_filtered.status_code == 200
    filtered_types = {item["artifact_type"] for item in commit_artifact_filtered.json()["items"]}
    assert "commit_metadata_json" in filtered_types
    assert commit_metadata["workspace_id"] == workspace["id"]

    task_response = client.get(f"/api/tasks/{task['id']}")
    assert task_response.status_code == 200
    assert task_response.json()["status"] == "done"
