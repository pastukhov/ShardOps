from __future__ import annotations


def test_projects_and_agents_crud(client):
    project_response = client.post(
        "/api/projects",
        json={
            "name": "v0.2 project",
            "description": "project for v0.2 backend tests",
            "settings": {"owner": "qa"},
        },
    )
    assert project_response.status_code == 201
    project = project_response.json()

    assert client.get(f"/api/projects/{project['id']}").status_code == 200
    projects_list = client.get("/api/projects")
    assert projects_list.status_code == 200
    assert any(item["id"] == project["id"] for item in projects_list.json()["items"])

    agent_response = client.post(
        "/api/agents",
        json={
            "name": "executor-1",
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
    assert agent_response.status_code == 201
    agent = agent_response.json()

    assert client.get(f"/api/agents/{agent['id']}").status_code == 200
    agents_list = client.get("/api/agents")
    assert agents_list.status_code == 200
    assert any(item["id"] == agent["id"] for item in agents_list.json()["items"])


def test_planner_scheduler_execute_and_metrics(client):
    project = client.post(
        "/api/projects",
        json={"name": "planner project", "description": "planner", "settings": {}},
    ).json()
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project["id"],
            "title": "Ship v0.2",
            "description": "Plan and execute a simple flow",
            "metadata_json": {},
        },
    ).json()

    plan_response = client.post(
        f"/api/goals/{goal['id']}/plan",
        json={
            "tasks": [
                {
                    "title": "Prepare",
                    "description": "First step",
                    "depends_on_indices": [],
                    "priority": 10,
                },
                {
                    "title": "Finish",
                    "description": "Second step",
                    "depends_on_indices": [0],
                    "priority": 5,
                },
            ]
        },
    )
    assert plan_response.status_code == 200
    planned_tasks = plan_response.json()["tasks"]
    assert planned_tasks[0]["status"] == "ready"
    assert planned_tasks[1]["status"] == "planned"

    agent = client.post(
        "/api/agents",
        json={
            "name": "executor-2",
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
    ).json()

    dispatch_response = client.post("/api/scheduler/dispatch")
    assert dispatch_response.status_code == 200
    dispatch = dispatch_response.json()
    assert dispatch["count"] == 1
    run_id = dispatch["dispatched"][0]["run_id"]
    task_id = dispatch["dispatched"][0]["task_id"]

    run_response = client.post(f"/api/runs/{run_id}/execute")
    assert run_response.status_code == 200
    assert run_response.json()["status"] == "succeeded"

    task_response = client.get(f"/api/tasks/{task_id}")
    assert task_response.status_code == 200
    assert task_response.json()["status"] == "done"

    events_response = client.get(f"/api/runs/{run_id}/events")
    assert events_response.status_code == 200
    assert len(events_response.json()["items"]) >= 1

    artifacts_response = client.get(f"/api/artifacts?run_id={run_id}")
    assert artifacts_response.status_code == 200
    assert len(artifacts_response.json()["items"]) >= 1

    metrics_response = client.get("/api/observability/metrics/summary")
    assert metrics_response.status_code == 200
    assert metrics_response.json()["tasks_total"] >= 1


def test_task_approve_and_reject_flow(client):
    project = client.post(
        "/api/projects",
        json={"name": "approval project", "description": "approvals", "settings": {}},
    ).json()
    goal = client.post(
        "/api/goals",
        json={
            "project_id": project["id"],
            "title": "Review gate goal",
            "description": "Check approve/reject endpoints",
            "metadata_json": {},
        },
    ).json()

    task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Reviewable task",
            "description": "Needs approval",
            "priority": 1,
            "task_type": "manual",
            "risk_level": "guarded",
            "metadata_json": {},
        },
    ).json()

    request = client.post(
        f"/api/tasks/{task['id']}/approval-request",
        json={
            "reason": "manual gate",
            "requested_action": "approve task",
        },
    )
    assert request.status_code == 201

    approve_response = client.post(
        f"/api/tasks/{task['id']}/approve",
        json={"note": "looks good"},
    )
    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "done"

    task_two = client.post(
        "/api/tasks",
        json={
            "goal_id": goal["id"],
            "title": "Rejected task",
            "description": "Needs another gate",
            "priority": 1,
            "task_type": "manual",
            "risk_level": "guarded",
            "metadata_json": {},
        },
    ).json()
    client.post(
        f"/api/tasks/{task_two['id']}/approval-request",
        json={
            "reason": "manual gate 2",
            "requested_action": "reject task",
        },
    )

    reject_response = client.post(
        f"/api/tasks/{task_two['id']}/reject",
        json={"reason": "needs rewrite"},
    )
    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "ready"

    filtered = client.get(
        f"/api/tasks?project_id={project['id']}&goal_id={goal['id']}"
    )
    assert filtered.status_code == 200
    assert len(filtered.json()["items"]) >= 2
