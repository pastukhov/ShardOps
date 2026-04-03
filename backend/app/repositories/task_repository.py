from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import GoalStatus, TaskStatus
from app.models.approval_request import ApprovalRequest
from app.models.artifact import Artifact
from app.models.execution_log import ExecutionLog
from app.models.goal import Goal
from app.models.task import Task, TaskDependency


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, task: Task) -> Task:
        self.db.add(task)
        self.db.flush()
        self.db.refresh(task)
        return task

    def add_dependency(self, dependency: TaskDependency) -> TaskDependency:
        self.db.add(dependency)
        self.db.flush()
        return dependency

    def get(self, task_id: uuid.UUID) -> Task | None:
        stmt = (
            select(Task)
            .options(
                selectinload(Task.dependencies),
                selectinload(Task.artifacts),
                selectinload(Task.logs),
                selectinload(Task.approvals),
            )
            .where(Task.id == task_id)
        )
        return self.db.scalars(stmt).unique().one_or_none()

    def list(
        self,
        *,
        goal_id: uuid.UUID | None,
        project_id: uuid.UUID | None = None,
        agent_id: uuid.UUID | None = None,
        status: str | None,
        parent_task_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Task], int]:
        stmt: Select[tuple[Task]] = select(Task).order_by(Task.priority.desc(), Task.created_at.asc())
        count_stmt = select(func.count()).select_from(Task)
        if goal_id:
            stmt = stmt.where(Task.goal_id == goal_id)
            count_stmt = count_stmt.where(Task.goal_id == goal_id)
        if project_id:
            stmt = stmt.where(Task.project_id == project_id)
            count_stmt = count_stmt.where(Task.project_id == project_id)
        if agent_id:
            stmt = stmt.where(Task.assigned_agent_id == agent_id)
            count_stmt = count_stmt.where(Task.assigned_agent_id == agent_id)
        if status:
            stmt = stmt.where(Task.status == status)
            count_stmt = count_stmt.where(Task.status == status)
        if parent_task_id:
            stmt = stmt.where(Task.parent_task_id == parent_task_id)
            count_stmt = count_stmt.where(Task.parent_task_id == parent_task_id)
        items = self.db.scalars(stmt.limit(limit).offset(offset)).all()
        total = self.db.scalar(count_stmt) or 0
        return items, total

    def next_available_task(self, *, goal_id: uuid.UUID | None = None) -> Task | None:
        now = datetime.now(timezone.utc)
        stmt = (
            select(Task)
            .join(Goal, Goal.id == Task.goal_id)
            .where(Goal.status == GoalStatus.ACTIVE)
            .where(Task.status.in_([TaskStatus.READY, TaskStatus.PLANNED]))
            .where(Task.needs_approval.is_(False))
            .where(or_(Task.lease_until.is_(None), Task.lease_until <= now))
            .order_by(Task.priority.desc(), Task.created_at.asc())
            .with_for_update(skip_locked=True)
        )
        if goal_id is not None:
            stmt = stmt.where(Task.goal_id == goal_id)
        candidates = self.db.scalars(stmt).all()
        for task in candidates:
            dependencies = self.db.scalars(
                select(TaskDependency).where(TaskDependency.task_id == task.id)
            ).all()
            if not dependencies:
                if task.status == TaskStatus.PLANNED:
                    task.status = TaskStatus.READY
                return task
            dep_ids = [dep.depends_on_task_id for dep in dependencies]
            done_count = self.db.scalar(
                select(func.count())
                .select_from(Task)
                .where(Task.id.in_(dep_ids))
                .where(Task.status == TaskStatus.DONE)
            )
            if done_count == len(dep_ids):
                if task.status == TaskStatus.PLANNED:
                    task.status = TaskStatus.READY
                return task
        return None

    def logs_for_task(self, task_id: uuid.UUID, limit: int = 20) -> list[ExecutionLog]:
        stmt = (
            select(ExecutionLog)
            .where(ExecutionLog.task_id == task_id)
            .order_by(ExecutionLog.created_at.desc())
            .limit(limit)
        )
        return list(reversed(self.db.scalars(stmt).all()))

    def artifacts_for_task(self, task_id: uuid.UUID, limit: int = 10) -> list[Artifact]:
        stmt = (
            select(Artifact)
            .where(Artifact.task_id == task_id)
            .order_by(Artifact.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()

    def approvals_for_task(self, task_id: uuid.UUID) -> list[ApprovalRequest]:
        stmt = (
            select(ApprovalRequest)
            .where(ApprovalRequest.task_id == task_id)
            .order_by(ApprovalRequest.created_at.desc())
        )
        return self.db.scalars(stmt).all()
