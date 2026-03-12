import uuid

from pydantic import BaseModel, Field

from app.models.enums import LogLevel, LogSource
from app.schemas.common import TimestampedResponse


class LogCreate(BaseModel):
    level: LogLevel
    message: str
    source: LogSource = LogSource.SYSTEM
    metadata_json: dict = Field(default_factory=dict)


class LogResponse(TimestampedResponse):
    task_id: uuid.UUID
    level: LogLevel
    message: str
    source: LogSource
    metadata_json: dict
