from __future__ import annotations


def _create_project(client) -> dict:
    response = client.post(
        "/api/projects",
        json={
            "name": "v0.3 foundations",
            "description": "project for repository and workspace APIs",
            "settings": {},
        },
    )
    assert response.status_code == 201
    return response.json()


def _create_run(client, project_id: str) -> dict:
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project_id,
            "title": "repo-backed goal",
            "description": "create a run for workspace tests",
            "metadata_json": {},
        },
    ).json()
    client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Repo task",
            "description": "Needs a workspace",
            "priority": 5,
            "task_type": "implementation",
            "risk_level": "guarded",
            "metadata_json": {},
        },
    )
    client.post(
        "/api/agents",
        json={
            "name": "workspace-agent",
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
            },
        },
    )
    dispatch = client.post("/api/scheduler/dispatch")
    assert dispatch.status_code == 200
    assert dispatch.json()["count"] == 1
    return dispatch.json()["dispatched"][0]


def test_repositories_crud_and_check(client, tmp_path):
    project = _create_project(client)
    local_repo = tmp_path / "fixture-repo"
    local_repo.mkdir()

    created = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "fixture-repo",
            "provider_type": "local",
            "remote_url": str(local_repo),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "none"},
        },
    )
    assert created.status_code == 201
    repository = created.json()
    assert repository["local_cache_path"].endswith(repository["id"])

    listed = client.get(f"/api/repositories?project_id={project['id']}")
    assert listed.status_code == 200
    assert any(item["id"] == repository["id"] for item in listed.json()["items"])

    fetched = client.get(f"/api/repositories/{repository['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "fixture-repo"

    updated = client.patch(
        f"/api/repositories/{repository['id']}",
        json={"status": "ready", "default_branch": "develop"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "ready"
    assert updated.json()["default_branch"] == "develop"

    checked = client.post(f"/api/repositories/{repository['id']}/check")
    assert checked.status_code == 200
    assert checked.json()["accessible"] is True


def test_workspaces_crud_and_lifecycle(client, tmp_path):
    project = _create_project(client)
    run = _create_run(client, project["id"])

    repository_root = tmp_path / "workspace-repo"
    repository_root.mkdir()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "workspace-repo",
            "provider_type": "local",
            "remote_url": str(repository_root),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "none"},
        },
    ).json()

    created = client.post(
        "/api/workspaces",
        json={
            "run_id": run["run_id"],
            "repository_id": repository["id"],
            "base_revision": "abc123",
            "branch_name": "shardops/run/test",
        },
    )
    assert created.status_code == 201
    workspace = created.json()
    assert workspace["status"] == "ready"
    assert workspace["branch_name"] == "shardops/run/test"

    listed = client.get(f"/api/workspaces?repository_id={repository['id']}")
    assert listed.status_code == 200
    assert any(item["id"] == workspace["id"] for item in listed.json()["items"])

    activated = client.patch(
        f"/api/workspaces/{workspace['id']}",
        json={"status": "active"},
    )
    assert activated.status_code == 200
    assert activated.json()["status"] == "active"

    retained = client.post(
        f"/api/workspaces/{workspace['id']}/retain",
        json={"retention_policy": "retain_until_cleanup"},
    )
    assert retained.status_code == 200
    assert retained.json()["retention_policy"] == "retain_until_cleanup"

    cleanup = client.post(f"/api/workspaces/{workspace['id']}/cleanup")
    assert cleanup.status_code == 200
    assert cleanup.json()["status"] == "cleanup_pending"
    assert cleanup.json()["cleanup_state"] == "requested"

    cleanup_execute = client.post(f"/api/workspaces/{workspace['id']}/cleanup/execute")
    assert cleanup_execute.status_code == 200
    assert cleanup_execute.json()["status"] == "cleaned"
    assert cleanup_execute.json()["cleanup_state"] == "completed"
    assert cleanup_execute.json()["cleanup_deleted_path"] is True

    fetched = client.get(f"/api/workspaces/{workspace['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["base_revision"] == "abc123"
    assert fetched.json()["status"] == "cleaned"

    artifacts = client.get(f"/api/artifacts?workspace_id={workspace['id']}")
    assert artifacts.status_code == 200
    assert any(item["artifact_type"] == "workspace_snapshot_metadata" for item in artifacts.json()["items"])


def test_workspace_cleanup_respects_retain_policy(client, tmp_path):
    project = _create_project(client)
    run = _create_run(client, project["id"])
    repository_root = tmp_path / "retained-repo"
    repository_root.mkdir()
    repository = client.post(
        "/api/repositories",
        json={
            "project_id": project["id"],
            "name": "retained-repo",
            "provider_type": "local",
            "remote_url": str(repository_root),
            "default_branch": "main",
            "auth_mode_metadata": {"mode": "none"},
        },
    ).json()

    workspace = client.post(
        "/api/workspaces",
        json={
            "run_id": run["run_id"],
            "repository_id": repository["id"],
            "base_revision": "abc123",
            "branch_name": "shardops/run/retained",
        },
    ).json()

    client.patch(f"/api/workspaces/{workspace['id']}", json={"status": "active"})
    client.patch(f"/api/workspaces/{workspace['id']}", json={"status": "completed"})
    retained = client.post(
        f"/api/workspaces/{workspace['id']}/retain",
        json={"retention_policy": "retain"},
    )
    assert retained.status_code == 200

    cleanup_request = client.post(f"/api/workspaces/{workspace['id']}/cleanup")
    assert cleanup_request.status_code == 409
    assert cleanup_request.json()["detail"] == "Workspace is retained and cannot be cleaned"

    cleanup_execute = client.post(f"/api/workspaces/{workspace['id']}/cleanup/execute")
    assert cleanup_execute.status_code == 409
    assert cleanup_execute.json()["detail"] == "Workspace retention policy prevents cleanup"
