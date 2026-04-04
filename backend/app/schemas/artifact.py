import uuid

from pydantic import BaseModel, Field

from app.models.enums import ArtifactType
from app.schemas.common import TimestampedResponse


class ArtifactCreate(BaseModel):
    artifact_type: ArtifactType
    name: str
    uri: str | None = None
    mime_type: str | None = None
    size: int | None = None
    summary: str | None = None
    content_text: str | None = None
    metadata_json: dict = Field(default_factory=dict)


class ArtifactResponse(TimestampedResponse):
    project_id: uuid.UUID | None = None
    goal_id: uuid.UUID | None = None
    task_id: uuid.UUID
    run_id: uuid.UUID | None = None
    repository_id: uuid.UUID | None = None
    workspace_id: uuid.UUID | None = None
    delivery_id: uuid.UUID | None = None
    artifact_type: ArtifactType
    name: str
    uri: str | None = None
    mime_type: str | None = None
    size: int | None = None
    summary: str | None = None
    content_text: str | None = None
    metadata_json: dict


class ArtifactContext(BaseModel):
    id: uuid.UUID
    type: ArtifactType
    summary: str


class ArtifactListResponse(BaseModel):
    items: list[ArtifactResponse]
