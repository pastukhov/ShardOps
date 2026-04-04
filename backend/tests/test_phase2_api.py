import pytest

from app.core.config import get_settings
from app.models.enums import MemoryCandidateStatus
from app.services.memory_service import MemoryContextItem, MemoryProposalReceipt, MemoryService


class FakeMemoryProvider:
    def __init__(self) -> None:
        self.queries = []
        self.proposals = []
        self.statuses = {"cand-1": "accepted"}

    def get_relevant_context(self, query):
        self.queries.append(query)
        return [
            MemoryContextItem(
                external_id="mem-1",
                item_type="fact",
                statement="Use the last verified rollout checklist before resuming deploy work.",
                confidence="high",
                provenance="provider:test",
                source_ids=["source-1"],
                artifact_refs=[],
                payload_json={"provider": "fake"},
            )
        ]

    def propose_candidate(self, payload):
        self.proposals.append(payload)
        return MemoryProposalReceipt(
            external_id="cand-1",
            candidate_status=MemoryCandidateStatus.PENDING_REVIEW,
            statement=payload.statement,
            provenance="provider:test",
            source_ids=["candidate-1"],
            artifact_refs=payload.artifact_refs,
            payload_json={"provider": "fake"},
        )

    def get_candidate_statuses(self, external_ids):
        return {external_id: self.statuses[external_id] for external_id in external_ids if external_id in self.statuses}


@pytest.fixture
def fake_memory(monkeypatch):
    provider = FakeMemoryProvider()
    settings = get_settings()
    monkeypatch.setattr(settings, "memory_mcp_enabled", True)
    monkeypatch.setattr(settings, "memory_project_scope", "test-scope")
    monkeypatch.setattr(settings, "memory_mcp_top_k", 3)
    monkeypatch.setattr(MemoryService, "_build_provider", lambda self: provider)
    return provider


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
    assert task_response.json()["status"] == "ready"

    cancel_response = client.post(f"/api/goals/{goal_id}/cancel")
    tasks_response = client.get(f"/api/tasks?goal_id={goal_id}")

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"
    assert tasks_response.status_code == 200
    assert tasks_response.json()["items"][0]["status"] == "cancelled"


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
    assert task_after_approval.json()["status"] == "ready"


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


