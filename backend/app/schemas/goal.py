import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import GoalStatus
from app.schemas.common import ORMModel, TimestampedResponse


class GoalCreate(BaseModel):
    title: str
    description: str
    project_id: uuid.UUID | None = None
    created_by: str | None = None
    metadata_json: dict = Field(default_factory=dict)


class GoalResponse(TimestampedResponse):
    title: str
    description: str
    project_id: uuid.UUID
    status: GoalStatus
    last_activity_at: datetime | None = None
    created_by: str | None = None
    paused: bool
    metadata_json: dict


class GoalListResponse(ORMModel):
    items: list[GoalResponse]
    total: int


class GoalStatusResponse(ORMModel):
    id: uuid.UUID
    status: GoalStatus
