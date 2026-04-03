import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.core.messages import msg
from app.models.agent import Agent
from app.models.artifact import Artifact
from app.models.enums import (
    ActorType,
    AgentStatus,
    ArtifactType,
    LogSource,
    MemoryDirection,
    StepRunStatus,
    TaskRunStatus,
    TaskStatus,
)
from app.models.execution_log import ExecutionLog
from app.models.runtime import AuditEvent, StepRun, TaskRun
from app.models.task import Task, TaskDependency
from app.repositories.task_repository import TaskRepository
from app.schemas.artifact import ArtifactCreate
from app.schemas.execution import (
    AuditEventListResponse,
    AuditEventResponse,
    MemoryStatusRefreshResponse,
    PlanSnapshotResponse,
    StepRunSummary,
    TaskBlockRequest,
    TaskCompleteRequest,
    TaskContextGoal,
    TaskContextResponse,
    TaskContextTask,
    TaskFailRequest,
    TaskFinalizeResponse,
    TaskRunListResponse,
    TaskRunResponse,
    TaskRunSummary,
)
from app.schemas.log import LogCreate
from app.services.artifact_service import ArtifactService
from app.services.runtime_service import RuntimeService
from app.services.memory_service import MemoryReadCheckpoint, MemoryService


class ExecutionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tasks = TaskRepository(db)
        self.runtime = RuntimeService(db)
        self.memory = MemoryService(db)
        self.settings = get_settings()

    def lease_next_task(
        self,
        agent_id: str,
        goal_id: uuid.UUID | None = None,
    ) -> tuple[Task | None, datetime | None]:
        task = self.tasks.next_available_task(goal_id=goal_id)
        if task is None:
            return None, None
        lease_until = datetime.now(timezone.utc) + timedelta(
            seconds=self.settings.lease_duration_seconds
        )
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.RUNNING,
            actor_type=ActorType.AGENT,
            actor_id=agent_id,
            reason="task leased",
            summary="Task leased to executor",
        )
        task.assigned_agent_id = self._coerce_agent_uuid(agent_id)
        task.lease_until = lease_until
        task.started_at = task.started_at or datetime.now(timezone.utc)
        self.runtime.ensure_active_run(task, agent_id=agent_id)
        self.db.commit()
        self.db.refresh(task)
        return task, lease_until

    def get_task_context(self, task_id: uuid.UUID, *, language: str = "en") -> TaskContextResponse:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        self.runtime.enforce_timeout_policy(task)
        goal = task.goal
        dep_rows = self.db.query(TaskDependency).filter(TaskDependency.task_id == task.id).all()
        dependencies: list[dict[str, str | uuid.UUID]] = []
        for dep in dep_rows:
            dep_task = self.tasks.get(dep.depends_on_task_id)
            if dep_task is not None:
                dependencies.append(
                    {
                        "task_id": dep_task.id,
                        "summary": dep_task.result_summary or dep_task.title,
                    }
                )
        artifacts = [
            {
                "id": artifact.id,
                "type": artifact.artifact_type,
                "summary": artifact.summary or artifact.name,
            }
            for artifact in self.tasks.artifacts_for_task(task_id, limit=10)
        ]
        recent_logs_summary = [
            f"{log.level}: {log.message}"
            for log in self.tasks.logs_for_task(task_id, limit=20)
        ]
        latest_run = self.runtime.list_runs(task_id)
        current_run = latest_run[0] if latest_run else None
        latest_step = current_run.steps[-1] if current_run and current_run.steps else None
        if self.settings.memory_mcp_enabled:
            self.memory.refresh_candidate_statuses(
                task=task,
                task_run=current_run,
            )
        memory_used = self.runtime.list_memory_records(task_id, direction=MemoryDirection.RETRIEVED)
        memory_proposed = self.runtime.list_memory_records(
            task_id,
            direction=MemoryDirection.PROPOSED,
        )
        return TaskContextResponse(
            goal=TaskContextGoal(
                id=goal.id,
                title=goal.title,
                summary=goal.description[:240],
            ),
            task=TaskContextTask(
                id=task.id,
                title=task.title,
                description=task.description,
            ),
            dependencies=dependencies,
            artifacts=artifacts,
            recent_logs_summary=recent_logs_summary,
            constraints=[
                msg(language, "constraint.destructive"),
                msg(language, "constraint.history"),
            ],
            approval={
                "needs_approval": task.needs_approval,
                "status": task.approval_status,
            },
            plans=PlanSnapshotResponse(
                original_plan=task.original_plan,
                current_plan=task.current_plan,
                history=list((task.context_snapshot or {}).get("plan_history", [])),
                diff=self._build_plan_diff(task.original_plan, task.current_plan),
            ),
            memory_used=memory_used,
            memory_proposed=memory_proposed,
            current_run=TaskRunSummary.model_validate(current_run) if current_run else None,
            latest_step=StepRunSummary.model_validate(latest_step) if latest_step else None,
        )

    def list_runs(self, task_id: uuid.UUID) -> TaskRunListResponse:
        runs = self.runtime.list_runs(task_id)
        return TaskRunListResponse(items=[TaskRunResponse.model_validate(item) for item in runs])

    def get_run(self, run_id: uuid.UUID) -> TaskRunResponse:
        run = self.db.get(TaskRun, run_id)
        if run is None:
            raise NotFoundError(f"Run {run_id} not found")
        return TaskRunResponse.model_validate(run)

    def list_run_events(self, run_id: uuid.UUID) -> AuditEventListResponse:
        run = self.db.get(TaskRun, run_id)
        if run is None:
            raise NotFoundError(f"Run {run_id} not found")
        events = self.runtime.list_run_events(run_id)
        return AuditEventListResponse(items=[AuditEventResponse.model_validate(item) for item in events])

    def list_audit_events(self, task_id: uuid.UUID) -> AuditEventListResponse:
        events = self.runtime.list_audit_events(task_id)
        return AuditEventListResponse(
            items=[AuditEventResponse.model_validate(item) for item in events]
        )

    def append_log(self, task_id: uuid.UUID, payload: LogCreate) -> ExecutionLog:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        log = ExecutionLog(
            task_id=task_id,
            level=payload.level,
            message=payload.message,
            source=payload.source or LogSource.SYSTEM,
            metadata_json=payload.metadata_json,
        )
        self.db.add(log)
        task_run = self.runtime.get_active_run(task.id)
        step_run = self.runtime.get_open_step(task_run.id) if task_run else None
        self.runtime.log_event(
            task_id=task.id,
            event_type="log_recorded",
            actor_type=ActorType.SYSTEM,
            reason="execution log recorded",
            summary=payload.message,
            payload_json={
                "level": str(payload.level),
                "source": str(payload.source or LogSource.SYSTEM),
            },
            task_run_id=task_run.id if task_run else None,
            step_run_id=step_run.id if step_run else None,
        )
        self.db.commit()
        self.db.refresh(log)
        return log

    def attach_artifact(self, task_id: uuid.UUID, payload: ArtifactCreate) -> Artifact:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        artifact = Artifact(task_id=task_id, **payload.model_dump())
        self.db.add(artifact)
        self.db.flush()
        task_run = self.runtime.get_active_run(task.id)
        step_run = self.runtime.get_open_step(task_run.id) if task_run else None
        if task_run is not None:
            artifact.run_id = task_run.id
        if step_run is not None and str(artifact.id) not in step_run.artifact_ids:
            step_run.artifact_ids = [*step_run.artifact_ids, str(artifact.id)]
            self.runtime.refresh_run_trace(task_run.id)
        self.runtime.log_event(
            task_id=task.id,
            event_type="artifact_created",
            actor_type=ActorType.SYSTEM,
            reason="artifact attached",
            summary=artifact.summary or artifact.name,
            payload_json={
                "artifact_id": str(artifact.id),
                "artifact_type": artifact.artifact_type.value,
            },
            task_run_id=task_run.id if task_run else None,
            step_run_id=step_run.id if step_run else None,
        )
        self.db.commit()
        self.db.refresh(artifact)
        return artifact

    def execute_run(self, run_id: uuid.UUID) -> TaskRunResponse:
        run = self.db.get(TaskRun, run_id)
        if run is None:
            raise NotFoundError(f"Run {run_id} not found")
        if run.status != TaskRunStatus.PENDING:
            raise ConflictError(f"Run {run_id} is not pending")
        task = self.tasks.get(run.task_id)
        if task is None:
            raise NotFoundError(f"Task {run.task_id} not found")

        run.status = TaskRunStatus.RUNNING
        self.runtime.log_event(
            task_id=task.id,
            task_run_id=run.id,
            event_type="run_started",
            actor_type=ActorType.SYSTEM,
            summary=f"Run {run.run_number} started",
        )
        step = StepRun(
            task_id=task.id,
            task_run_id=run.id,
            step_order=1,
            step_type="execute",
            input_summary=task.description[:240],
            tool_names=["v0.2.executor"],
            status=StepRunStatus.RUNNING,
            artifact_ids=[],
            started_at=datetime.now(timezone.utc),
            retry_count=task.retry_count,
            requires_human=False,
            result_payload={},
        )
        self.db.add(step)
        self.db.flush()

        try:
            result = self._do_execute(task, run)
            artifact_ids = result["artifact_ids"]
            self.runtime.finalize_step_and_run(
                task,
                task_run=run,
                step_run=step,
                actor_type=ActorType.SYSTEM,
                actor_id=str(run.agent_id) if run.agent_id else None,
                reason="run executed",
                step_status=StepRunStatus.SUCCEEDED,
                run_status=TaskRunStatus.SUCCEEDED,
                summary=result["summary"],
                result_payload={
                    "status": "success",
                    "summary": result["summary"],
                    "artifact_ids": artifact_ids,
                    "artifacts": artifact_ids,
                    "logs": [],
                },
            )
            task.result_summary = result["summary"]
            task.execution_summary = result["summary"]
            if task.needs_approval:
                task.blocked_reason = "Awaiting human review"
                self.runtime.transition_task(
                    task,
                    to_status=TaskStatus.BLOCKED,
                    actor_type=ActorType.SYSTEM,
                    reason="Awaiting human review",
                    summary=result["summary"],
                )
            else:
                self.runtime.transition_task(
                    task,
                    to_status=TaskStatus.DONE,
                    actor_type=ActorType.SYSTEM,
                    reason="run executed",
                    summary=result["summary"],
                )
                self.runtime.unblock_dependents(task.id)
            if run.agent is not None:
                run.agent.status = AgentStatus.ONLINE
                run.agent.last_seen_at = datetime.now(timezone.utc)
        except Exception as exc:
            self.runtime.finalize_step_and_run(
                task,
                task_run=run,
                step_run=step,
                actor_type=ActorType.SYSTEM,
                actor_id=str(run.agent_id) if run.agent_id else None,
                reason="run failed",
                step_status=StepRunStatus.FAILED,
                run_status=TaskRunStatus.FAILED,
                summary=str(exc),
                result_payload={
                    "status": "failed",
                    "summary": str(exc),
                    "error_message": str(exc),
                    "error_code": "execution_failed",
                    "logs": [],
                    "artifacts": [],
                },
            )
            task.result_summary = str(exc)
            self.runtime.transition_task(
                task,
                to_status=TaskStatus.FAILED,
                actor_type=ActorType.SYSTEM,
                reason="run failed",
                summary=str(exc),
            )
            if run.agent is not None:
                run.agent.status = AgentStatus.ONLINE
                run.agent.last_seen_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(run)
        return TaskRunResponse.model_validate(run)

    def complete_task(self, task_id: uuid.UUID, payload: TaskCompleteRequest) -> TaskFinalizeResponse:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        if task.status != TaskStatus.RUNNING:
            raise ConflictError("Only running tasks can be completed")

        runtime_actor_id = self._task_actor_id(task)
        task_run, step_run = self.runtime.ensure_active_run(task, agent_id=runtime_actor_id)
        task.result_summary = payload.summary
        task.execution_summary = payload.summary
        task.lease_until = None
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.DONE,
            actor_type=ActorType.AGENT,
            actor_id=runtime_actor_id,
            reason="task completed",
            summary=payload.summary,
        )

        created_tasks: list[Task] = []
        artifact_ids: list[str] = []
        for artifact_payload in payload.artifacts:
            artifact = Artifact(task_id=task_id, **artifact_payload.model_dump())
            artifact.run_id = task_run.id
            self.db.add(artifact)
            self.db.flush()
            artifact_ids.append(str(artifact.id))
            if str(artifact.id) not in step_run.artifact_ids:
                step_run.artifact_ids = [*step_run.artifact_ids, str(artifact.id)]
        for new_task in payload.new_tasks:
            status = TaskStatus.READY if not new_task.depends_on else TaskStatus.PLANNED
            created = Task(
                goal_id=task.goal_id,
                project_id=task.project_id,
                parent_task_id=task.id,
                title=new_task.title,
                description=new_task.description,
                priority=new_task.priority,
                task_type=new_task.task_type,
                risk_level=new_task.risk_level,
                acceptance_criteria=new_task.acceptance_criteria,
                metadata_json={**new_task.metadata_json, "created_via": "agent"},
                status=status,
            )
            self.db.add(created)
            self.db.flush()
            self.runtime.log_event(
                task_id=created.id,
                event_type="task_created",
                actor_type=ActorType.AGENT,
                actor_id=runtime_actor_id,
                summary=f"Generated subtask: {created.title}",
                payload_json={"status": status.value, "parent_task_id": str(task.id)},
            )
            for dep_id in new_task.depends_on:
                self.db.add(TaskDependency(task_id=created.id, depends_on_task_id=dep_id))
            created_tasks.append(created)

        self.runtime.finalize_step_and_run(
            task,
            task_run=task_run,
            step_run=step_run,
            actor_type=ActorType.AGENT,
            actor_id=runtime_actor_id,
            reason="task completed",
            step_status=StepRunStatus.SUCCEEDED,
            run_status=TaskRunStatus.SUCCEEDED,
            summary=payload.summary,
            result_payload={
                "status": "success",
                "summary": payload.summary,
                "artifacts": artifact_ids,
                "artifact_ids": artifact_ids,
                "logs": [],
                "error_code": None,
                "error_message": None,
                "requires_human": False,
                "suggested_next_action": "continue_queue",
            },
        )
        self.memory.propose_completion_summary(
            task=task,
            task_run=task_run,
            step_run=step_run,
            artifact_refs=artifact_ids,
        )
        self.runtime.refresh_run_trace(task_run.id)
        self.db.commit()
        self.db.refresh(task)
        for created in created_tasks:
            self.db.refresh(created)
        return TaskFinalizeResponse(task=task, created_tasks=created_tasks)

    def fail_task(self, task_id: uuid.UUID, payload: TaskFailRequest) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        runtime_actor_id = self._task_actor_id(task)
        task_run, step_run = self.runtime.ensure_active_run(task, agent_id=runtime_actor_id)
        task.result_summary = payload.summary
        task.lease_until = None
        needs_human = task.retry_count >= self.settings.execution_repeated_failure_threshold
        next_status = TaskStatus.BLOCKED if needs_human else TaskStatus.FAILED
        next_action = "request_human_review" if needs_human else "retry_task"
        failure_reason = "repeated failure escalation" if needs_human else "task failed"
        self.runtime.transition_task(
            task,
            to_status=next_status,
            actor_type=ActorType.AGENT,
            actor_id=runtime_actor_id,
            reason=failure_reason,
            summary=payload.summary,
        )
        if needs_human:
            task.blocked_reason = "repeated_failure"
        self.runtime.finalize_step_and_run(
            task,
            task_run=task_run,
            step_run=step_run,
            actor_type=ActorType.AGENT,
            actor_id=runtime_actor_id,
            reason=failure_reason,
            step_status=StepRunStatus.FAILED,
            run_status=TaskRunStatus.FAILED,
            summary=payload.summary,
            result_payload={
                "status": "failed",
                "summary": payload.summary,
                "artifacts": [],
                "logs": [],
                "error_code": "repeated_failure" if needs_human else "task_failed",
                "error_message": payload.summary,
                "requires_human": needs_human,
                "suggested_next_action": next_action,
            },
        )
        self.memory.propose_failure_summary(
            task=task,
            task_run=task_run,
            step_run=step_run,
        )
        self.runtime.refresh_run_trace(task_run.id)
        self.db.commit()
        self.db.refresh(task)
        return task

    def refresh_memory_context(
        self,
        task_id: uuid.UUID,
        *,
        actor_id: str | None,
        reason: str,
        artifact_refs: list[str] | None = None,
        subtask_context: str | None = None,
    ) -> list:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        task_run = self.runtime.get_active_run(task.id) or self.runtime.get_latest_run(task.id)
        step_run = self.runtime.get_open_step(task_run.id) if task_run else None
        records = self.memory.retrieve_for_checkpoint(
            task=task,
            task_run=task_run,
            step_run=step_run,
            checkpoint=MemoryReadCheckpoint.EXPLICIT_HUMAN_REQUEST,
            actor_id=actor_id,
            artifact_refs=artifact_refs,
            subtask_context=subtask_context,
        )
        self.runtime.log_event(
            task_id=task.id,
            task_run_id=task_run.id if task_run else None,
            step_run_id=step_run.id if step_run else None,
            event_type="memory_refresh_requested",
            actor_type=ActorType.HUMAN,
            actor_id=actor_id,
            reason=reason,
            summary="Memory context refreshed",
            payload_json={
                "artifact_refs": artifact_refs or [],
                "retrieved_count": len(records),
            },
        )
        self.db.commit()
        return records

    def refresh_memory_candidate_statuses(
        self,
        task_id: uuid.UUID,
        *,
        actor_id: str | None,
    ) -> MemoryStatusRefreshResponse:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        task_run = self.runtime.get_active_run(task.id) or self.runtime.get_latest_run(task.id)
        records = self.memory.refresh_candidate_statuses(
            task=task,
            task_run=task_run,
            actor_id=actor_id,
        )
        self.runtime.refresh_run_trace(task_run.id) if task_run else None
        self.db.commit()
        return MemoryStatusRefreshResponse(items=records)

    def _build_plan_diff(self, original_plan: dict | None, current_plan: dict | None) -> dict:
        original_steps = self._plan_steps(original_plan)
        current_steps = self._plan_steps(current_plan)
        original_set = set(original_steps)
        current_set = set(current_steps)
        return {
            "added_steps": [step for step in current_steps if step not in original_set],
            "removed_steps": [step for step in original_steps if step not in current_set],
        }

    def _plan_steps(self, plan: dict | None) -> list[str]:
        if not isinstance(plan, dict):
            return []
        steps = plan.get("steps")
        if isinstance(steps, list):
            return [str(step) for step in steps]
        return []

    def resume_task(self, task_id: uuid.UUID, *, actor_id: str | None, reason: str) -> Task:
        task = self.runtime.resume_task(task_id, actor_id=actor_id, reason=reason)
        task_run = self.runtime.get_active_run(task.id) or self.runtime.get_latest_run(task.id)
        step_run = self.runtime.get_open_step(task_run.id) if task_run else None
        self.memory.retrieve_for_checkpoint(
            task=task,
            task_run=task_run,
            step_run=step_run,
            checkpoint=MemoryReadCheckpoint.BEFORE_RESUME,
            actor_id=actor_id,
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def replan_task(self, task_id: uuid.UUID, *, actor_id: str | None, reason: str) -> Task:
        task = self.runtime.replan_task(task_id, actor_id=actor_id, reason=reason)
        task_run = self.runtime.get_active_run(task.id) or self.runtime.get_latest_run(task.id)
        step_run = self.runtime.get_open_step(task_run.id) if task_run else None
        self.memory.retrieve_for_checkpoint(
            task=task,
            task_run=task_run,
            step_run=step_run,
            checkpoint=MemoryReadCheckpoint.BEFORE_REPLAN,
            actor_id=actor_id,
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def block_task(self, task_id: uuid.UUID, payload: TaskBlockRequest) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        runtime_actor_id = self._task_actor_id(task)
        task_run, step_run = self.runtime.ensure_active_run(task, agent_id=runtime_actor_id)
        task.blocked_reason = payload.reason
        task.lease_until = None
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.BLOCKED,
            actor_type=ActorType.AGENT,
            actor_id=runtime_actor_id,
            reason=payload.reason,
            summary=payload.reason,
        )
        self.runtime.finalize_step_and_run(
            task,
            task_run=task_run,
            step_run=step_run,
            actor_type=ActorType.AGENT,
            actor_id=runtime_actor_id,
            reason=payload.reason,
            step_status=StepRunStatus.FAILED,
            run_status=TaskRunStatus.FAILED,
            summary=payload.reason,
            result_payload={
                "status": "failed",
                "summary": payload.reason,
                "artifacts": [],
                "logs": [],
                "error_code": "task_blocked",
                "error_message": payload.reason,
                "requires_human": True,
                "suggested_next_action": "resume_task",
            },
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def _coerce_agent_uuid(self, value: str | None) -> uuid.UUID | None:
        if not value:
            return None
        try:
            candidate = uuid.UUID(value)
        except ValueError:
            return None
        return candidate if self.db.get(Agent, candidate) is not None else None

    def _do_execute(self, task: Task, run: TaskRun) -> dict[str, object]:
        artifact = ArtifactService(self.db).store_artifact(
            run_id=run.id,
            task_id=task.id,
            artifact_type=ArtifactType.REPORT_MARKDOWN,
            name="execution-report.md",
            content=f"# {task.title}\n\nExecuted successfully.\n",
            mime_type="text/markdown",
            summary=f"Execution report for {task.title}",
        )
        return {"summary": "Task executed successfully", "artifact_ids": [str(artifact.id)]}

    def _task_actor_id(self, task: Task) -> str | None:
        return str(task.assigned_agent_id) if task.assigned_agent_id else None
