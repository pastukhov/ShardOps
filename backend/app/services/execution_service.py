import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.core.messages import msg
from app.models.artifact import Artifact
from app.models.enums import LogSource, TaskStatus
from app.models.execution_log import ExecutionLog
from app.models.task import Task, TaskDependency
from app.repositories.task_repository import TaskRepository
from app.schemas.artifact import ArtifactCreate
from app.schemas.execution import (
    TaskBlockRequest,
    TaskCompleteRequest,
    TaskContextGoal,
    TaskContextResponse,
    TaskContextTask,
    TaskFailRequest,
    TaskFinalizeResponse,
)
from app.schemas.log import LogCreate


class ExecutionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tasks = TaskRepository(db)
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
        task.status = TaskStatus.IN_PROGRESS
        task.assignee_agent = agent_id
        task.lease_until = lease_until
        task.started_at = task.started_at or datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(task)
        return task, lease_until

    def get_task_context(self, task_id: uuid.UUID, *, language: str = "en") -> TaskContextResponse:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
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
        self.db.commit()
        self.db.refresh(log)
        return log

    def attach_artifact(self, task_id: uuid.UUID, payload: ArtifactCreate) -> Artifact:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        artifact = Artifact(task_id=task_id, **payload.model_dump())
        self.db.add(artifact)
        self.db.commit()
        self.db.refresh(artifact)
        return artifact

    def complete_task(self, task_id: uuid.UUID, payload: TaskCompleteRequest) -> TaskFinalizeResponse:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        if task.status != TaskStatus.IN_PROGRESS:
            raise ConflictError("Only in-progress tasks can be completed")
        task.status = TaskStatus.DONE
        task.result_summary = payload.summary
        task.finished_at = datetime.now(timezone.utc)
        task.lease_until = None
        created_tasks: list[Task] = []
        for artifact_payload in payload.artifacts:
            self.db.add(Artifact(task_id=task_id, **artifact_payload.model_dump()))
        for new_task in payload.new_tasks:
            status = TaskStatus.TODO if not new_task.depends_on else TaskStatus.PLANNED
            created = Task(
                goal_id=task.goal_id,
                parent_task_id=task.id,
                title=new_task.title,
                description=new_task.description,
                priority=new_task.priority,
                task_type=new_task.task_type,
                risk_level=new_task.risk_level,
                metadata_json=new_task.metadata_json,
                status=status,
            )
            self.db.add(created)
            self.db.flush()
            for dep_id in new_task.depends_on:
                self.db.add(TaskDependency(task_id=created.id, depends_on_task_id=dep_id))
            created_tasks.append(created)
        self.db.commit()
        self.db.refresh(task)
        for created in created_tasks:
            self.db.refresh(created)
        return TaskFinalizeResponse(task=task, created_tasks=created_tasks)

    def fail_task(self, task_id: uuid.UUID, payload: TaskFailRequest) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        task.status = TaskStatus.FAILED
        task.result_summary = payload.summary
        task.finished_at = datetime.now(timezone.utc)
        task.lease_until = None
        self.db.commit()
        self.db.refresh(task)
        return task

    def block_task(self, task_id: uuid.UUID, payload: TaskBlockRequest) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        task.status = TaskStatus.BLOCKED
        task.blocked_reason = payload.reason
        task.lease_until = None
        self.db.commit()
        self.db.refresh(task)
        return task
