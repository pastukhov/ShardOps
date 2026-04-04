import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import (
    ActorType,
    ExecutionProfile,
    StepRunStatus,
    TaskRunStatus,
    enum_values,
)
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class TaskRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "task_runs"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    run_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[TaskRunStatus] = mapped_column(
        Enum(TaskRunStatus, name="task_run_status", values_callable=enum_values),
        nullable=False,
        default=TaskRunStatus.PENDING,
        index=True,
    )
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    final_outcome: Mapped[str | None] = mapped_column(String(255))
    replan_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_by: Mapped[str | None] = mapped_column(String(255))
    finished_by: Mapped[str | None] = mapped_column(String(255))
    finish_reason: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    trace_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    input_payload: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    exit_summary: Mapped[str | None] = mapped_column(Text)
    error_summary: Mapped[str | None] = mapped_column(Text)
    execution_profile: Mapped[ExecutionProfile] = mapped_column(
        Enum(ExecutionProfile, name="execution_profile", values_callable=enum_values),
        nullable=False,
        default=ExecutionProfile.READ_ONLY_ANALYSIS,
    )

    task: Mapped["Task"] = relationship("Task", back_populates="runs")
    agent: Mapped["Agent | None"] = relationship("Agent", back_populates="task_runs")
    steps: Mapped[list["StepRun"]] = relationship(
        "StepRun",
        back_populates="task_run",
        cascade="all, delete-orphan",
        order_by="StepRun.step_order",
    )
    audit_events: Mapped[list["AuditEvent"]] = relationship(
        "AuditEvent",
        back_populates="task_run",
        cascade="all, delete-orphan",
    )
    memory_records: Mapped[list["MemoryRecord"]] = relationship(
        "MemoryRecord",
        back_populates="task_run",
        cascade="all, delete-orphan",
    )
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact",
        back_populates="run",
        cascade="all, delete-orphan",
    )
    deliveries: Mapped[list["Delivery"]] = relationship(
        "Delivery",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="Delivery.created_at",
    )
    workspace: Mapped["Workspace | None"] = relationship(
        "Workspace",
        back_populates="run",
        cascade="all, delete-orphan",
        uselist=False,
    )


if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.delivery import Delivery
    from app.models.workspace import Workspace


class StepRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "step_runs"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("task_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[str] = mapped_column(String(255), nullable=False)
    input_summary: Mapped[str | None] = mapped_column(Text)
    tool_names: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    status: Mapped[StepRunStatus] = mapped_column(
        Enum(StepRunStatus, name="step_run_status", values_callable=enum_values),
        nullable=False,
        default=StepRunStatus.RUNNING,
        index=True,
    )
    output_summary: Mapped[str | None] = mapped_column(Text)
    artifact_ids: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(255))
    error_message: Mapped[str | None] = mapped_column(Text)
    requires_human: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    suggested_next_action: Mapped[str | None] = mapped_column(Text)
    result_payload: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    task: Mapped["Task"] = relationship("Task", back_populates="steps")
    task_run: Mapped["TaskRun"] = relationship("TaskRun", back_populates="steps")
    audit_events: Mapped[list["AuditEvent"]] = relationship(
        "AuditEvent",
        back_populates="step_run",
        cascade="all, delete-orphan",
    )
    memory_records: Mapped[list["MemoryRecord"]] = relationship(
        "MemoryRecord",
        back_populates="step_run",
        cascade="all, delete-orphan",
    )


class AuditEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "audit_events"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("task_runs.id", ondelete="CASCADE"),
        index=True,
    )
    step_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("step_runs.id", ondelete="CASCADE"),
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    actor_type: Mapped[ActorType] = mapped_column(
        Enum(ActorType, name="actor_type", values_callable=enum_values),
        nullable=False,
        default=ActorType.SYSTEM,
    )
    actor_id: Mapped[str | None] = mapped_column(String(255))
    reason: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    task: Mapped["Task"] = relationship("Task", back_populates="audit_events")
    task_run: Mapped["TaskRun | None"] = relationship(
        "TaskRun", back_populates="audit_events"
    )
    step_run: Mapped["StepRun | None"] = relationship(
        "StepRun", back_populates="audit_events"
    )
