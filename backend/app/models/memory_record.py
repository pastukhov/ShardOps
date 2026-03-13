import uuid

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import MemoryCandidateStatus, MemoryDirection, enum_values
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class MemoryRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "memory_records"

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
    direction: Mapped[MemoryDirection] = mapped_column(
        Enum(MemoryDirection, name="memory_direction", values_callable=enum_values),
        nullable=False,
        index=True,
    )
    external_id: Mapped[str | None] = mapped_column(String(255), index=True)
    item_type: Mapped[str] = mapped_column(String(100), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str | None] = mapped_column(String(50))
    provenance: Mapped[str | None] = mapped_column(Text)
    source_ids: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    artifact_refs: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    candidate_status: Mapped[MemoryCandidateStatus | None] = mapped_column(
        Enum(
            MemoryCandidateStatus,
            name="memory_candidate_status",
            values_callable=enum_values,
        )
    )
    evidence_ref: Mapped[str | None] = mapped_column(Text)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    task: Mapped["Task"] = relationship("Task", back_populates="memory_records")
    task_run: Mapped["TaskRun | None"] = relationship("TaskRun", back_populates="memory_records")
    step_run: Mapped["StepRun | None"] = relationship("StepRun", back_populates="memory_records")
