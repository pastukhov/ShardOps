import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import (
    ApprovalStatus,
    GoalAchieved,
    MemoryUsefulness,
    PlanQuality,
    RiskLevel,
    TaskStatus,
    TaskType,
    enum_values,
)
from app.models.mixins import MetadataMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Task(UUIDPrimaryKeyMixin, TimestampMixin, MetadataMixin, Base):
    __tablename__ = "tasks"

    goal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("goals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_task_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="SET NULL"),
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, name="task_status", values_callable=enum_values),
        default=TaskStatus.NEW,
        nullable=False,
        index=True,
    )
    priority: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True
    )
    task_type: Mapped[TaskType] = mapped_column(
        Enum(TaskType, name="task_type", values_callable=enum_values),
        default=TaskType.OTHER,
        nullable=False,
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        Enum(RiskLevel, name="risk_level", values_callable=enum_values),
        default=RiskLevel.SAFE,
        nullable=False,
    )
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    blocked_reason: Mapped[str | None] = mapped_column(Text)
    result_summary: Mapped[str | None] = mapped_column(Text)
    acceptance_criteria: Mapped[str | None] = mapped_column(Text)
    execution_summary: Mapped[str | None] = mapped_column(Text)
    context_snapshot: Mapped[dict | None] = mapped_column(JSONB)
    original_plan: Mapped[dict | None] = mapped_column(JSONB)
    current_plan: Mapped[dict | None] = mapped_column(JSONB)
    needs_approval: Mapped[bool] = mapped_column(default=False, nullable=False)
    approval_status: Mapped[ApprovalStatus | None] = mapped_column(
        Enum(ApprovalStatus, name="approval_status", values_callable=enum_values)
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )
    goal_achieved: Mapped[GoalAchieved | None] = mapped_column(
        Enum(GoalAchieved, name="goal_achieved", values_callable=enum_values)
    )
    plan_quality: Mapped[PlanQuality | None] = mapped_column(
        Enum(PlanQuality, name="plan_quality", values_callable=enum_values)
    )
    memory_usefulness: Mapped[MemoryUsefulness | None] = mapped_column(
        Enum(MemoryUsefulness, name="memory_usefulness", values_callable=enum_values)
    )
    manual_rescue_needed: Mapped[bool | None]
    unnecessary_subtask_count: Mapped[int | None] = mapped_column(Integer)

    goal: Mapped["Goal"] = relationship("Goal", back_populates="tasks")
    project: Mapped["Project"] = relationship("Project", back_populates="tasks")
    assigned_agent: Mapped["Agent | None"] = relationship(
        "Agent",
        back_populates="assigned_tasks",
        foreign_keys=[assigned_agent_id],
    )
    parent_task: Mapped["Task | None"] = relationship("Task", remote_side="Task.id")
    dependencies: Mapped[list["TaskDependency"]] = relationship(
        "TaskDependency",
        back_populates="task",
        foreign_keys="TaskDependency.task_id",
        cascade="all, delete-orphan",
    )
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact", back_populates="task", cascade="all, delete-orphan"
    )

    runs: Mapped[list["TaskRun"]] = relationship(
        "TaskRun",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="TaskRun.run_number",
    )
    steps: Mapped[list["StepRun"]] = relationship(
        "StepRun",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="StepRun.step_order",
    )
    audit_events: Mapped[list["AuditEvent"]] = relationship(
        "AuditEvent",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="AuditEvent.created_at",
    )
    logs: Mapped[list["ExecutionLog"]] = relationship(
        "ExecutionLog",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="ExecutionLog.created_at",
    )
    approvals: Mapped[list["ApprovalRequest"]] = relationship(
        "ApprovalRequest",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="ApprovalRequest.created_at",
    )
    memory_records: Mapped[list["MemoryRecord"]] = relationship(
        "MemoryRecord",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="MemoryRecord.created_at",
    )


from app.models.agent import Agent
from app.models.approval_request import ApprovalRequest
from app.models.goal import Goal
from app.models.project import Project
from app.models.artifact import Artifact
from app.models.execution_log import ExecutionLog
from app.models.runtime import TaskRun


class TaskDependency(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "task_dependencies"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    depends_on_task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    task: Mapped[Task] = relationship(
        "Task",
        back_populates="dependencies",
        foreign_keys=[task_id],
    )
