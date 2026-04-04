import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.approval_request import ApprovalRequest
from app.models.enums import ActorType, ApprovalStatus, TaskStatus
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.approval import ApprovalRequestCreate
from app.services.runtime_service import RuntimeService


class ApprovalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.approvals = ApprovalRepository(db)
        self.tasks = TaskRepository(db)
        self.runtime = RuntimeService(db)

    def create_request(self, task_id: uuid.UUID, payload: ApprovalRequestCreate) -> ApprovalRequest:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        task.needs_approval = True
        task.approval_status = ApprovalStatus.PENDING
        task.blocked_reason = payload.reason
        self.runtime.transition_task(
            task,
            to_status=TaskStatus.BLOCKED,
            actor_type=ActorType.SYSTEM,
            actor_id=None,
            reason="approval requested",
            summary=payload.reason,
        )
        request = ApprovalRequest(
            task_id=task_id,
            reason=payload.reason,
            requested_action=payload.requested_action,
            status=ApprovalStatus.PENDING,
        )
        self.approvals.create(request)
        self.runtime.log_event(
            task_id=task.id,
            event_type="approval_requested",
            actor_type=ActorType.SYSTEM,
            summary=payload.requested_action,
            payload_json={"approval_status": request.status.value},
        )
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
            if task.status == TaskStatus.BLOCKED:
                task.blocked_reason = None
                self.runtime.transition_task(
                    task,
                    to_status=TaskStatus.READY,
                    actor_type=ActorType.HUMAN,
                    actor_id=resolved_by,
                    reason="approval approved",
                )
            self.runtime.log_event(
                task_id=task.id,
                event_type="approval_approved",
                actor_type=ActorType.HUMAN,
                actor_id=resolved_by,
                summary=request.requested_action,
            )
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
            if task.status == TaskStatus.BLOCKED:
                self.runtime.transition_task(
                    task,
                    to_status=TaskStatus.BLOCKED,
                    actor_type=ActorType.HUMAN,
                    actor_id=resolved_by,
                    reason="approval rejected",
                )
                task.blocked_reason = request.reason
            self.runtime.log_event(
                task_id=task.id,
                event_type="approval_rejected",
                actor_type=ActorType.HUMAN,
                actor_id=resolved_by,
                summary=request.reason,
            )
        self.db.commit()
        self.db.refresh(request)
        return request
