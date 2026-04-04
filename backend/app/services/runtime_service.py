from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import (
    ActorType,
    AgentStatus,
    MemoryCandidateStatus,
    MemoryDirection,
    StepRunStatus,
    TaskRunStatus,
    TaskStatus,
)
from app.models.agent import Agent
from app.models.memory_record import MemoryRecord
from app.models.runtime import AuditEvent, StepRun, TaskRun
from app.models.task import Task, TaskDependency


ALLOWED_TASK_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.NEW: {TaskStatus.PLANNED, TaskStatus.READY, TaskStatus.CANCELLED},
    TaskStatus.PLANNED: {TaskStatus.READY, TaskStatus.CANCELLED},
    TaskStatus.READY: {TaskStatus.RUNNING, TaskStatus.BLOCKED, TaskStatus.CANCELLED},
    TaskStatus.RUNNING: {TaskStatus.BLOCKED, TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED},
    TaskStatus.BLOCKED: {TaskStatus.READY, TaskStatus.DONE, TaskStatus.CANCELLED},
    TaskStatus.FAILED: {TaskStatus.READY, TaskStatus.CANCELLED},
    TaskStatus.DONE: set(),
    TaskStatus.CANCELLED: set(),
}


class RuntimeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def get_task(self, task_id: uuid.UUID) -> Task:
        task = self.db.get(Task, task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        return task

    def log_event(
        self,
        *,
        task_id: uuid.UUID,
        event_type: str,
        actor_type: ActorType,
        summary: str,
        actor_id: str | None = None,
        reason: str | None = None,
        task_run_id: uuid.UUID | None = None,
        step_run_id: uuid.UUID | None = None,
        payload_json: dict | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            task_id=task_id,
            task_run_id=task_run_id,
            step_run_id=step_run_id,
            event_type=event_type,
            actor_type=actor_type,
            actor_id=actor_id,
            reason=reason,
            summary=summary,
            payload_json=payload_json or {},
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(event)
        self.db.flush()
        return event

    def transition_task(
        self,
        task: Task,
        *,
        to_status: TaskStatus,
        actor_type: ActorType,
        actor_id: str | None = None,
        reason: str | None = None,
        summary: str | None = None,
    ) -> Task:
        if task.status == to_status:
            return task
        allowed = ALLOWED_TASK_TRANSITIONS.get(task.status, set())
        if to_status not in allowed:
            raise ConflictError(f"Unsupported task transition: {task.status} -> {to_status}")
        from_status = task.status
        task.status = to_status
        self.log_event(
            task_id=task.id,
            event_type="task_status_changed",
            actor_type=actor_type,
            actor_id=actor_id,
            reason=reason,
            summary=summary or f"{from_status} -> {to_status}",
            payload_json={"from_status": from_status, "to_status": to_status},
        )
        return task

    def ensure_ready_if_unblocked(self, task: Task) -> Task:
        if task.status not in {TaskStatus.NEW, TaskStatus.PLANNED}:
            return task
        dependencies = list(
            self.db.scalars(
                select(TaskDependency).where(TaskDependency.task_id == task.id)
            ).all()
        )
        if not dependencies:
            self.transition_task(
                task,
                to_status=TaskStatus.READY,
                actor_type=ActorType.SYSTEM,
                reason="Task has no unmet dependencies",
            )
            return task
        dep_ids = [dependency.depends_on_task_id for dependency in dependencies]
        done_count = self.db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.id.in_(dep_ids))
            .where(Task.status == TaskStatus.DONE)
        )
        if done_count == len(dep_ids):
            self.transition_task(
                task,
                to_status=TaskStatus.READY,
                actor_type=ActorType.SYSTEM,
                reason="Task dependencies already satisfied",
            )
        return task

    def has_unresolved_dependencies(self, task_id: uuid.UUID) -> bool:
        dependencies = list(
            self.db.scalars(
                select(TaskDependency).where(TaskDependency.task_id == task_id)
            ).all()
        )
        if not dependencies:
            return False
        dep_ids = [dependency.depends_on_task_id for dependency in dependencies]
        done_count = self.db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.id.in_(dep_ids))
            .where(Task.status == TaskStatus.DONE)
        )
        return (done_count or 0) != len(dep_ids)

    def has_active_run(self, task_id: uuid.UUID) -> bool:
        return self.get_active_run(task_id) is not None

    def unblock_dependents(self, completed_task_id: uuid.UUID) -> list[Task]:
        dependents = list(
            self.db.scalars(
                select(Task)
                .join(TaskDependency, TaskDependency.task_id == Task.id)
                .where(TaskDependency.depends_on_task_id == completed_task_id)
            ).unique().all()
        )
        released: list[Task] = []
        for dependent in dependents:
            previous_status = dependent.status
            self.ensure_ready_if_unblocked(dependent)
            if previous_status != dependent.status and dependent.status == TaskStatus.READY:
                self.log_event(
                    task_id=dependent.id,
                    event_type="task_unblocked",
                    actor_type=ActorType.SYSTEM,
                    summary="Task dependencies resolved",
                    payload_json={"dependency_task_id": str(completed_task_id)},
                )
                released.append(dependent)
        return released

    def get_active_run(self, task_id: uuid.UUID) -> TaskRun | None:
        stmt = (
            select(TaskRun)
            .where(TaskRun.task_id == task_id)
            .where(TaskRun.finished_at.is_(None))
            .order_by(TaskRun.run_number.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def get_latest_run(self, task_id: uuid.UUID) -> TaskRun | None:
        stmt = (
            select(TaskRun)
            .where(TaskRun.task_id == task_id)
            .order_by(TaskRun.run_number.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def get_open_step(self, task_run_id: uuid.UUID) -> StepRun | None:
        stmt = (
            select(StepRun)
            .where(StepRun.task_run_id == task_run_id)
            .where(StepRun.finished_at.is_(None))
            .order_by(StepRun.step_order.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def start_run(self, task: Task, *, actor_id: str | None = None) -> TaskRun:
        existing = self.get_active_run(task.id)
        if existing is not None:
            return existing
        last_number = self.db.scalar(
            select(func.max(TaskRun.run_number)).where(TaskRun.task_id == task.id)
        )
        task_run = TaskRun(
            task_id=task.id,
            run_number=(last_number or 0) + 1,
            status=TaskRunStatus.RUNNING,
            agent_id=self._coerce_agent_uuid(actor_id),
            started_by=actor_id,
            started_at=datetime.now(timezone.utc),
            input_payload={},
        )
        self.db.add(task_run)
        self.db.flush()
        self.log_event(
            task_id=task.id,
            task_run_id=task_run.id,
            event_type="run_started",
            actor_type=ActorType.AGENT if actor_id else ActorType.SYSTEM,
            actor_id=actor_id,
            summary=f"Run {task_run.run_number} started",
        )
        return task_run

    def ensure_active_run(self, task: Task, *, agent_id: str | None = None) -> tuple[TaskRun, StepRun]:
        self.enforce_timeout_policy(task)
        task_run = self.start_run(task, actor_id=agent_id)
        step = self.get_open_step(task_run.id)
        if step is None:
            last_order = self.db.scalar(
                select(func.max(StepRun.step_order)).where(StepRun.task_run_id == task_run.id)
            )
            if (last_order or 0) >= self.settings.execution_max_steps_per_run:
                raise ConflictError("Max step count reached for task run")
            now = datetime.now(timezone.utc)
            step = StepRun(
                task_id=task.id,
                task_run_id=task_run.id,
                step_order=(last_order or 0) + 1,
                step_type="executor",
                input_summary=task.description[:240],
                tool_names=[],
                status=StepRunStatus.RUNNING,
                output_summary=None,
                artifact_ids=[],
                started_at=now,
                finished_at=None,
                retry_count=task.retry_count,
                error_code=None,
                error_message=None,
                requires_human=False,
                suggested_next_action=None,
                result_payload={},
            )
            self.db.add(step)
            self.db.flush()
            self.log_event(
                task_id=task.id,
                task_run_id=task_run.id,
                step_run_id=step.id,
                event_type="step_started",
                actor_type=ActorType.AGENT if agent_id else ActorType.SYSTEM,
                actor_id=agent_id,
                summary=f"Step {step.step_order} started",
            )
        return task_run, step

    def finish_run(
        self,
        task_run: TaskRun,
        *,
        status: TaskRunStatus,
        final_outcome: str,
        actor_type: ActorType,
        actor_id: str | None = None,
        reason: str | None = None,
    ) -> TaskRun:
        task_run.status = status
        task_run.final_outcome = final_outcome
        task_run.finished_at = datetime.now(timezone.utc)
        task_run.finished_by = actor_id
        task_run.finish_reason = reason
        task_run.exit_summary = final_outcome
        if status == TaskRunStatus.FAILED:
            task_run.error_summary = final_outcome
        if task_run.agent is not None:
            task_run.agent.status = AgentStatus.ONLINE
            task_run.agent.last_seen_at = datetime.now(timezone.utc)
        self.log_event(
            task_id=task_run.task_id,
            task_run_id=task_run.id,
            event_type="run_finished",
            actor_type=actor_type,
            actor_id=actor_id,
            reason=reason,
            summary=f"Run {task_run.run_number} finished as {status}",
            payload_json={"final_outcome": final_outcome},
        )
        return task_run

    def finalize_step_and_run(
        self,
        task: Task,
        *,
        task_run: TaskRun,
        step_run: StepRun,
        actor_type: ActorType,
        actor_id: str | None,
        reason: str | None,
        step_status: StepRunStatus,
        run_status: TaskRunStatus,
        summary: str,
        result_payload: dict,
    ) -> tuple[StepRun, TaskRun]:
        now = datetime.now(timezone.utc)
        step_run.status = step_status
        step_run.output_summary = summary
        step_run.finished_at = now
        step_run.error_code = result_payload.get("error_code")
        step_run.error_message = result_payload.get("error_message")
        step_run.requires_human = bool(result_payload.get("requires_human"))
        step_run.suggested_next_action = result_payload.get("suggested_next_action")
        step_run.result_payload = result_payload
        task_run.input_payload = result_payload.get("input_payload", task_run.input_payload)
        self.log_event(
            task_id=task.id,
            task_run_id=task_run.id,
            step_run_id=step_run.id,
            event_type="step_finished",
            actor_type=actor_type,
            actor_id=actor_id,
            reason=reason,
            summary=summary,
            payload_json=result_payload,
        )
        self.finish_run(
            task_run,
            status=run_status,
            final_outcome=summary,
            actor_type=actor_type,
            actor_id=actor_id,
            reason=reason,
        )
        self.refresh_run_trace(task_run.id)
        return step_run, task_run

    def list_runs(self, task_id: uuid.UUID) -> list[TaskRun]:
        self.get_task(task_id)
        stmt = (
            select(TaskRun)
            .where(TaskRun.task_id == task_id)
            .order_by(TaskRun.run_number.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_audit_events(self, task_id: uuid.UUID) -> list[AuditEvent]:
        self.get_task(task_id)
        stmt = (
            select(AuditEvent)
            .where(AuditEvent.task_id == task_id)
            .order_by(AuditEvent.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def record_memory(
        self,
        *,
        task: Task,
        direction: MemoryDirection,
        item_type: str,
        statement: str,
        task_run_id: uuid.UUID | None = None,
        step_run_id: uuid.UUID | None = None,
        external_id: str | None = None,
        confidence: str | None = None,
        provenance: str | None = None,
        source_ids: list[str] | None = None,
        artifact_refs: list[str] | None = None,
        candidate_status: MemoryCandidateStatus | None = None,
        evidence_ref: str | None = None,
        payload_json: dict | None = None,
        actor_type: ActorType = ActorType.SYSTEM,
        actor_id: str | None = None,
    ) -> MemoryRecord:
        record = MemoryRecord(
            task_id=task.id,
            task_run_id=task_run_id,
            step_run_id=step_run_id,
            direction=direction,
            external_id=external_id,
            item_type=item_type,
            statement=statement,
            confidence=confidence,
            provenance=provenance,
            source_ids=source_ids or [],
            artifact_refs=artifact_refs or [],
            candidate_status=candidate_status,
            evidence_ref=evidence_ref,
            payload_json=payload_json or {},
        )
        self.db.add(record)
        self.db.flush()
        self.log_event(
            task_id=task.id,
            task_run_id=task_run_id,
            step_run_id=step_run_id,
            event_type="memory_retrieved" if direction == MemoryDirection.RETRIEVED else "memory_proposed",
            actor_type=actor_type,
            actor_id=actor_id,
            summary=statement,
            payload_json={
                "memory_record_id": str(record.id),
                "item_type": item_type,
                "candidate_status": candidate_status,
            },
        )
        if task_run_id is not None:
            self.refresh_run_trace(task_run_id)
        return record

    def list_memory_records(
        self,
        task_id: uuid.UUID,
        *,
        direction: MemoryDirection | None = None,
    ) -> list[MemoryRecord]:
        self.get_task(task_id)
        stmt = (
            select(MemoryRecord)
            .where(MemoryRecord.task_id == task_id)
            .order_by(MemoryRecord.created_at.asc())
        )
        if direction is not None:
            stmt = stmt.where(MemoryRecord.direction == direction)
        return list(self.db.scalars(stmt).all())

    def pause_task(self, task_id: uuid.UUID, *, actor_id: str | None, reason: str) -> Task:
        task = self.get_task(task_id)
        if task.status not in {TaskStatus.READY, TaskStatus.RUNNING}:
            raise ConflictError("Only ready or running tasks can be paused")
        task.blocked_reason = reason
        self.transition_task(
            task,
            to_status=TaskStatus.BLOCKED,
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Task paused",
        )
        task_run = self.get_active_run(task.id)
        if task_run is not None:
            task_run.status = TaskRunStatus.FAILED
            task_run.finish_reason = reason
        self.log_event(
            task_id=task.id,
            task_run_id=task_run.id if task_run else None,
            event_type="task_paused",
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Task paused by operator",
        )
        return task

    def resume_task(self, task_id: uuid.UUID, *, actor_id: str | None, reason: str | None) -> Task:
        task = self.get_task(task_id)
        self.enforce_timeout_policy(task)
        if task.status not in {TaskStatus.BLOCKED, TaskStatus.FAILED}:
            raise ConflictError("Only blocked or failed tasks can be resumed")
        task.blocked_reason = None
        self.transition_task(
            task,
            to_status=TaskStatus.READY,
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason or "task resumed",
            summary="Task resumed",
        )
        self.log_event(
            task_id=task.id,
            event_type="task_resumed",
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Task resumed by operator",
        )
        return task

    def replan_task(self, task_id: uuid.UUID, *, actor_id: str | None, reason: str) -> Task:
        task = self.get_task(task_id)
        self.enforce_timeout_policy(task)
        if task.status not in {TaskStatus.READY, TaskStatus.RUNNING, TaskStatus.BLOCKED}:
            raise ConflictError("Only active tasks can be replanned")
        task_run = self.get_active_run(task.id)
        if task_run is not None and task_run.replan_count >= self.settings.execution_max_replans_per_task:
            raise ConflictError("Max replans reached for task")
        if task.status == TaskStatus.RUNNING:
            self.transition_task(
                task,
                to_status=TaskStatus.BLOCKED,
                actor_type=ActorType.HUMAN,
                actor_id=actor_id,
                reason=reason,
                summary="Task moved to blocked for replanning",
            )
        if task_run is not None:
            task_run.replan_count += 1
        self.log_event(
            task_id=task.id,
            task_run_id=task_run.id if task_run else None,
            event_type="replan_triggered",
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Task replan requested",
            payload_json={"replan_count": task_run.replan_count if task_run else 0},
        )
        return task

    def enforce_timeout_policy(self, task: Task) -> None:
        task_run = self.get_active_run(task.id)
        if task_run is None:
            return
        step_run = self.get_open_step(task_run.id)
        now = datetime.now(timezone.utc)
        run_timed_out = (now - task_run.started_at).total_seconds() > self.settings.execution_timeout_seconds
        step_timed_out = (
            step_run is not None
            and (now - step_run.started_at).total_seconds() > self.settings.execution_timeout_seconds
        )
        if not run_timed_out and not step_timed_out:
            return
        if task.status == TaskStatus.RUNNING:
            task.status = TaskStatus.BLOCKED
        task.blocked_reason = "execution_timeout"
        task.lease_until = None
        task_run.status = TaskRunStatus.FAILED
        task_run.finish_reason = "execution_timeout"
        if step_run is not None:
            step_run.status = StepRunStatus.FAILED
            step_run.requires_human = True
            step_run.suggested_next_action = "request_human_review"
            step_run.error_code = "execution_timeout"
            step_run.error_message = "Execution timeout reached"
        self.log_event(
            task_id=task.id,
            task_run_id=task_run.id,
            step_run_id=step_run.id if step_run else None,
            event_type="guardrail_triggered",
            actor_type=ActorType.SYSTEM,
            reason="execution_timeout",
            summary="Execution timeout reached",
            payload_json={
                "run_timed_out": run_timed_out,
                "step_timed_out": step_timed_out,
            },
        )
        self.db.commit()
        raise ConflictError("Execution timeout reached; human intervention required")

    def stop_task(self, task_id: uuid.UUID, *, actor_id: str | None, reason: str) -> Task:
        task = self.get_task(task_id)
        self.transition_task(
            task,
            to_status=TaskStatus.CANCELLED,
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Task stopped by operator",
        )
        task.lease_until = None
        task_run = self.get_active_run(task.id)
        if task_run is not None:
            self.finish_run(
                task_run,
                status=TaskRunStatus.CANCELLED,
                final_outcome=reason,
                actor_type=ActorType.HUMAN,
                actor_id=actor_id,
                reason=reason,
            )
        self.log_event(
            task_id=task.id,
            task_run_id=task_run.id if task_run else None,
            event_type="human_override",
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Task stopped by operator",
        )
        return task

    def list_run_events(self, task_run_id: uuid.UUID) -> list[AuditEvent]:
        stmt = (
            select(AuditEvent)
            .where(AuditEvent.task_run_id == task_run_id)
            .order_by(AuditEvent.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def refresh_run_trace(self, task_run_id: uuid.UUID) -> None:
        task_run = self.db.get(TaskRun, task_run_id)
        if task_run is None:
            return
        retrieved_ids = [
            str(record_id)
            for record_id in self.db.scalars(
                select(MemoryRecord.id).where(
                    MemoryRecord.task_run_id == task_run_id,
                    MemoryRecord.direction == MemoryDirection.RETRIEVED,
                )
            ).all()
        ]
        proposed_ids = [
            str(record_id)
            for record_id in self.db.scalars(
                select(MemoryRecord.id).where(
                    MemoryRecord.task_run_id == task_run_id,
                    MemoryRecord.direction == MemoryDirection.PROPOSED,
                )
            ).all()
        ]
        artifact_ids: set[str] = set()
        for step in task_run.steps:
            artifact_ids.update(step.artifact_ids)
        task_run.trace_summary = {
            "retrieved_memory_ids": retrieved_ids,
            "proposed_memory_ids": proposed_ids,
            "artifact_ids": sorted(artifact_ids),
            "final_outcome": task_run.final_outcome,
        }

    def _coerce_agent_uuid(self, value: str | None) -> uuid.UUID | None:
        if not value:
            return None
        try:
            candidate = uuid.UUID(value)
        except ValueError:
            return None
        return candidate if self.db.get(Agent, candidate) is not None else None
