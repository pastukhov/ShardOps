import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.enums import TaskStatus
from app.models.task import Task, TaskDependency
from app.repositories.task_repository import TaskRepository
from app.schemas.task import SubtaskCreate, TaskUpdate, TopLevelTaskCreate


ALLOWED_TASK_TRANSITIONS = {
    TaskStatus.PLANNED: {TaskStatus.TODO, TaskStatus.CANCELED},
    TaskStatus.TODO: {TaskStatus.BLOCKED, TaskStatus.CANCELED},
    TaskStatus.BLOCKED: {TaskStatus.TODO, TaskStatus.CANCELED},
    TaskStatus.FAILED: {TaskStatus.TODO},
}


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tasks = TaskRepository(db)

    def list_tasks(
        self,
        *,
        goal_id: uuid.UUID | None,
        status: str | None,
        parent_task_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Task], int]:
        return self.tasks.list(
            goal_id=goal_id,
            status=status,
            parent_task_id=parent_task_id,
            limit=limit,
            offset=offset,
        )

    def get_task(self, task_id: uuid.UUID) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        return task

    def create_task(self, payload: TopLevelTaskCreate) -> Task:
        status = TaskStatus.TODO if not payload.depends_on else TaskStatus.PLANNED
        task = Task(
            goal_id=payload.goal_id,
            parent_task_id=payload.parent_task_id,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            task_type=payload.task_type,
            risk_level=payload.risk_level,
            metadata_json=payload.metadata_json,
            status=status,
        )
        self.tasks.create(task)
        for dep_id in payload.depends_on:
            self.tasks.add_dependency(TaskDependency(task_id=task.id, depends_on_task_id=dep_id))
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_task(self, task_id: uuid.UUID, payload: TaskUpdate) -> Task:
        task = self.get_task(task_id)
        if payload.status:
            allowed = ALLOWED_TASK_TRANSITIONS.get(task.status, set())
            if payload.status not in allowed:
                raise ValidationError(
                    f"Unsupported task transition: {task.status} -> {payload.status}"
                )
        for field in ("title", "description", "priority", "status"):
            value = getattr(payload, field)
            if value is not None:
                setattr(task, field, value)
        self.db.commit()
        self.db.refresh(task)
        return task

    def retry_task(self, task_id: uuid.UUID) -> Task:
        task = self.get_task(task_id)
        if task.status not in {TaskStatus.FAILED, TaskStatus.BLOCKED}:
            raise ConflictError("Only failed or blocked tasks can be retried")
        task.status = TaskStatus.TODO
        task.retry_count += 1
        task.blocked_reason = None
        self.db.commit()
        self.db.refresh(task)
        return task

    def cancel_task(self, task_id: uuid.UUID) -> Task:
        task = self.get_task(task_id)
        if TaskStatus.CANCELED not in ALLOWED_TASK_TRANSITIONS.get(task.status, set()):
            raise ConflictError(f"Task in status {task.status} cannot be canceled")
        task.status = TaskStatus.CANCELED
        self.db.commit()
        self.db.refresh(task)
        return task

    def create_subtasks(self, task_id: uuid.UUID, payloads: list[SubtaskCreate]) -> list[Task]:
        parent = self.get_task(task_id)
        created: list[Task] = []
        for payload in payloads:
            status = TaskStatus.TODO if not payload.depends_on else TaskStatus.PLANNED
            task = Task(
                goal_id=parent.goal_id,
                parent_task_id=task_id,
                title=payload.title,
                description=payload.description,
                priority=payload.priority,
                task_type=payload.task_type,
                risk_level=payload.risk_level,
                metadata_json=payload.metadata_json,
                status=status,
            )
            self.tasks.create(task)
            for dep_id in payload.depends_on:
                self.tasks.add_dependency(
                    TaskDependency(task_id=task.id, depends_on_task_id=dep_id)
                )
            created.append(task)
        self.db.commit()
        for task in created:
            self.db.refresh(task)
        return created
