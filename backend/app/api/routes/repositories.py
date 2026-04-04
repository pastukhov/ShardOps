import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.repository import (
    RepositoryCheckResponse,
    RepositoryCreate,
    RepositoryListResponse,
    RepositoryResponse,
    RepositoryUpdate,
)
from app.services.repository_service import RepositoryService


router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.get("", response_model=RepositoryListResponse)
def list_repositories(
    project_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db_session),
) -> RepositoryListResponse:
    items, total = RepositoryService(db).list_repositories(
        project_id=project_id,
        status=status_filter,
    )
    return RepositoryListResponse(items=items, total=total)


@router.get("/{repository_id}", response_model=RepositoryResponse)
def get_repository(
    repository_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> RepositoryResponse:
    return RepositoryService(db).get_repository(repository_id)


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
def create_repository(
    payload: RepositoryCreate,
    db: Session = Depends(get_db_session),
) -> RepositoryResponse:
    return RepositoryService(db).create_repository(payload)


@router.patch("/{repository_id}", response_model=RepositoryResponse)
def update_repository(
    repository_id: uuid.UUID,
    payload: RepositoryUpdate,
    db: Session = Depends(get_db_session),
) -> RepositoryResponse:
    return RepositoryService(db).update_repository(repository_id, payload)


@router.post("/{repository_id}/check", response_model=RepositoryCheckResponse)
def check_repository(
    repository_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> RepositoryCheckResponse:
    accessible, detail = RepositoryService(db).check_repository_access(repository_id)
    return RepositoryCheckResponse(
        repository_id=repository_id,
        accessible=accessible,
        detail=detail,
    )
