import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import RepositoryStatus
from app.schemas.common import ORMModel, TimestampedResponse


class RepositoryCreate(BaseModel):
    project_id: uuid.UUID
    name: str = Field(..., max_length=255)
    provider_type: str = Field(default="local", max_length=64)
    remote_url: str = Field(..., max_length=1024)
    default_branch: str = Field(default="main", max_length=255)
    auth_mode_metadata: dict = Field(default_factory=dict)
    local_cache_path: str | None = Field(default=None, max_length=1024)
    notes: str | None = None


class RepositoryUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    provider_type: str | None = Field(default=None, max_length=64)
    remote_url: str | None = Field(default=None, max_length=1024)
    default_branch: str | None = Field(default=None, max_length=255)
    auth_mode_metadata: dict | None = None
    local_cache_path: str | None = Field(default=None, max_length=1024)
    status: RepositoryStatus | None = None
    last_accessed_at: datetime | None = None
    notes: str | None = None


class RepositoryCheckResponse(BaseModel):
    repository_id: uuid.UUID
    accessible: bool
    detail: str


class RepositoryResponse(TimestampedResponse):
    project_id: uuid.UUID
    name: str
    provider_type: str
    remote_url: str
    default_branch: str
    auth_mode_metadata: dict
    local_cache_path: str | None = None
    status: RepositoryStatus
    last_accessed_at: datetime | None = None
    notes: str | None = None


class RepositoryListResponse(ORMModel):
    items: list[RepositoryResponse]
    total: int
