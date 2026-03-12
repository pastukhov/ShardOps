import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.approval_request import ApprovalRequest
from app.models.enums import ApprovalStatus
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.approval import ApprovalRequestCreate


class ApprovalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.approvals = ApprovalRepository(db)
        self.tasks = TaskRepository(db)

    def create_request(self, task_id: uuid.UUID, payload: ApprovalRequestCreate) -> ApprovalRequest:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        task.needs_approval = True
        task.approval_status = ApprovalStatus.PENDING
        request = ApprovalRequest(
            task_id=task_id,
            reason=payload.reason,
            requested_action=payload.requested_action,
            status=ApprovalStatus.PENDING,
        )
        self.approvals.create(request)
        self.db.commit()
        self.db.refresh(request)
        return request

    def list_requests(self, *, status: str | None, limit: int, offset: int) -> tuple[list[ApprovalRequest], int]:
        return self.approvals.list(status=status, limit=limit, offset=offset)

    def approve(self, approval_id: uuid.UUID, *, resolved_by: str | None) -> ApprovalRequest:
        request = self.approvals.get(approval_id)
        if request is None:
            raise NotFoundError(f"Approval request {approval_id} not found")
        if request.status != ApprovalStatus.PENDING:
            raise ConflictError("Approval request already resolved")
        request.status = ApprovalStatus.APPROVED
        request.resolved_at = datetime.now(timezone.utc)
        request.resolved_by = resolved_by
        task = self.tasks.get(request.task_id)
        if task:
            task.needs_approval = False
            task.approval_status = ApprovalStatus.APPROVED
        self.db.commit()
        self.db.refresh(request)
        return request

    def reject(self, approval_id: uuid.UUID, *, resolved_by: str | None) -> ApprovalRequest:
        request = self.approvals.get(approval_id)
        if request is None:
            raise NotFoundError(f"Approval request {approval_id} not found")
        if request.status != ApprovalStatus.PENDING:
            raise ConflictError("Approval request already resolved")
        request.status = ApprovalStatus.REJECTED
        request.resolved_at = datetime.now(timezone.utc)
        request.resolved_by = resolved_by
        task = self.tasks.get(request.task_id)
        if task:
            task.approval_status = ApprovalStatus.REJECTED
        self.db.commit()
        self.db.refresh(request)
        return request
