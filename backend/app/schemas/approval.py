import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import ApprovalStatus
from app.schemas.common import ORMModel, TimestampedResponse


class ApprovalRequestCreate(BaseModel):
    reason: str
    requested_action: str


class ApprovalDecision(BaseModel):
    resolved_by: str | None = None


class ApprovalRequestResponse(TimestampedResponse):
    task_id: uuid.UUID
    reason: str
    requested_action: str
    status: ApprovalStatus
    resolved_at: datetime | None = None
    resolved_by: str | None = None


class ApprovalListResponse(ORMModel):
    items: list[ApprovalRequestResponse]
    total: int
