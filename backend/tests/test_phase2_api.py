def test_goal_can_be_resumed_from_planning(client):
    create_response = client.post(
        "/api/goals",
        json={
            "title": "Phase 2 UI",
            "description": "Build operator UI",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )

    assert create_response.status_code == 201
    goal = create_response.json()
    assert goal["status"] == "planning"

    resume_response = client.post(f"/api/goals/{goal['id']}/resume")

    assert resume_response.status_code == 200
    assert resume_response.json()["status"] == "active"


def test_goal_cancel_updates_task_list(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Cancel smoke",
            "description": "Verify cancel propagation",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Cancelable task",
            "description": "Task should be canceled with goal",
            "priority": 50,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )

    assert task_response.status_code == 201
    assert task_response.json()["status"] == "todo"

    cancel_response = client.post(f"/api/goals/{goal_id}/cancel")
    tasks_response = client.get(f"/api/tasks?goal_id={goal_id}")

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "canceled"
    assert tasks_response.status_code == 200
    assert tasks_response.json()["items"][0]["status"] == "canceled"


def test_approval_queue_lists_and_resolves_requests(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Approval smoke",
            "description": "Verify queue and resolution",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Deploy release",
            "description": "Needs operator sign-off",
            "priority": 50,
            "task_type": "manual",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    create_approval_response = client.post(
        f"/api/tasks/{task_id}/approval-request",
        json={
            "reason": "Need deploy confirmation",
            "requested_action": "approve deployment",
        },
    )
    approvals_response = client.get("/api/approval-requests?status=pending")

    assert create_approval_response.status_code == 201
    assert approvals_response.status_code == 200
    assert approvals_response.json()["total"] == 1

    approval_id = approvals_response.json()["items"][0]["id"]
    approve_response = client.post(
        f"/api/approval-requests/{approval_id}/approve",
        json={"resolved_by": "operator-ui"},
    )
    task_after_approval = client.get(f"/api/tasks/{task_id}")

    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "approved"
    assert task_after_approval.status_code == 200
    assert task_after_approval.json()["approval_status"] == "approved"
    assert task_after_approval.json()["needs_approval"] is False


def test_task_context_includes_dependencies_logs_and_artifacts(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Context smoke",
            "description": "Verify task context payload",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    dependency_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Prepare release",
            "description": "Gather deployment inputs",
            "priority": 40,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    dependency_id = dependency_response.json()["id"]
    lease_response = client.post(
        "/api/executor/next-task",
        json={"agent_id": "test-agent"},
    )
    assert lease_response.status_code == 200
    assert lease_response.json()["task_id"] == dependency_id
    dependency_complete = client.post(
        f"/api/tasks/{dependency_id}/complete",
        json={"summary": "Release inputs prepared", "artifacts": [], "new_tasks": []},
    )
    assert dependency_complete.status_code == 200

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Verify deployment",
            "description": "Investigate failure and recover",
            "priority": 80,
            "task_type": "verification",
            "risk_level": "guarded",
            "depends_on": [dependency_id],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    client.post(
        f"/api/tasks/{task_id}/logs",
        json={
            "level": "error",
            "message": "Probe failed",
            "source": "executor",
            "metadata_json": {},
        },
    )
    client.post(
        f"/api/tasks/{task_id}/artifacts",
        json={
            "artifact_type": "report",
            "name": "Rollback report",
            "summary": "Rollback report",
            "content_text": "Detailed report",
            "metadata_json": {},
        },
    )
    client.post(
        f"/api/tasks/{task_id}/approval-request",
        json={
            "reason": "Need rollback sign-off",
            "requested_action": "approve rollback",
        },
    )

    context_response = client.get(f"/api/tasks/{task_id}/context")

    assert context_response.status_code == 200
    body = context_response.json()
    assert body["goal"]["title"] == "Context smoke"
    assert body["dependencies"][0]["task_id"] == dependency_id
    assert body["dependencies"][0]["summary"] == "Release inputs prepared"
    assert body["artifacts"][0]["summary"] == "Rollback report"
    assert body["recent_logs_summary"][0] == "error: Probe failed"
    assert body["approval"]["needs_approval"] is True
    assert body["approval"]["status"] == "pending"
