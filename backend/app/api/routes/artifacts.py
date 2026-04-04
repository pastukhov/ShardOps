import uuid

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.artifact import ArtifactListResponse, ArtifactResponse
from app.services.artifact_service import ArtifactService


router = APIRouter(prefix="/artifacts", tags=["artifacts"])


@router.get("", response_model=ArtifactListResponse)
def list_artifacts(
    project_id: uuid.UUID | None = Query(default=None),
    goal_id: uuid.UUID | None = Query(default=None),
    task_id: uuid.UUID | None = Query(default=None),
    run_id: uuid.UUID | None = Query(default=None),
    repository_id: uuid.UUID | None = Query(default=None),
    workspace_id: uuid.UUID | None = Query(default=None),
    delivery_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> ArtifactListResponse:
    items = ArtifactService(db).list_artifacts(
        project_id=project_id,
        goal_id=goal_id,
        task_id=task_id,
        run_id=run_id,
        repository_id=repository_id,
        workspace_id=workspace_id,
        delivery_id=delivery_id,
    )
    return ArtifactListResponse(items=items)


@router.get("/{artifact_id}", response_model=ArtifactResponse)
def get_artifact(
    artifact_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> ArtifactResponse:
    return ArtifactService(db).get_artifact(artifact_id)


@router.get("/{artifact_id}/content")
def get_artifact_content(
    artifact_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> Response:
    artifact, content = ArtifactService(db).read_artifact_content(artifact_id)
    return Response(content=content, media_type=artifact.mime_type or "application/octet-stream")
