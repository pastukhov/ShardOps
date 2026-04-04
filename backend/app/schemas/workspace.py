import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import WorkspaceCleanupState, WorkspaceRetentionPolicy, WorkspaceStatus
from app.schemas.common import ORMModel, TimestampedResponse


class WorkspaceCreate(BaseModel):
    run_id: uuid.UUID
    repository_id: uuid.UUID
    path: str | None = Field(default=None, max_length=1024)
    base_revision: str | None = Field(default=None, max_length=255)
    branch_name: str | None = Field(default=None, max_length=255)
    status: WorkspaceStatus = WorkspaceStatus.READY
    retention_policy: WorkspaceRetentionPolicy = WorkspaceRetentionPolicy.DELETE_ON_COMPLETION
    metadata_summary: str | None = None


class WorkspaceUpdate(BaseModel):
    status: WorkspaceStatus | None = None
    path: str | None = Field(default=None, max_length=1024)
    base_revision: str | None = Field(default=None, max_length=255)
    branch_name: str | None = Field(default=None, max_length=255)
    retention_policy: WorkspaceRetentionPolicy | None = None
    cleanup_state: WorkspaceCleanupState | None = None
    metadata_summary: str | None = None
    last_used_at: datetime | None = None


class WorkspaceResponse(TimestampedResponse):
    run_id: uuid.UUID
    repository_id: uuid.UUID
    path: str
    base_revision: str | None = None
    branch_name: str | None = None
    status: WorkspaceStatus
    last_used_at: datetime | None = None
    retention_policy: WorkspaceRetentionPolicy
    cleanup_state: WorkspaceCleanupState
    cleanup_requested_at: datetime | None = None
    cleanup_completed_at: datetime | None = None
    metadata_summary: str | None = None


class WorkspaceListResponse(ORMModel):
    items: list[WorkspaceResponse]
    total: int


class WorkspaceRetainRequest(BaseModel):
    retention_policy: WorkspaceRetentionPolicy = WorkspaceRetentionPolicy.RETAIN


class WorkspaceCleanupResult(WorkspaceResponse):
    cleanup_deleted_path: bool = False
