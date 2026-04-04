import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import DeliveryStatus, DeliveryType, enum_values
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Delivery(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "deliveries"
    __table_args__ = (
        Index("ix_deliveries_run_status", "run_id", "status"),
        Index("ix_deliveries_repository_status", "repository_id", "status"),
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
    branch_name: Mapped[str] = mapped_column(String(255), nullable=False)
    commit_sha: Mapped[str | None] = mapped_column(String(255))
    delivery_type: Mapped[DeliveryType] = mapped_column(
        Enum(DeliveryType, name="delivery_type", values_callable=enum_values),
        nullable=False,
        default=DeliveryType.BRANCH_ONLY,
    )
    status: Mapped[DeliveryStatus] = mapped_column(
        Enum(DeliveryStatus, name="delivery_status", values_callable=enum_values),
        nullable=False,
        default=DeliveryStatus.PENDING,
        index=True,
    )
    target_ref: Mapped[str | None] = mapped_column(String(255))
    summary: Mapped[str | None] = mapped_column(Text)
    changed_files_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    review_notes: Mapped[str | None] = mapped_column(Text)

    run: Mapped["TaskRun"] = relationship("TaskRun", back_populates="deliveries")
    repository: Mapped["Repository"] = relationship("Repository", back_populates="deliveries")
    artifacts: Mapped[list["Artifact"]] = relationship(
        "Artifact",
        back_populates="delivery",
    )


if TYPE_CHECKING:
    from app.models.artifact import Artifact
    from app.models.repository import Repository
    from app.models.runtime import TaskRun
