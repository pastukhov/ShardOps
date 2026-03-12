import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class TimestampedResponse(ORMModel):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class MetadataPayload(BaseModel):
    metadata_json: dict = Field(default_factory=dict)
