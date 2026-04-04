import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import DeliveryStatus, DeliveryType
from app.schemas.common import ORMModel, TimestampedResponse


class DeliveryCreate(BaseModel):
    run_id: uuid.UUID
    repository_id: uuid.UUID | None = None
    branch_name: str | None = Field(default=None, max_length=255)
    commit_sha: str | None = Field(default=None, max_length=255)
    delivery_type: DeliveryType = DeliveryType.BRANCH_ONLY
    target_ref: str | None = Field(default=None, max_length=255)
    summary: str | None = None
    changed_files_summary: dict = Field(default_factory=dict)
    review_notes: str | None = None


class DeliveryReviewRequest(BaseModel):
    review_notes: str | None = None


class DeliveryResponse(TimestampedResponse):
    run_id: uuid.UUID
    repository_id: uuid.UUID
    branch_name: str
    commit_sha: str | None = None
    delivery_type: DeliveryType
    status: DeliveryStatus
    target_ref: str | None = None
    summary: str | None = None
    changed_files_summary: dict
    review_notes: str | None = None


class DeliveryListResponse(ORMModel):
    items: list[DeliveryResponse]
    total: int
