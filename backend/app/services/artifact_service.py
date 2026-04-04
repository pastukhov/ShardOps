from __future__ import annotations

import mimetypes
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.artifact import Artifact
from app.models.enums import ArtifactType
from app.models.task import Task


ARTIFACT_STORAGE_ROOT = Path("data/artifacts")
MAX_ARTIFACT_BYTES = 1_000_000


class ArtifactService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_artifacts(
        self,
        *,
        project_id: uuid.UUID | None = None,
        goal_id: uuid.UUID | None = None,
        task_id: uuid.UUID | None = None,
        run_id: uuid.UUID | None = None,
        repository_id: uuid.UUID | None = None,
        workspace_id: uuid.UUID | None = None,
        delivery_id: uuid.UUID | None = None,
    ) -> list[Artifact]:
        stmt = select(Artifact).order_by(Artifact.created_at.desc())
        if project_id is not None:
            stmt = stmt.where(Artifact.project_id == project_id)
        if goal_id is not None:
            stmt = stmt.where(Artifact.goal_id == goal_id)
        if task_id is not None:
            stmt = stmt.where(Artifact.task_id == task_id)
        if run_id is not None:
            stmt = stmt.where(Artifact.run_id == run_id)
        if repository_id is not None:
            stmt = stmt.where(Artifact.repository_id == repository_id)
        if workspace_id is not None:
            stmt = stmt.where(Artifact.workspace_id == workspace_id)
        if delivery_id is not None:
            stmt = stmt.where(Artifact.delivery_id == delivery_id)
        return list(self.db.scalars(stmt).all())

    def get_artifact(self, artifact_id: uuid.UUID) -> Artifact:
        artifact = self.db.get(Artifact, artifact_id)
        if artifact is None:
            raise NotFoundError(f"Artifact {artifact_id} not found")
        return artifact

    def store_artifact(
        self,
        *,
        run_id: uuid.UUID | None,
        task_id: uuid.UUID,
        artifact_type: ArtifactType,
        name: str,
        content: bytes | str,
        mime_type: str | None = None,
        summary: str | None = None,
        project_id: uuid.UUID | None = None,
        goal_id: uuid.UUID | None = None,
        repository_id: uuid.UUID | None = None,
        workspace_id: uuid.UUID | None = None,
        delivery_id: uuid.UUID | None = None,
        metadata_json: dict | None = None,
    ) -> Artifact:
        safe_name = Path(name).name
        if safe_name != name:
            raise ValidationError("Artifact name contains invalid path segments")
        raw_content = content.encode("utf-8") if isinstance(content, str) else content
        if len(raw_content) > MAX_ARTIFACT_BYTES:
            raise ValidationError("Artifact exceeds maximum allowed size")

        guessed_mime = mime_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
        artifact_id = uuid.uuid4()
        storage_dir = ARTIFACT_STORAGE_ROOT / (str(run_id) if run_id else str(task_id))
        storage_dir.mkdir(parents=True, exist_ok=True)
        file_path = storage_dir / str(artifact_id)
        file_path.write_bytes(raw_content)
        task = self.db.get(Task, task_id)

        artifact = Artifact(
            id=artifact_id,
            project_id=project_id or (task.project_id if task else None),
            goal_id=goal_id or (task.goal_id if task else None),
            task_id=task_id,
            run_id=run_id,
            repository_id=repository_id,
            workspace_id=workspace_id,
            delivery_id=delivery_id,
            artifact_type=artifact_type,
            name=safe_name,
            uri=str(file_path),
            mime_type=guessed_mime,
            size=len(raw_content),
            summary=summary,
            content_text=content if isinstance(content, str) and guessed_mime.startswith(("text/", "application/json")) else None,
            metadata_json={"storage": "filesystem", **(metadata_json or {})},
        )
        self.db.add(artifact)
        self.db.flush()
        return artifact

    def read_artifact_content(self, artifact_id: uuid.UUID) -> tuple[Artifact, bytes]:
        artifact = self.get_artifact(artifact_id)
        if artifact.uri:
            path = Path(artifact.uri)
            if path.exists():
                return artifact, path.read_bytes()
        if artifact.content_text is not None:
            return artifact, artifact.content_text.encode("utf-8")
        raise NotFoundError(f"Artifact content for {artifact_id} not found")
