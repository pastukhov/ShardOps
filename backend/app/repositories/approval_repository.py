import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.approval_request import ApprovalRequest


class ApprovalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, approval_request: ApprovalRequest) -> ApprovalRequest:
        self.db.add(approval_request)
        self.db.flush()
        self.db.refresh(approval_request)
        return approval_request

    def get(self, approval_id: uuid.UUID) -> ApprovalRequest | None:
        return self.db.get(ApprovalRequest, approval_id)

    def list(self, *, status: str | None, limit: int, offset: int) -> tuple[list[ApprovalRequest], int]:
        stmt = select(ApprovalRequest).order_by(ApprovalRequest.created_at.desc())
        count_stmt = select(func.count()).select_from(ApprovalRequest)
        if status:
            stmt = stmt.where(ApprovalRequest.status == status)
            count_stmt = count_stmt.where(ApprovalRequest.status == status)
        items = self.db.scalars(stmt.limit(limit).offset(offset)).all()
        total = self.db.scalar(count_stmt) or 0
        return items, total
