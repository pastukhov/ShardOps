import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.approval import (
    ApprovalDecision,
    ApprovalListResponse,
    ApprovalRequestCreate,
    ApprovalRequestResponse,
)
from app.services.approval_service import ApprovalService


router = APIRouter(tags=["approvals"])


@router.post(
    "/tasks/{task_id}/approval-request",
    response_model=ApprovalRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_approval_request(
    task_id: uuid.UUID,
    payload: ApprovalRequestCreate,
    db: Session = Depends(get_db_session),
) -> ApprovalRequestResponse:
    return ApprovalService(db).create_request(task_id, payload)


@router.get("/approval-requests", response_model=ApprovalListResponse)
def list_approval_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db_session),
) -> ApprovalListResponse:
    items, total = ApprovalService(db).list_requests(
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    return ApprovalListResponse(items=items, total=total)


@router.post("/approval-requests/{approval_id}/approve", response_model=ApprovalRequestResponse)
def approve_request(
    approval_id: uuid.UUID,
    payload: ApprovalDecision,
    db: Session = Depends(get_db_session),
) -> ApprovalRequestResponse:
    return ApprovalService(db).approve(approval_id, resolved_by=payload.resolved_by)


@router.post("/approval-requests/{approval_id}/reject", response_model=ApprovalRequestResponse)
def reject_request(
    approval_id: uuid.UUID,
    payload: ApprovalDecision,
    db: Session = Depends(get_db_session),
) -> ApprovalRequestResponse:
    return ApprovalService(db).reject(approval_id, resolved_by=payload.resolved_by)
