from datetime import datetime

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import AgentStatus, AgentType, enum_values
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


def default_capabilities() -> dict[str, bool]:
    return {
        "can_plan": False,
        "can_execute": False,
        "can_review": False,
        "can_use_mcp": False,
        "can_edit_files": False,
        "can_run_shell": False,
        "can_emit_artifacts": False,
        "can_manage_workspace": False,
        "can_clone_repo": False,
        "can_modify_repo": False,
        "can_commit_changes": False,
        "can_prepare_delivery": False,
        "can_generate_diff": False,
        "can_run_profile:read_only_analysis": True,
        "can_run_profile:repo_modify": False,
        "can_run_profile:repo_modify_and_commit": False,
        "can_run_profile:delivery_prepare": False,
    }


class Agent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "agents"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    agent_type: Mapped[AgentType] = mapped_column(
        Enum(AgentType, name="agent_type", values_callable=enum_values),
        nullable=False,
    )
    status: Mapped[AgentStatus] = mapped_column(
        Enum(AgentStatus, name="agent_status", values_callable=enum_values),
        default=AgentStatus.OFFLINE,
        nullable=False,
    )
    capabilities: Mapped[dict] = mapped_column(
        JSONB,
        default=default_capabilities,
        nullable=False,
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    assigned_tasks: Mapped[list["Task"]] = relationship(
        "Task",
        back_populates="assigned_agent",
        foreign_keys="Task.assigned_agent_id",
    )
    task_runs: Mapped[list["TaskRun"]] = relationship(
        "TaskRun",
        back_populates="agent",
    )


from app.models.task import Task
from app.models.runtime import TaskRun
