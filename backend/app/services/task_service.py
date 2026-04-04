import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.enums import (
    ActorType,
    MemoryCandidateStatus,
    MemoryDirection,
    TaskStatus,
)
from app.models.goal import Goal
from app.models.task import Task, TaskDependency
from app.repositories.task_repository import TaskRepository
from app.schemas.task import (
    SubtaskCreate,
    TaskPlanSnapshotUpdate,
    TaskResponse,
    TaskReviewUpdate,
    TaskUpdate,
    TopLevelTaskCreate,
)
from app.services.runtime_service import ALLOWED_TASK_TRANSITIONS, RuntimeService


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tasks = TaskRepository(db)
        self.runtime = RuntimeService(db)

    def list_tasks(
        self,
        *,
        goal_id: uuid.UUID | None,
        project_id: uuid.UUID | None = None,
        agent_id: uuid.UUID | None = None,
        status: str | None,
        parent_task_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> tuple[list[TaskResponse], int]:
        items, total = self.tasks.list(
            goal_id=goal_id,
            project_id=project_id,
            agent_id=agent_id,
            status=status,
            parent_task_id=parent_task_id,
            limit=limit,
            offset=offset,
        )
        for task in items:
            self._apply_runtime_guardrails(task)
            self._decorate_operational_metadata(task)
        return [TaskResponse.model_validate(task) for task in items], total

    def _get_task_model(self, task_id: uuid.UUID) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        self._apply_runtime_guardrails(task)
        self._decorate_operational_metadata(task)
        return task

    def get_task(self, task_id: uuid.UUID) -> TaskResponse:
        task = self._get_task_model(task_id)
        return TaskResponse.model_validate(task)

    def create_task(self, payload: TopLevelTaskCreate) -> TaskResponse:
        status = TaskStatus.READY if not payload.depends_on else TaskStatus.PLANNED
        goal = self.db.get(Goal, payload.goal_id)
        if goal is None:
            raise NotFoundError(f"Goal {payload.goal_id} not found")
        task = Task(
            goal_id=payload.goal_id,
            project_id=goal.project_id,
            parent_task_id=payload.parent_task_id,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            task_type=payload.task_type,
            risk_level=payload.risk_level,
            acceptance_criteria=payload.acceptance_criteria,
            metadata_json=payload.metadata_json,
            status=status,
        )
        self.tasks.create(task)
        for dep_id in payload.depends_on:
            self.tasks.add_dependency(
                TaskDependency(task_id=task.id, depends_on_task_id=dep_id)
            )
        self.runtime.ensure_ready_if_unblocked(task)
        self.runtime.log_event(
            task_id=task.id,
            event_type="task_created",
            actor_type=ActorType.HUMAN,
            summary=f"Task created: {task.title}",
            payload_json={"status": task.status.value, "priority": task.priority},
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def _apply_runtime_guardrails(self, task: Task) -> None:
        try:
            self.runtime.enforce_timeout_policy(task)
        except ConflictError as error:
            if error.message != "Execution timeout reached; human intervention required":
                raise

    def _decorate_operational_metadata(self, task: Task) -> None:
        pending_memory_proposals = sum(
            1
            for record in self.runtime.list_memory_records(
                task.id, direction=MemoryDirection.PROPOSED
            )
            if record.candidate_status
            in {
                None,
                MemoryCandidateStatus.PENDING_REVIEW,
                MemoryCandidateStatus.SHORTLISTED,
            }
        )
        metadata = dict(task.metadata_json or {})
        metadata["pending_memory_proposals"] = pending_memory_proposals
        metadata["has_pending_memory_proposals"] = pending_memory_proposals > 0
        task.metadata_json = metadata

    def update_task(self, task_id: uuid.UUID, payload: TaskUpdate) -> TaskResponse:
        task = self._get_task_model(task_id)
        if payload.status:
            allowed = ALLOWED_TASK_TRANSITIONS.get(task.status, set())
            if payload.status not in allowed:
                raise ValidationError(
                    f"Unsupported task transition: {task.status} -> {payload.status}"
                )
        for field in ("title", "description", "priority", "status"):
            value = getattr(payload, field)
            if value is not None:
                if field == "status":
                    self.runtime.transition_task(
                        task,
                        to_status=value,
                        actor_type=ActorType.HUMAN,
                        actor_id="api",
                        reason="task updated",
                    )
                else:
                    setattr(task, field, value)
        if task.parent_task_id is not None:
            task.metadata_json = {**(task.metadata_json or {}), "edited_by_human": True}
        self.runtime.log_event(
            task_id=task.id,
            event_type="task_updated",
            actor_type=ActorType.HUMAN,
            actor_id="api",
            summary=f"Task updated: {task.title}",
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def retry_task(self, task_id: uuid.UUID) -> TaskResponse:
        task = self._get_task_model(task_id)
        if task.status not in {TaskStatus.FAILED, TaskStatus.BLOCKED}:
            raise ConflictError("Only failed or blocked tasks can be retried")
        retry_limit = min(
            task.max_retries, self.runtime.settings.execution_max_retry_count_per_step
        )
        if task.retry_count >= max(retry_limit - 1, 0):
            task.blocked_reason = "retry_limit_reached"
            self.runtime.transition_task(
                task,
                to_status=TaskStatus.BLOCKED,
                actor_type=ActorType.HUMAN,
                actor_id="api",
                reason="retry limit reached",
                summary="Task blocked after retry limit",
            )
            self.runtime.log_event(
                task_id=task.id,
                event_type="guardrail_triggered",
                actor_type=ActorType.SYSTEM,
                summary="Retry limit reached",
                payload_json={
                    "retry_count": task.retry_count,
                    "retry_limit": retry_limit,
                },
            )
            self.db.commit()
            self.db.refresh(task)
            raise ConflictError("Retry limit reached; human intervention required")
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.READY,
            actor_type=ActorType.HUMAN,
            actor_id="api",
            reason="retry requested",
        )
        task.retry_count += 1
        task.blocked_reason = None
        task.lease_until = None
        self.runtime.log_event(
            task_id=task.id,
            event_type="retry_triggered",
            actor_type=ActorType.HUMAN,
            actor_id="api",
            summary="Task retry queued",
            payload_json={"retry_count": task.retry_count},
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def cancel_task(self, task_id: uuid.UUID) -> TaskResponse:
        task = self._get_task_model(task_id)
        if TaskStatus.CANCELLED not in ALLOWED_TASK_TRANSITIONS.get(task.status, set()):
            raise ConflictError(f"Task in status {task.status} cannot be cancelled")
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.CANCELLED,
            actor_type=ActorType.HUMAN,
            actor_id="api",
            reason="task cancelled",
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def approve_task(self, task_id: uuid.UUID, note: str | None = None) -> TaskResponse:
        task = self._get_task_model(task_id)
        if task.status != TaskStatus.BLOCKED:
            raise ConflictError("Task is not awaiting approval")
        task.blocked_reason = None
        task.needs_approval = False
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.DONE,
            actor_type=ActorType.HUMAN,
            actor_id="api",
            reason=note or "task approved",
            summary=task.execution_summary or task.result_summary or "Task approved",
        )
        self.runtime.log_event(
            task_id=task.id,
            event_type="task_approved",
            actor_type=ActorType.HUMAN,
            actor_id="api",
            reason=note,
            summary="Task approved by operator",
        )
        self.runtime.unblock_dependents(task.id)
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def reject_task(self, task_id: uuid.UUID, reason: str) -> TaskResponse:
        task = self._get_task_model(task_id)
        if task.status != TaskStatus.BLOCKED:
            raise ConflictError("Task is not in review state")
        task.blocked_reason = None
        task.result_summary = reason
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.READY,
            actor_type=ActorType.HUMAN,
            actor_id="api",
            reason=reason,
            summary="Task rejected and returned to ready queue",
        )
        self.runtime.log_event(
            task_id=task.id,
            event_type="task_rejected",
            actor_type=ActorType.HUMAN,
            actor_id="api",
            reason=reason,
            summary="Task rejected by operator",
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def review_task(
        self, task_id: uuid.UUID, payload: TaskReviewUpdate
    ) -> TaskResponse:
        task = self._get_task_model(task_id)
        if task.status not in {TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED}:
            raise ConflictError("Only finished tasks can be reviewed")
        task.goal_achieved = payload.goal_achieved
        task.plan_quality = payload.plan_quality
        task.memory_usefulness = payload.memory_usefulness
        task.manual_rescue_needed = payload.manual_rescue_needed
        task.unnecessary_subtask_count = payload.unnecessary_subtask_count
        self.runtime.log_event(
            task_id=task.id,
            event_type="task_reviewed",
            actor_type=ActorType.HUMAN,
            actor_id="api",
            summary="Task quality review recorded",
            payload_json={
                "goal_achieved": payload.goal_achieved.value,
                "plan_quality": payload.plan_quality.value,
                "memory_usefulness": payload.memory_usefulness.value,
                "manual_rescue_needed": payload.manual_rescue_needed,
                "unnecessary_subtask_count": payload.unnecessary_subtask_count,
            },
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def update_plan_snapshot(
        self, task_id: uuid.UUID, payload: TaskPlanSnapshotUpdate
    ) -> TaskResponse:
        task = self._get_task_model(task_id)
        snapshot = dict(task.context_snapshot or {})
        history = list(snapshot.get("plan_history", []))
        history.append(
            {
                "reason": payload.reason,
                "actor_id": payload.actor_id,
                "current_plan": payload.current_plan,
            }
        )
        if task.original_plan is None or payload.replace_original:
            task.original_plan = payload.current_plan
        task.current_plan = payload.current_plan
        snapshot["plan_history"] = history
        task.context_snapshot = snapshot
        self.runtime.log_event(
            task_id=task.id,
            event_type="plan_snapshot_recorded",
            actor_type=ActorType.HUMAN if payload.actor_id else ActorType.SYSTEM,
            actor_id=payload.actor_id,
            reason=payload.reason,
            summary="Plan snapshot updated",
            payload_json={
                "replace_original": payload.replace_original,
                "has_original_plan": task.original_plan is not None,
                "history_length": len(history),
            },
        )
        self.db.commit()
        self.db.refresh(task)
        return TaskResponse.model_validate(task)

    def create_subtasks(
        self, task_id: uuid.UUID, payloads: list[SubtaskCreate]
    ) -> list[TaskResponse]:
        parent = self._get_task_model(task_id)
        created_tasks: list[Task] = []
        for payload in payloads:
            status = TaskStatus.READY if not payload.depends_on else TaskStatus.PLANNED
            task = Task(
                goal_id=parent.goal_id,
                project_id=parent.project_id,
                parent_task_id=task_id,
                title=payload.title,
                description=payload.description,
                priority=payload.priority,
                task_type=payload.task_type,
                risk_level=payload.risk_level,
                acceptance_criteria=payload.acceptance_criteria,
                metadata_json=payload.metadata_json,
                status=status,
            )
            self.tasks.create(task)
            for dep_id in payload.depends_on:
                self.tasks.add_dependency(
                    TaskDependency(task_id=task.id, depends_on_task_id=dep_id)
                )
            self.runtime.ensure_ready_if_unblocked(task)
            self.runtime.log_event(
                task_id=task.id,
                event_type="task_created",
                actor_type=ActorType.HUMAN,
                actor_id="api",
                summary=f"Subtask created: {task.title}",
                payload_json={
                    "parent_task_id": str(task_id),
                    "status": task.status.value,
                },
            )
            created_tasks.append(task)
        self.db.commit()
        for task in created_tasks:
            self.db.refresh(task)
        return [TaskResponse.model_validate(task) for task in created_tasks]
