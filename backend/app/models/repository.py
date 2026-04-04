import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import RepositoryStatus, enum_values
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Repository(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "repositories"
    __table_args__ = (
        Index("ix_repositories_project_status", "project_id", "status"),
        Index("ix_repositories_project_name", "project_id", "name"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(64), nullable=False, default="local")
    remote_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(255), nullable=False, default="main")
    auth_mode_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    local_cache_path: Mapped[str | None] = mapped_column(String(1024))
    status: Mapped[RepositoryStatus] = mapped_column(
        Enum(RepositoryStatus, name="repository_status", values_callable=enum_values),
        nullable=False,
        default=RepositoryStatus.PENDING,
        index=True,
    )
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    project: Mapped["Project"] = relationship("Project", back_populates="repositories")
    workspaces: Mapped[list["Workspace"]] = relationship(
        "Workspace",
        back_populates="repository",
        cascade="all, delete-orphan",
    )
    deliveries: Mapped[list["Delivery"]] = relationship(
        "Delivery",
        back_populates="repository",
        cascade="all, delete-orphan",
    )
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact",
        back_populates="repository",
    )

if TYPE_CHECKING:
    from app.models.artifact import Artifact
    from app.models.delivery import Delivery
    from app.models.project import Project
    from app.models.workspace import Workspace
