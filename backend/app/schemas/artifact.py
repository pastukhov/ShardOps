import uuid

from pydantic import BaseModel, Field

from app.models.enums import ArtifactType
from app.schemas.common import TimestampedResponse


class ArtifactCreate(BaseModel):
    artifact_type: ArtifactType
    name: str
    uri: str | None = None
    summary: str | None = None
    content_text: str | None = None
    metadata_json: dict = Field(default_factory=dict)


class ArtifactResponse(TimestampedResponse):
    task_id: uuid.UUID
    artifact_type: ArtifactType
    name: str
    uri: str | None = None
    summary: str | None = None
    content_text: str | None = None
    metadata_json: dict


class ArtifactContext(BaseModel):
    id: uuid.UUID
    type: ArtifactType
    summary: str