def test_runtime_creates_run_step_and_audit_history(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Runtime trace",
            "description": "Verify run and audit history",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Traceable task",
            "description": "Create runtime records",
            "priority": 20,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    lease_response = client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    complete_response = client.post(
        f"/api/tasks/{task_id}/complete",
        json={"summary": "Completed with runtime trace", "artifacts": [], "new_tasks": []},
    )
    runs_response = client.get(f"/api/tasks/{task_id}/runs")
    audit_response = client.get(f"/api/tasks/{task_id}/audit-events")
    context_response = client.get(f"/api/tasks/{task_id}/context")

    assert lease_response.status_code == 200
    assert lease_response.json()["task_id"] == task_id
    assert complete_response.status_code == 200
    assert complete_response.json()["task"]["status"] == "done"
    assert runs_response.status_code == 200
    assert len(runs_response.json()["items"]) == 1
    assert runs_response.json()["items"][0]["status"] == "succeeded"
    assert len(runs_response.json()["items"][0]["steps"]) == 1
    assert runs_response.json()["items"][0]["steps"][0]["status"] == "succeeded"
    assert audit_response.status_code == 200
    assert {item["event_type"] for item in audit_response.json()["items"]} >= {
        "task_status_changed",
        "run_started",
        "step_started",
        "step_finished",
        "run_finished",
    }
    assert context_response.status_code == 200
    assert context_response.json()["current_run"]["status"] == "succeeded"
    assert context_response.json()["latest_step"]["status"] == "succeeded"


def test_task_can_be_paused_replanned_and_resumed(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Operator controls",
            "description": "Verify pause replan resume flow",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Operator task",
            "description": "Needs human control",
            "priority": 30,
            "task_type": "manual",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    pause_response = client.post(
        f"/api/tasks/{task_id}/pause",
        json={"reason": "Pause for review", "actor_id": "operator-ui"},
    )
    replan_response = client.post(
        f"/api/tasks/{task_id}/replan",
        json={"reason": "Need updated plan", "actor_id": "operator-ui"},
    )
    resume_response = client.post(
        f"/api/tasks/{task_id}/resume",
        json={"reason": "Resume after changes", "actor_id": "operator-ui"},
    )
    runs_response = client.get(f"/api/tasks/{task_id}/runs")

    assert pause_response.status_code == 200
    assert pause_response.json()["status"] == "blocked"
    assert replan_response.status_code == 200
    assert replan_response.json()["status"] == "blocked"
    assert resume_response.status_code == 200
    assert resume_response.json()["status"] == "ready"
    assert runs_response.status_code == 200
    assert runs_response.json()["items"][0]["replan_count"] == 1


def test_replan_and_resume_read_memory_through_provider_boundary(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Memory checkpoints",
            "description": "Verify retrieval only at allowed checkpoints",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Resume deploy",
            "description": "Needs context before restart",
            "priority": 50,
            "task_type": "manual",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/pause",
        json={"reason": "Pause for operator review", "actor_id": "operator-ui"},
    )
    replan_response = client.post(
        f"/api/tasks/{task_id}/replan",
        json={"reason": "Need new plan", "actor_id": "operator-ui"},
    )
    resume_response = client.post(
        f"/api/tasks/{task_id}/resume",
        json={"reason": "Continue with new context", "actor_id": "operator-ui"},
    )
    context_response = client.get(f"/api/tasks/{task_id}/context")

    assert replan_response.status_code == 200
    assert resume_response.status_code == 200
    assert len(fake_memory.queries) == 2
    assert fake_memory.queries[0].project_scope == "test-scope"
    assert context_response.status_code == 200
    assert len(context_response.json()["memory_used"]) == 2
    assert context_response.json()["memory_used"][0]["direction"] == "retrieved"


def test_explicit_memory_read_returns_normalized_records(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Human requested memory",
            "description": "Allow on-demand retrieval",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Investigate drift",
            "description": "Needs memory on explicit request",
            "priority": 40,
            "task_type": "research",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    read_response = client.post(
        f"/api/tasks/{task_id}/memory/read",
        json={
            "reason": "Operator asked for prior context",
            "actor_id": "operator-ui",
            "artifact_refs": ["artifact-123"],
            "subtask_context": "Check previous rollout notes",
        },
    )
    audit_response = client.get(f"/api/tasks/{task_id}/audit-events")

    assert read_response.status_code == 200
    assert read_response.json()["items"][0]["external_id"] == "mem-1"
    assert read_response.json()["items"][0]["payload_json"]["checkpoint"] == "explicit_human_request"
    assert any(item["event_type"] == "memory_refresh_requested" for item in audit_response.json()["items"])


def test_complete_and_fail_propose_memory_candidates_through_provider_boundary(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Proposal checkpoints",
            "description": "Verify candidate memory governance",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    complete_task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Ship release checklist",
            "description": "Create durable release guidance",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    complete_task_id = complete_task_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    complete_response = client.post(
        f"/api/tasks/{complete_task_id}/complete",
        json={
            "summary": "Document the verified release checklist and reuse it for future rollouts.",
            "artifacts": [
                {
                    "artifact_type": "report",
                    "name": "Release checklist",
                    "summary": "Verified rollout checklist",
                    "content_text": "Step by step checklist",
                    "metadata_json": {},
                }
            ],
            "new_tasks": [],
        },
    )

    failed_task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Investigate rollout failure",
            "description": "Capture reusable failure pattern",
            "priority": 20,
            "task_type": "verification",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    failed_task_id = failed_task_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    fail_response = client.post(
        f"/api/tasks/{failed_task_id}/fail",
        json={
            "summary": "Rollback the deploy when health probes fail repeatedly after config drift."
        },
    )
    complete_context = client.get(f"/api/tasks/{complete_task_id}/context")
    failed_context = client.get(f"/api/tasks/{failed_task_id}/context")

    assert complete_response.status_code == 200
    assert fail_response.status_code == 200
    assert len(fake_memory.proposals) == 2
    assert fake_memory.proposals[0].proposal_reason == "task completed with reusable outcome"
    assert fake_memory.proposals[1].proposal_reason == "meaningful failure with reusable lesson"
    assert complete_context.json()["memory_proposed"][0]["candidate_status"] == "accepted"
    assert failed_context.json()["memory_proposed"][0]["candidate_status"] == "accepted"


def test_memory_proposals_deduplicate_across_tasks_within_project_scope(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Cross-task memory dedupe",
            "description": "Avoid duplicate memory across similar tasks",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    first_task_id = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "First rollout task",
            "description": "Creates the first reusable memory candidate",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    ).json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    first_complete = client.post(
        f"/api/tasks/{first_task_id}/complete",
        json={
            "summary": "Publish the verified rollback checklist for repeated rollout incidents.",
            "artifacts": [],
            "new_tasks": [],
        },
    )

    second_task_id = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Second rollout task",
            "description": "Would otherwise propose the same candidate again",
            "priority": 20,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    ).json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    second_complete = client.post(
        f"/api/tasks/{second_task_id}/complete",
        json={
            "summary": "Publish the verified rollback checklist for repeated rollout incidents.",
            "artifacts": [],
            "new_tasks": [],
        },
    )
    second_context = client.get(f"/api/tasks/{second_task_id}/context")

    assert first_complete.status_code == 200
    assert second_complete.status_code == 200
    assert len(fake_memory.proposals) == 1
    assert len(second_context.json()["memory_proposed"]) == 1
    assert second_context.json()["memory_proposed"][0]["statement"] == (
        "Publish the verified rollback checklist for repeated rollout incidents."
    )
    assert second_context.json()["memory_proposed"][0]["payload_json"]["deduplicated_from_task_id"] == first_task_id


def test_plan_snapshot_contract_and_candidate_status_refresh(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Plan snapshot",
            "description": "Persist original and current plan",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Snapshot task",
            "description": "Needs plan snapshots and memory status refresh",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    snapshot_response = client.post(
        f"/api/tasks/{task_id}/plan-snapshot",
        json={
            "current_plan": {
                "summary": "Initial rollout plan",
                "steps": ["prepare", "deploy"],
            },
            "reason": "initial planning",
            "actor_id": "operator-ui",
        },
    )
    updated_snapshot_response = client.post(
        f"/api/tasks/{task_id}/plan-snapshot",
        json={
            "current_plan": {
                "summary": "Replanned rollout",
                "steps": ["prepare", "deploy", "verify"],
            },
            "reason": "replan",
            "actor_id": "operator-ui",
        },
    )

    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/complete",
        json={
            "summary": "Published a reusable rollout plan with verification.",
            "artifacts": [],
            "new_tasks": [],
        },
    )
    refresh_response = client.post(
        f"/api/tasks/{task_id}/memory/refresh-statuses",
        json={"reason": "sync statuses", "actor_id": "operator-ui"},
    )
    context_response = client.get(f"/api/tasks/{task_id}/context")

    assert snapshot_response.status_code == 200
    assert updated_snapshot_response.status_code == 200
    assert refresh_response.status_code == 200
    assert refresh_response.json()["items"][0]["candidate_status"] == "accepted"
    assert context_response.status_code == 200
    assert context_response.json()["plans"]["original_plan"]["summary"] == "Initial rollout plan"
    assert context_response.json()["plans"]["current_plan"]["summary"] == "Replanned rollout"
    assert len(context_response.json()["plans"]["history"]) == 2
    assert context_response.json()["plans"]["diff"]["added_steps"] == ["verify"]
    assert context_response.json()["memory_proposed"][0]["candidate_status"] == "accepted"


def test_completed_task_can_store_quality_review_fields(client):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Quality review",
            "description": "Capture operator review fields",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Reviewable task",
            "description": "Needs post-run human review",
            "priority": 25,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/complete",
        json={
            "summary": "Documented the migration path and verified the cutover.",
            "artifacts": [],
            "new_tasks": [],
        },
    )

    review_response = client.post(
        f"/api/tasks/{task_id}/review",
        json={
            "goal_achieved": "yes",
            "plan_quality": "good",
            "memory_usefulness": "useful",
            "manual_rescue_needed": False,
            "unnecessary_subtask_count": 1,
        },
    )

    assert review_response.status_code == 200
    body = review_response.json()
    assert body["goal_achieved"] == "yes"
    assert body["plan_quality"] == "good"
    assert body["memory_usefulness"] == "useful"
    assert body["manual_rescue_needed"] is False
    assert body["unnecessary_subtask_count"] == 1


def test_run_trace_summary_preserves_memory_and_artifact_links(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Trace summary",
            "description": "Preserve artifact and memory ids",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Traceable completion",
            "description": "Creates both artifacts and memory proposals",
            "priority": 15,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/memory/read",
        json={
            "reason": "Load prior context",
            "actor_id": "operator-ui",
        },
    )
    complete_response = client.post(
        f"/api/tasks/{task_id}/complete",
        json={
            "summary": "Published a reusable deployment checklist with concrete rollback guidance.",
            "artifacts": [
                {
                    "artifact_type": "report",
                    "name": "Checklist",
                    "summary": "Deployment checklist",
                    "content_text": "Detailed checklist",
                    "metadata_json": {},
                }
            ],
            "new_tasks": [],
        },
    )
    runs_response = client.get(f"/api/tasks/{task_id}/runs")

    assert complete_response.status_code == 200
    assert runs_response.status_code == 200
    trace_summary = runs_response.json()["items"][0]["trace_summary"]
    assert len(trace_summary["retrieved_memory_ids"]) == 1
    assert len(trace_summary["proposed_memory_ids"]) == 1
    assert len(trace_summary["artifact_ids"]) == 1
    assert trace_summary["final_outcome"] == "Published a reusable deployment checklist with concrete rollback guidance."


def test_observability_metrics_include_runtime_and_memory_fields(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Observability",
            "description": "Aggregate runtime and memory metrics",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Metrics task",
            "description": "Generate runtime data",
            "priority": 30,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/memory/read",
        json={"reason": "Need context", "actor_id": "operator-ui"},
    )
    client.post(
        f"/api/tasks/{task_id}/complete",
        json={
            "summary": "Completed the task with enough signal to produce metrics output.",
            "artifacts": [],
            "new_tasks": [],
        },
    )
    client.post(
        f"/api/tasks/{task_id}/review",
        json={
            "goal_achieved": "yes",
            "plan_quality": "good",
            "memory_usefulness": "useful",
            "manual_rescue_needed": False,
            "unnecessary_subtask_count": 2,
        },
    )

    metrics_response = client.get("/api/observability/metrics")

    assert metrics_response.status_code == 200
    body = metrics_response.json()
    assert body["runtime"]["task_completion_rate"] == 1.0
    assert body["memory"]["candidate_proposal_count"] == 1
    assert body["memory"]["tasks_using_memory"] == 1
    assert body["review"]["goal_achieved_yes_count"] == 1
    assert body["review"]["plan_quality_good_count"] == 1
    assert body["review"]["memory_usefulness_useful_count"] == 1
    assert body["review"]["average_unnecessary_subtask_count"] == 2.0


def test_guardrails_limit_retries_replans_and_escalate_repeated_failures(
    client,
    fake_memory,
    monkeypatch,
):
    settings = get_settings()
    monkeypatch.setattr(settings, "execution_max_replans_per_task", 1)
    monkeypatch.setattr(settings, "execution_repeated_failure_threshold", 1)

    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Guardrails",
            "description": "Verify loop protection",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Looping task",
            "description": "Should not loop forever",
            "priority": 30,
            "task_type": "manual",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    task_id = task_response.json()["id"]

    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/pause",
        json={"reason": "Pause once", "actor_id": "operator-ui"},
    )
    first_replan = client.post(
        f"/api/tasks/{task_id}/replan",
        json={"reason": "Replan once", "actor_id": "operator-ui"},
    )
    second_replan = client.post(
        f"/api/tasks/{task_id}/replan",
        json={"reason": "Replan twice", "actor_id": "operator-ui"},
    )

    retry_target_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Retry capped task",
            "description": "Retry should stop at max_retries",
            "priority": 20,
            "task_type": "verification",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    retry_target_id = retry_target_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{retry_target_id}/fail",
        json={"summary": "First failure that can still be retried."},
    )
    retry_once = client.post(f"/api/tasks/{retry_target_id}/retry")
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{retry_target_id}/fail",
        json={"summary": "Second failure that can still be retried."},
    )
    retry_twice = client.post(f"/api/tasks/{retry_target_id}/retry")
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{retry_target_id}/fail",
        json={"summary": "Third failure should block another retry."},
    )
    retry_third = client.post(f"/api/tasks/{retry_target_id}/retry")

    failed_task_response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Escalated failure",
            "description": "Should move to blocked after repeated failure",
            "priority": 40,
            "task_type": "verification",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    failed_task_id = failed_task_response.json()["id"]
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{failed_task_id}/fail",
        json={"summary": "Initial failure before escalation."},
    )
    retry_promote = client.post(f"/api/tasks/{failed_task_id}/retry")
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    fail_response = client.post(
        f"/api/tasks/{failed_task_id}/fail",
        json={"summary": "Repeated deploy failure requires human intervention."},
    )

    assert first_replan.status_code == 200
    assert second_replan.status_code == 409
    assert retry_once.status_code == 200
    assert retry_twice.status_code == 200
    assert retry_third.status_code == 409
    assert retry_promote.status_code == 200
    assert fail_response.status_code == 200
    assert fail_response.json()["status"] == "blocked"


