import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.workspace import (
    WorkspaceCleanupResult,
    WorkspaceCreate,
    WorkspaceListResponse,
    WorkspaceResponse,
    WorkspaceRetainRequest,
    WorkspaceUpdate,
)
from app.services.workspace_service import WorkspaceService


router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=WorkspaceListResponse)
def list_workspaces(
    run_id: uuid.UUID | None = Query(default=None),
    repository_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db_session),
) -> WorkspaceListResponse:
    items, total = WorkspaceService(db).list_workspaces(
        run_id=run_id,
        repository_id=repository_id,
        status=status_filter,
    )
    return WorkspaceListResponse(items=items, total=total)


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> WorkspaceResponse:
    return WorkspaceService(db).get_workspace(workspace_id)


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    db: Session = Depends(get_db_session),
) -> WorkspaceResponse:
    return WorkspaceService(db).create_workspace(payload)


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
    db: Session = Depends(get_db_session),
) -> WorkspaceResponse:
    return WorkspaceService(db).update_workspace(workspace_id, payload)


@router.post("/{workspace_id}/retain", response_model=WorkspaceResponse)
def retain_workspace(
    workspace_id: uuid.UUID,
    payload: WorkspaceRetainRequest,
    db: Session = Depends(get_db_session),
) -> WorkspaceResponse:
    return WorkspaceService(db).mark_retained(workspace_id, payload)


@router.post("/{workspace_id}/cleanup", response_model=WorkspaceResponse)
def cleanup_workspace(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> WorkspaceResponse:
    return WorkspaceService(db).request_cleanup(workspace_id)


@router.post("/{workspace_id}/cleanup/execute", response_model=WorkspaceCleanupResult)
def execute_workspace_cleanup(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> WorkspaceCleanupResult:
    return WorkspaceService(db).execute_cleanup(workspace_id)
