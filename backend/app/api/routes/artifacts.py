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
    task_id: uuid.UUID | None = Query(default=None),
    run_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> ArtifactListResponse:
    items = ArtifactService(db).list_artifacts(task_id=task_id, run_id=run_id)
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
