from __future__ import annotations

import json
import logging
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.delivery import Delivery
from app.models.enums import ActorType, DeliveryStatus, DeliveryType
from app.models.repository import Repository
from app.models.runtime import TaskRun
from app.schemas.delivery import DeliveryCreate, DeliveryReviewRequest
from app.services.artifact_service import ArtifactService
from app.services.runtime_service import RuntimeService
from app.services.workspace_service import WorkspaceService


logger = logging.getLogger(__name__)


class DeliveryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.runtime = RuntimeService(db)

    def list_deliveries(
        self,
        *,
        run_id: uuid.UUID | None = None,
        repository_id: uuid.UUID | None = None,
        status: str | None = None,
    ) -> tuple[list[Delivery], int]:
        stmt = select(Delivery).order_by(Delivery.created_at.desc())
        count_stmt = select(func.count()).select_from(Delivery)
        if run_id is not None:
            stmt = stmt.where(Delivery.run_id == run_id)
            count_stmt = count_stmt.where(Delivery.run_id == run_id)
        if repository_id is not None:
            stmt = stmt.where(Delivery.repository_id == repository_id)
            count_stmt = count_stmt.where(Delivery.repository_id == repository_id)
        if status is not None:
            stmt = stmt.where(Delivery.status == status)
            count_stmt = count_stmt.where(Delivery.status == status)
        return list(self.db.scalars(stmt).all()), self.db.scalar(count_stmt) or 0

    def get_delivery(self, delivery_id: uuid.UUID) -> Delivery:
        delivery = self.db.get(Delivery, delivery_id)
        if delivery is None:
            raise NotFoundError(f"Delivery {delivery_id} not found")
        return delivery

    def prepare_delivery(self, payload: DeliveryCreate) -> Delivery:
        run = self.db.get(TaskRun, payload.run_id)
        if run is None:
            raise NotFoundError(f"Run {payload.run_id} not found")

        workspace = WorkspaceService(self.db).get_workspace_for_run(run.id)
        repository = None
        if payload.repository_id is not None:
            repository = self.db.get(Repository, payload.repository_id)
        elif workspace is not None:
            repository = workspace.repository
        if repository is None:
            raise NotFoundError("Repository for delivery preparation not found")

        changed_files_summary = payload.changed_files_summary
        if not changed_files_summary:
            artifacts = ArtifactService(self.db).list_artifacts(run_id=run.id)
            for artifact in artifacts:
                if artifact.artifact_type.value == "changed_files_json" and artifact.content_text:
                    changed_files_summary = json.loads(artifact.content_text)
                    break

        commit_sha = payload.commit_sha
        branch_name = payload.branch_name or (workspace.branch_name if workspace else None)
        if commit_sha is None:
            artifacts = ArtifactService(self.db).list_artifacts(run_id=run.id)
            for artifact in artifacts:
                if artifact.artifact_type.value == "commit_metadata_json" and artifact.content_text:
                    commit_sha = json.loads(artifact.content_text).get("commit_sha")
                    if branch_name is None:
                        branch_name = json.loads(artifact.content_text).get("branch_name")
                    break

        delivery = Delivery(
            run_id=run.id,
            repository_id=repository.id,
            branch_name=branch_name or "",
            commit_sha=commit_sha,
            delivery_type=payload.delivery_type,
            status=DeliveryStatus.PREPARED,
            target_ref=payload.target_ref,
            summary=payload.summary,
            changed_files_summary=changed_files_summary,
            review_notes=payload.review_notes,
        )
        self.db.add(delivery)
        self.db.flush()

        manifest = {
            "delivery_id": str(delivery.id),
            "run_id": str(run.id),
            "repository_id": str(repository.id),
            "branch_name": delivery.branch_name,
            "commit_sha": delivery.commit_sha,
            "delivery_type": delivery.delivery_type.value,
            "target_ref": delivery.target_ref,
            "summary": delivery.summary,
            "changed_files_summary": delivery.changed_files_summary,
            "review_notes": delivery.review_notes,
        }
        ArtifactService(self.db).store_artifact(
            run_id=run.id,
            task_id=run.task_id,
            artifact_type=DeliveryTypeArtifactAdapter.delivery_manifest(),
            name="delivery-manifest.json",
            content=json.dumps(manifest, indent=2),
            mime_type="application/json",
            summary="Prepared delivery manifest",
            repository_id=repository.id,
            workspace_id=workspace.id if workspace else None,
            delivery_id=delivery.id,
        )
        self.runtime.log_event(
            task_id=run.task_id,
            task_run_id=run.id,
            event_type="delivery_prepared",
            actor_type=ActorType.SYSTEM,
            summary=f"Delivery {delivery.id} prepared",
            payload_json={
                "delivery_id": str(delivery.id),
                "delivery_type": delivery.delivery_type.value,
                "target_ref": delivery.target_ref,
            },
        )
        logger.info(
            "delivery prepared",
            extra={
                "delivery_id": str(delivery.id),
                "repository_id": str(repository.id),
                "workspace_id": str(workspace.id) if workspace else None,
                "run_id": str(run.id),
                "task_id": str(run.task_id),
                "branch_name": delivery.branch_name,
            },
        )
        self.db.commit()
        self.db.refresh(delivery)
        return delivery

    def mark_reviewed(self, delivery_id: uuid.UUID, payload: DeliveryReviewRequest) -> Delivery:
        delivery = self.get_delivery(delivery_id)
        delivery.status = DeliveryStatus.REVIEWED
        if payload.review_notes is not None:
            delivery.review_notes = payload.review_notes
        self._log_transition(delivery, "delivery_reviewed")
        self.db.commit()
        self.db.refresh(delivery)
        return delivery

    def approve_delivery(self, delivery_id: uuid.UUID, payload: DeliveryReviewRequest) -> Delivery:
        delivery = self.get_delivery(delivery_id)
        delivery.status = DeliveryStatus.APPROVED
        if payload.review_notes is not None:
            delivery.review_notes = payload.review_notes
        self._log_transition(delivery, "delivery_approved")
        self.db.commit()
        self.db.refresh(delivery)
        return delivery

    def reject_delivery(self, delivery_id: uuid.UUID, payload: DeliveryReviewRequest) -> Delivery:
        delivery = self.get_delivery(delivery_id)
        delivery.status = DeliveryStatus.REJECTED
        if payload.review_notes is not None:
            delivery.review_notes = payload.review_notes
        self._log_transition(delivery, "delivery_rejected")
        self.db.commit()
        self.db.refresh(delivery)
        return delivery

    def _log_transition(self, delivery: Delivery, event_type: str) -> None:
        self.runtime.log_event(
            task_id=delivery.run.task_id,
            task_run_id=delivery.run_id,
            event_type=event_type,
            actor_type=ActorType.SYSTEM,
            summary=f"Delivery {delivery.id} marked {delivery.status.value}",
            payload_json={"delivery_id": str(delivery.id), "status": delivery.status.value},
        )
        logger.info(
            "delivery transition",
            extra={
                "delivery_id": str(delivery.id),
                "repository_id": str(delivery.repository_id),
                "run_id": str(delivery.run_id),
                "task_id": str(delivery.run.task_id),
                "branch_name": delivery.branch_name,
            },
        )


class DeliveryTypeArtifactAdapter:
    @staticmethod
    def delivery_manifest():
        from app.models.enums import ArtifactType

        return ArtifactType.DELIVERY_MANIFEST
