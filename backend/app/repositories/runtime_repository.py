from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import StepRunStatus, TaskRunStatus
from app.models.runtime import AuditEvent, StepRun, TaskRun


class RuntimeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_latest_run(self, task_id: uuid.UUID) -> TaskRun | None:
        stmt = (
            select(TaskRun)
            .options(selectinload(TaskRun.steps))
            .where(TaskRun.task_id == task_id)
            .order_by(TaskRun.run_number.desc())
        )
        return self.db.scalars(stmt).first()

    def get_open_run(self, task_id: uuid.UUID) -> TaskRun | None:
        stmt = (
            select(TaskRun)
            .options(selectinload(TaskRun.steps))
            .where(TaskRun.task_id == task_id)
            .where(TaskRun.finished_at.is_(None))
            .order_by(TaskRun.run_number.desc())
        )
        return self.db.scalars(stmt).first()

    def next_run_number(self, task_id: uuid.UUID) -> int:
        stmt = select(func.max(TaskRun.run_number)).where(TaskRun.task_id == task_id)
        return (self.db.scalar(stmt) or 0) + 1

    def create_run(self, task_id: uuid.UUID, *, started_at: datetime) -> TaskRun:
        task_run = TaskRun(
            task_id=task_id,
            run_number=self.next_run_number(task_id),
            status=TaskRunStatus.RUNNING,
            started_at=started_at,
        )
        self.db.add(task_run)
        self.db.flush()
        self.db.refresh(task_run)
        return task_run

    def list_runs(self, task_id: uuid.UUID) -> list[TaskRun]:
        stmt = (
            select(TaskRun)
            .options(selectinload(TaskRun.steps))
            .where(TaskRun.task_id == task_id)
            .order_by(TaskRun.run_number.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_open_step(self, task_run_id: uuid.UUID) -> StepRun | None:
        stmt = (
            select(StepRun)
            .where(StepRun.task_run_id == task_run_id)
            .where(StepRun.finished_at.is_(None))
            .order_by(StepRun.step_order.desc())
        )
        return self.db.scalars(stmt).first()

    def next_step_order(self, task_run_id: uuid.UUID) -> int:
        stmt = select(func.max(StepRun.step_order)).where(StepRun.task_run_id == task_run_id)
        return (self.db.scalar(stmt) or 0) + 1

    def create_step(
        self,
        *,
        task_id: uuid.UUID,
        task_run_id: uuid.UUID,
        step_type: str,
        input_summary: str | None,
        tool_names: list[str] | None,
        started_at: datetime,
        retry_count: int,
    ) -> StepRun:
        step = StepRun(
            task_id=task_id,
            task_run_id=task_run_id,
            step_order=self.next_step_order(task_run_id),
            step_type=step_type,
            input_summary=input_summary,
            tool_names=tool_names or [],
            status=StepRunStatus.RUNNING,
            started_at=started_at,
            retry_count=retry_count,
        )
        self.db.add(step)
        self.db.flush()
        self.db.refresh(step)
        return step

    def list_audit_events(self, task_id: uuid.UUID) -> list[AuditEvent]:
        stmt = (
            select(AuditEvent)
            .where(AuditEvent.task_id == task_id)
            .order_by(AuditEvent.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def create_audit_event(self, event: AuditEvent) -> AuditEvent:
        self.db.add(event)
        self.db.flush()
        self.db.refresh(event)
        return event
