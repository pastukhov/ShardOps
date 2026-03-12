def test_demo_planner_creates_deterministic_tasks_and_activates_goal(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Phase 4 demo",
            "description": "Run deterministic planner",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]

    plan_response = client.post(f"/api/demo/goals/{goal_id}/plan")
    tasks_response = client.get(f"/api/tasks?goal_id={goal_id}")
    goal_after = client.get(f"/api/goals/{goal_id}")

    assert plan_response.status_code == 200
    body = plan_response.json()
    assert body["goal_status"] == "active"
    assert 4 <= len(body["created_tasks"]) <= 5
    assert body["created_tasks"][0]["title"] == "Assess goal brief"
    assert tasks_response.status_code == 200
    assert tasks_response.json()["total"] == len(body["created_tasks"])
    assert goal_after.json()["status"] == "active"


def test_demo_executor_mixed_mode_surfaces_failure_and_approval_paths(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Phase 4 executor",
            "description": "Run deterministic executor",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/demo/goals/{goal_id}/plan")

    step_one = client.post(
        f"/api/demo/goals/{goal_id}/execute-step",
        json={"mode": "mixed", "agent_id": "demo-executor"},
    )
    step_two = client.post(
        f"/api/demo/goals/{goal_id}/execute-step",
        json={"mode": "mixed", "agent_id": "demo-executor"},
    )
    step_three = client.post(
        f"/api/demo/goals/{goal_id}/execute-step",
        json={"mode": "mixed", "agent_id": "demo-executor"},
    )
    approval_queue = client.get("/api/approval-requests?status=pending")
    tasks_response = client.get(f"/api/tasks?goal_id={goal_id}")

    assert step_one.status_code == 200
    assert step_one.json()["outcome"] == "completed"
    assert step_one.json()["created_subtasks"] == []
    assert step_two.status_code == 200
    assert step_two.json()["outcome"] == "completed"
    assert step_two.json()["created_subtasks"]
    assert step_three.status_code == 200
    assert step_three.json()["outcome"] == "failed"
    assert approval_queue.status_code == 200
    assert approval_queue.json()["total"] == 0
    assert any(task["status"] == "failed" for task in tasks_response.json()["items"])


def test_demo_executor_manual_task_requests_approval_and_blocks(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Phase 4 approval",
            "description": "Walk until approval gate",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/demo/goals/{goal_id}/plan")

    run_response = client.post(
        f"/api/demo/goals/{goal_id}/run",
        json={"mode": "success", "agent_id": "demo-executor", "max_steps": 4},
    )
    approval_step = client.post(
        f"/api/demo/goals/{goal_id}/execute-step",
        json={"mode": "mixed", "agent_id": "demo-executor"},
    )
    approval_queue = client.get("/api/approval-requests?status=pending")

    assert run_response.status_code == 200
    assert len(run_response.json()["steps"]) == 4
    assert approval_step.status_code == 200
    assert approval_step.json()["outcome"] == "approval_blocked"
    assert approval_step.json()["approval_requested"] is True
    assert approval_queue.status_code == 200
    assert approval_queue.json()["total"] == 1
