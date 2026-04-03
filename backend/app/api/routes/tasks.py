import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.task import (
    TaskDecision,
    SubtaskCreate,
    TaskListResponse,
    TaskPlanSnapshotUpdate,
    TaskRejectRequest,
    TaskReviewUpdate,
    TaskResponse,
    TaskUpdate,
    TopLevelTaskCreate,
)
from app.services.task_service import TaskService


router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=TaskListResponse)
def list_tasks(
    goal_id: uuid.UUID | None = Query(default=None),
    project_id: uuid.UUID | None = Query(default=None),
    agent_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    parent_task_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=100, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db_session),
) -> TaskListResponse:
    items, total = TaskService(db).list_tasks(
        goal_id=goal_id,
        project_id=project_id,
        agent_id=agent_id,
        status=status_filter,
        parent_task_id=parent_task_id,
        limit=limit,
        offset=offset,
    )
    return TaskListResponse(items=items, total=total)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TopLevelTaskCreate,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return TaskService(db).create_task(payload)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: uuid.UUID, db: Session = Depends(get_db_session)) -> TaskResponse:
    return TaskService(db).get_task(task_id)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return TaskService(db).update_task(task_id, payload)


@router.post("/{task_id}/retry", response_model=TaskResponse)
def retry_task(task_id: uuid.UUID, db: Session = Depends(get_db_session)) -> TaskResponse:
    return TaskService(db).retry_task(task_id)


@router.post("/{task_id}/cancel", response_model=TaskResponse)
def cancel_task(task_id: uuid.UUID, db: Session = Depends(get_db_session)) -> TaskResponse:
    return TaskService(db).cancel_task(task_id)


@router.post("/{task_id}/approve", response_model=TaskResponse)
def approve_task(
    task_id: uuid.UUID,
    payload: TaskDecision,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return TaskService(db).approve_task(task_id, payload.note)


@router.post("/{task_id}/reject", response_model=TaskResponse)
def reject_task(
    task_id: uuid.UUID,
    payload: TaskRejectRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return TaskService(db).reject_task(task_id, payload.reason)


@router.post("/{task_id}/review", response_model=TaskResponse)
def review_task(
    task_id: uuid.UUID,
    payload: TaskReviewUpdate,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return TaskService(db).review_task(task_id, payload)


@router.post("/{task_id}/plan-snapshot", response_model=TaskResponse)
def update_plan_snapshot(
    task_id: uuid.UUID,
    payload: TaskPlanSnapshotUpdate,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return TaskService(db).update_plan_snapshot(task_id, payload)


@router.post(
    "/{task_id}/subtasks",
    response_model=list[TaskResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_subtasks(
    task_id: uuid.UUID,
    payload: list[SubtaskCreate],
    db: Session = Depends(get_db_session),
) -> list[TaskResponse]:
    return TaskService(db).create_subtasks(task_id, payload)
