import uuid

from sqlalchemy import Enum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import LogLevel, LogSource, enum_values
from app.models.mixins import MetadataMixin, TimestampMixin, UUIDPrimaryKeyMixin


class ExecutionLog(UUIDPrimaryKeyMixin, TimestampMixin, MetadataMixin, Base):
    __tablename__ = "execution_logs"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    level: Mapped[LogLevel] = mapped_column(
        Enum(LogLevel, name="log_level", values_callable=enum_values),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[LogSource] = mapped_column(
        Enum(LogSource, name="log_source", values_callable=enum_values),
        nullable=False,
        default=LogSource.SYSTEM,
    )

    task: Mapped["Task"] = relationship("Task", back_populates="logs")
