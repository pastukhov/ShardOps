from __future__ import annotations

from datetime import timedelta
import uuid

import pytest

from app.core.config import get_settings
from app.models.enums import MemoryCandidateStatus
from app.services.memory_service import MemoryContextItem, MemoryProposalReceipt, MemoryService


class FakeMemoryProvider:
    def __init__(self) -> None:
        self.queries = []
        self.proposals = []

    def get_relevant_context(self, query):
        self.queries.append(query)
        return [
            MemoryContextItem(
                external_id="mem-guard-1",
                item_type="fact",
                statement="Reuse the known-good rollout checklist before touching deploy state again.",
                confidence="high",
                provenance="provider:test",
                source_ids=["source-guard-1"],
                artifact_refs=[],
                payload_json={"provider": "fake"},
            )
        ]

    def propose_candidate(self, payload):
        self.proposals.append(payload)
        return MemoryProposalReceipt(
            external_id=f"cand-{len(self.proposals)}",
            candidate_status=MemoryCandidateStatus.PENDING_REVIEW,
            statement=payload.statement,
            provenance="provider:test",
            source_ids=["candidate-guard-1"],
            artifact_refs=payload.artifact_refs,
            payload_json={"provider": "fake"},
        )


@pytest.fixture
def fake_memory(monkeypatch):
    provider = FakeMemoryProvider()
    settings = get_settings()
    monkeypatch.setattr(settings, "memory_mcp_enabled", True)
    monkeypatch.setattr(settings, "memory_project_scope", "test-scope")
    monkeypatch.setattr(MemoryService, "_build_provider", lambda self: provider)
    return provider


def _create_goal(client, title: str) -> str:
    response = client.post(
        "/api/goals",
        json={
            "title": title,
            "description": f"{title} description",
            "created_by": "operator-ui",
            "metadata_json": {},
        },
    )
    goal_id = response.json()["id"]
    client.post(f"/api/goals/{goal_id}/resume")
    return goal_id


def _create_task(client, goal_id: str, title: str) -> str:
    response = client.post(
        "/api/tasks",
        json={
            "goal_id": goal_id,
            "title": title,
            "description": f"{title} description with enough detail to matter later.",
            "priority": 10,
            "task_type": "implementation",
            "risk_level": "safe",
            "depends_on": [],
            "metadata_json": {},
        },
    )
    return response.json()["id"]


def test_observability_metrics_include_runtime_and_memory_signals(client, fake_memory):
    goal_id = _create_goal(client, "Metrics goal")
    task_id = _create_task(client, goal_id, "Metrics task")

    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/memory/read",
        json={"reason": "Need context", "actor_id": "operator-ui"},
    )
    client.post(
        f"/api/tasks/{task_id}/complete",
        json={
            "summary": "Preserve the validated rollout sequence for future similar incidents.",
            "artifacts": [],
            "new_tasks": [],
        },
    )
    client.post(
        f"/api/tasks/{task_id}/review",
        json={
            "goal_achieved": "partial",
            "plan_quality": "acceptable",
            "memory_usefulness": "noisy",
            "manual_rescue_needed": True,
            "unnecessary_subtask_count": 1,
        },
    )

    response = client.get("/api/observability/metrics")

    assert response.status_code == 200
    body = response.json()
    assert body["runtime"]["task_completion_rate"] == 1.0
    assert body["memory"]["retrieval_calls_per_task"] == 1.0
    assert body["memory"]["average_retrieved_item_count"] == 1.0
    assert body["memory"]["candidate_proposal_count"] == 1
    assert body["review"]["goal_achieved_partial_count"] == 1
    assert body["review"]["plan_quality_acceptable_count"] == 1
    assert body["review"]["memory_usefulness_noisy_count"] == 1
    assert body["review"]["manual_rescue_needed_count"] == 1


def test_retry_limit_guardrail_requires_human_intervention(client):
    goal_id = _create_goal(client, "Retry guard goal")
    task_id = _create_task(client, goal_id, "Retry guarded task")

    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/fail",
        json={"summary": "The rollout failed because configuration drift broke the probes."},
    )
    client.post(f"/api/tasks/{task_id}/retry")
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/fail",
        json={"summary": "The rollout failed again because configuration drift still broke the probes."},
    )
    client.post(f"/api/tasks/{task_id}/retry")
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})
    client.post(
        f"/api/tasks/{task_id}/fail",
        json={"summary": "The rollout failed a third time because the same drift remained unresolved."},
    )

    retry_response = client.post(f"/api/tasks/{task_id}/retry")

    assert retry_response.status_code == 409
    assert retry_response.json()["detail"] == "Retry limit reached; human intervention required"


def test_timeout_guardrail_moves_running_task_to_blocked(client, session_factory):
    goal_id = _create_goal(client, "Timeout goal")
    task_id = _create_task(client, goal_id, "Timeout task")
    client.post("/api/executor/next-task", json={"agent_id": "test-agent"})

    settings = get_settings()
    with session_factory() as session:
        from app.models.runtime import StepRun, TaskRun
        from app.models.task import Task

        task = session.query(Task).filter(Task.id == uuid.UUID(task_id)).one()
        task_run = session.query(TaskRun).filter(TaskRun.task_id == task.id).one()
        step_run = session.query(StepRun).filter(StepRun.task_run_id == task_run.id).one()
        task_run.started_at = task_run.started_at - timedelta(seconds=settings.execution_timeout_seconds + 5)
        step_run.started_at = step_run.started_at - timedelta(seconds=settings.execution_timeout_seconds + 5)
        session.commit()

    context_response = client.get(f"/api/tasks/{task_id}/context")
    task_response = client.get(f"/api/tasks/{task_id}")

    assert context_response.status_code == 409
    assert context_response.json()["detail"] == "Execution timeout reached; human intervention required"
    assert task_response.status_code == 200
    assert task_response.json()["status"] == "blocked"
    assert task_response.json()["blocked_reason"] == "execution_timeout"
