import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ProjectCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: str | None = None
    settings: dict = Field(default_factory=dict)


class ProjectResponse(ORMModel):
    id: uuid.UUID
    name: str
    description: str | None = None
    settings: dict
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(ORMModel):
    items: list[ProjectResponse]
    total: int
