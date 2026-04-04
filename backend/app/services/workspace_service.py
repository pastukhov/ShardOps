import uuid
from datetime import datetime, timezone
from pathlib import Path
import json
import logging
import shutil

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.enums import ActorType
from app.models.enums import (
    ArtifactType,
    WorkspaceCleanupState,
    WorkspaceRetentionPolicy,
    WorkspaceStatus,
)
from app.models.repository import Repository
from app.models.runtime import TaskRun
from app.models.workspace import Workspace
from app.schemas.workspace import (
    WorkspaceCleanupResult,
    WorkspaceCreate,
    WorkspaceResponse,
    WorkspaceRetainRequest,
    WorkspaceUpdate,
)
from app.services.artifact_service import ArtifactService
from app.services.runtime_service import RuntimeService


logger = logging.getLogger(__name__)

ALLOWED_WORKSPACE_TRANSITIONS: dict[WorkspaceStatus, set[WorkspaceStatus]] = {
    WorkspaceStatus.PENDING: {WorkspaceStatus.READY, WorkspaceStatus.CLEANUP_PENDING},
    WorkspaceStatus.READY: {WorkspaceStatus.ACTIVE, WorkspaceStatus.CLEANUP_PENDING},
    WorkspaceStatus.ACTIVE: {WorkspaceStatus.COMPLETED, WorkspaceStatus.CLEANUP_PENDING},
    WorkspaceStatus.COMPLETED: {WorkspaceStatus.CLEANUP_PENDING},
    WorkspaceStatus.CLEANUP_PENDING: {WorkspaceStatus.CLEANED},
    WorkspaceStatus.CLEANED: set(),
}


class WorkspaceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.runtime = RuntimeService(db)

    def list_workspaces(
        self,
        *,
        run_id: uuid.UUID | None = None,
        repository_id: uuid.UUID | None = None,
        status: str | None = None,
    ) -> tuple[list[Workspace], int]:
        statement = select(Workspace).order_by(Workspace.created_at.desc())
        count_statement = select(func.count()).select_from(Workspace)
        if run_id is not None:
            statement = statement.where(Workspace.run_id == run_id)
            count_statement = count_statement.where(Workspace.run_id == run_id)
        if repository_id is not None:
            statement = statement.where(Workspace.repository_id == repository_id)
            count_statement = count_statement.where(Workspace.repository_id == repository_id)
        if status is not None:
            statement = statement.where(Workspace.status == status)
            count_statement = count_statement.where(Workspace.status == status)
        items = list(self.db.scalars(statement).all())
        total = self.db.scalar(count_statement) or 0
        return items, total

    def get_workspace(self, workspace_id: uuid.UUID) -> Workspace:
        workspace = self.db.get(Workspace, workspace_id)
        if workspace is None:
            raise NotFoundError(f"Workspace {workspace_id} not found")
        return workspace

    def get_workspace_for_run(self, run_id: uuid.UUID) -> Workspace | None:
        return self.db.scalar(select(Workspace).where(Workspace.run_id == run_id))

    def create_workspace(self, payload: WorkspaceCreate) -> Workspace:
        task_run = self.db.get(TaskRun, payload.run_id)
        if task_run is None:
            raise NotFoundError(f"Run {payload.run_id} not found")
        if self.db.get(Repository, payload.repository_id) is None:
            raise NotFoundError(f"Repository {payload.repository_id} not found")
        existing = self.db.scalar(select(Workspace).where(Workspace.run_id == payload.run_id))
        if existing is not None:
            raise ConflictError(f"Run {payload.run_id} already has a workspace")
        data = payload.model_dump()
        if not data["path"]:
            data["path"] = str(Path(self.settings.workspace_root) / str(payload.run_id))
        Path(data["path"]).mkdir(parents=True, exist_ok=True)
        workspace = Workspace(**data)
        self.db.add(workspace)
        self.db.flush()
        self.runtime.log_event(
            task_id=task_run.task_id,
            task_run_id=task_run.id,
            event_type="workspace_created",
            actor_type=ActorType.SYSTEM,
            summary=f"Workspace created at {workspace.path}",
            payload_json={
                "workspace_id": str(workspace.id),
                "repository_id": str(workspace.repository_id),
                "status": workspace.status.value,
            },
        )
        self.db.commit()
        self.db.refresh(workspace)
        return workspace

    def update_workspace(self, workspace_id: uuid.UUID, payload: WorkspaceUpdate) -> Workspace:
        workspace = self.get_workspace(workspace_id)
        data = payload.model_dump(exclude_unset=True)
        next_status = data.pop("status", None)
        if next_status is not None:
            self.transition_workspace(workspace, next_status)
        for field, value in data.items():
            setattr(workspace, field, value)
        self.db.commit()
        self.db.refresh(workspace)
        return workspace

    def mark_retained(
        self,
        workspace_id: uuid.UUID,
        payload: WorkspaceRetainRequest | None = None,
    ) -> Workspace:
        workspace = self.get_workspace(workspace_id)
        workspace.retention_policy = (
            payload.retention_policy if payload is not None else WorkspaceRetentionPolicy.RETAIN
        )
        workspace.last_used_at = datetime.now(timezone.utc)
        self.runtime.log_event(
            task_id=workspace.run.task_id,
            task_run_id=workspace.run_id,
            event_type="workspace_retained",
            actor_type=ActorType.SYSTEM,
            summary="Workspace retention updated",
            payload_json={
                "workspace_id": str(workspace.id),
                "retention_policy": workspace.retention_policy.value,
            },
        )
        self.db.commit()
        self.db.refresh(workspace)
        return workspace

    def request_cleanup(self, workspace_id: uuid.UUID) -> Workspace:
        workspace = self.get_workspace(workspace_id)
        if workspace.status == WorkspaceStatus.CLEANED:
            raise ValidationError("Workspace is already cleaned")
        if workspace.retention_policy == WorkspaceRetentionPolicy.RETAIN:
            self.runtime.log_event(
                task_id=workspace.run.task_id,
                task_run_id=workspace.run_id,
                event_type="workspace_cleanup_blocked",
                actor_type=ActorType.SYSTEM,
                reason="retention policy retains the workspace",
                summary="Workspace cleanup blocked",
                payload_json={
                    "workspace_id": str(workspace.id),
                    "retention_policy": workspace.retention_policy.value,
                },
            )
            self.db.commit()
            raise ConflictError("Workspace is retained and cannot be cleaned")
        self.transition_workspace(workspace, WorkspaceStatus.CLEANUP_PENDING)
        workspace.cleanup_state = WorkspaceCleanupState.REQUESTED
        workspace.cleanup_requested_at = datetime.now(timezone.utc)
        self.runtime.log_event(
            task_id=workspace.run.task_id,
            task_run_id=workspace.run_id,
            event_type="workspace_cleanup_requested",
            actor_type=ActorType.SYSTEM,
            summary="Workspace cleanup requested",
            payload_json={"workspace_id": str(workspace.id)},
        )
        self.db.commit()
        self.db.refresh(workspace)
        return workspace

    def execute_cleanup(self, workspace_id: uuid.UUID) -> WorkspaceCleanupResult:
        workspace = self.get_workspace(workspace_id)
        if workspace.retention_policy == WorkspaceRetentionPolicy.RETAIN:
            raise ConflictError("Workspace retention policy prevents cleanup")
        if workspace.status not in {
            WorkspaceStatus.COMPLETED,
            WorkspaceStatus.CLEANUP_PENDING,
        }:
            raise ValidationError("Workspace cleanup can only run after completion")

        workspace_path = Path(workspace.path)
        deleted_path = False
        snapshot_payload = {
            "workspace_id": str(workspace.id),
            "repository_id": str(workspace.repository_id),
            "run_id": str(workspace.run_id),
            "path": workspace.path,
            "base_revision": workspace.base_revision,
            "branch_name": workspace.branch_name,
            "status": workspace.status.value,
            "retention_policy": workspace.retention_policy.value,
            "cleanup_state": workspace.cleanup_state.value,
            "path_exists_before_cleanup": workspace_path.exists(),
            "entries_before_cleanup": sorted(item.name for item in workspace_path.iterdir())
            if workspace_path.exists()
            else [],
        }
        snapshot_artifact = ArtifactService(self.db).store_artifact(
            run_id=workspace.run_id,
            task_id=workspace.run.task_id,
            artifact_type=ArtifactType.WORKSPACE_SNAPSHOT_METADATA,
            name="workspace-cleanup-snapshot.json",
            content=json.dumps(snapshot_payload, indent=2),
            mime_type="application/json",
            summary="Workspace cleanup snapshot metadata",
            repository_id=workspace.repository_id,
            workspace_id=workspace.id,
        )

        workspace.cleanup_state = WorkspaceCleanupState.IN_PROGRESS
        self.runtime.log_event(
            task_id=workspace.run.task_id,
            task_run_id=workspace.run_id,
            event_type="workspace_cleanup_started",
            actor_type=ActorType.SYSTEM,
            summary="Workspace cleanup started",
            payload_json={
                "workspace_id": str(workspace.id),
                "repository_id": str(workspace.repository_id),
                "path": workspace.path,
                "snapshot_artifact_id": str(snapshot_artifact.id),
            },
        )
        self.db.commit()
        self.db.refresh(workspace)
        if workspace_path.exists():
            shutil.rmtree(workspace_path)
            deleted_path = True
        self.transition_workspace(workspace, WorkspaceStatus.CLEANED)
        self.runtime.log_event(
            task_id=workspace.run.task_id,
            task_run_id=workspace.run_id,
            event_type="workspace_cleanup_completed",
            actor_type=ActorType.SYSTEM,
            summary="Workspace cleanup completed",
            payload_json={
                "workspace_id": str(workspace.id),
                "deleted_path": deleted_path,
                "retention_policy": workspace.retention_policy.value,
            },
        )
        logger.info(
            "workspace cleanup completed",
            extra={
                "workspace_id": str(workspace.id),
                "repository_id": str(workspace.repository_id),
                "run_id": str(workspace.run_id),
                "task_id": str(workspace.run.task_id),
                "branch_name": workspace.branch_name,
                "base_revision": workspace.base_revision,
                "deleted_path": deleted_path,
            },
        )
        self.db.commit()
        self.db.refresh(workspace)
        workspace_payload = WorkspaceResponse.model_validate(workspace).model_dump()
        return WorkspaceCleanupResult.model_validate(
            {**workspace_payload, "cleanup_deleted_path": deleted_path}
        )

    def transition_workspace(self, workspace: Workspace, next_status: WorkspaceStatus) -> Workspace:
        allowed = ALLOWED_WORKSPACE_TRANSITIONS[workspace.status]
        if next_status not in allowed and next_status != workspace.status:
            raise ValidationError(
                f"Workspace transition {workspace.status.value} -> {next_status.value} is invalid"
            )
        workspace.status = next_status
        workspace.last_used_at = datetime.now(timezone.utc)
        if next_status == WorkspaceStatus.CLEANED:
            workspace.cleanup_state = WorkspaceCleanupState.COMPLETED
            workspace.cleanup_completed_at = datetime.now(timezone.utc)
        elif next_status == WorkspaceStatus.CLEANUP_PENDING:
            workspace.cleanup_state = WorkspaceCleanupState.REQUESTED
            workspace.cleanup_requested_at = workspace.cleanup_requested_at or datetime.now(
                timezone.utc
            )
        return workspace
