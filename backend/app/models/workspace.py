import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import (
    WorkspaceCleanupState,
    WorkspaceRetentionPolicy,
    WorkspaceStatus,
    enum_values,
)
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Workspace(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "workspaces"
    __table_args__ = (
        UniqueConstraint("run_id", name="uq_workspaces_run_id"),
        Index("ix_workspaces_repository_status", "repository_id", "status"),
        Index("ix_workspaces_run_status", "run_id", "status"),
    )

    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("task_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    path: Mapped[str] = mapped_column(String(1024), nullable=False)
    base_revision: Mapped[str | None] = mapped_column(String(255))
    branch_name: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[WorkspaceStatus] = mapped_column(
        Enum(WorkspaceStatus, name="workspace_status", values_callable=enum_values),
        nullable=False,
        default=WorkspaceStatus.PENDING,
        index=True,
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retention_policy: Mapped[WorkspaceRetentionPolicy] = mapped_column(
        Enum(
            WorkspaceRetentionPolicy,
            name="workspace_retention_policy",
            values_callable=enum_values,
        ),
        nullable=False,
        default=WorkspaceRetentionPolicy.DELETE_ON_COMPLETION,
    )
    cleanup_state: Mapped[WorkspaceCleanupState] = mapped_column(
        Enum(
            WorkspaceCleanupState,
            name="workspace_cleanup_state",
            values_callable=enum_values,
        ),
        nullable=False,
        default=WorkspaceCleanupState.NONE,
    )
    cleanup_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cleanup_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metadata_summary: Mapped[str | None] = mapped_column(Text)

    run: Mapped["TaskRun"] = relationship("TaskRun", back_populates="workspace")
    repository: Mapped["Repository"] = relationship("Repository", back_populates="workspaces")
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact",
        back_populates="workspace",
    )

if TYPE_CHECKING:
    from app.models.artifact import Artifact
    from app.models.repository import Repository
    from app.models.runtime import TaskRun