def test_observability_metrics_report_runtime_and_memory_health(client, fake_memory):
    goal_response = client.post(
        "/api/goals",
        json={
            "title": "Metrics",
            "description": "Measure runtime and memory quality",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = goal_response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")

    completed_task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Done task",
            "description": "Produce metrics data",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    ).json()
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{completed_task['id']}/complete",
        json={
            "summary": "Publish the rollout notes and reuse them in future incidents.",
            "artifacts": [],
            "new_tasks": [],
        },
    )

    blocked_task = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": "Blocked task",
            "description": "Create blocked state for metrics",
            "priority": 20,
            "task_type": "manual",
            "risk_level": "guarded",
            "depends_on": [],
            "metadata_json": {},
        },
    ).json()
    client.post(
        f"/api/tasks/{blocked_task['id']}/memory/read",
        json={"reason": "Need context", "actor_id": "operator-ui"},
    )
    client.post(
        f"/api/tasks/{blocked_task['id']}/block",
        json={"reason": "Waiting for human"},
    )

    metrics_response = client.get("/api/observability/metrics")

    assert metrics_response.status_code == 200
    body = metrics_response.json()
    assert body["runtime"]["task_completion_rate"] >= 0
    assert body["runtime"]["blocked_task_count"] == 1
    assert body["memory"]["candidate_proposal_count"] >= 1
    assert body["memory"]["tasks_using_memory"] >= 1
