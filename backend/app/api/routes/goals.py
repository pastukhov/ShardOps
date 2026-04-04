import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.goal import (
    GoalCreate,
    GoalListResponse,
    GoalResponse,
    GoalStatusResponse,
    PlanRequest,
    PlanResponse,
)
from app.services.goal_service import GoalService
from app.services.planner_service import PlannerService


router = APIRouter(prefix="/goals", tags=["goals"])


@router.post("", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(payload: GoalCreate, db: Session = Depends(get_db_session)) -> GoalResponse:
    return GoalService(db).create_goal(payload)


@router.get("", response_model=GoalListResponse)
def list_goals(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db_session),
) -> GoalListResponse:
    items, total = GoalService(db).list_goals(status=status_filter, limit=limit, offset=offset)
    return GoalListResponse(items=items, total=total)


@router.get("/{goal_id}", response_model=GoalResponse)
def get_goal(goal_id: uuid.UUID, db: Session = Depends(get_db_session)) -> GoalResponse:
    return GoalService(db).get_goal(goal_id)


@router.post("/{goal_id}/pause", response_model=GoalStatusResponse)
def pause_goal(goal_id: uuid.UUID, db: Session = Depends(get_db_session)) -> GoalStatusResponse:
    goal = GoalService(db).pause_goal(goal_id)
    return GoalStatusResponse(id=goal.id, status=goal.status)


@router.post("/{goal_id}/resume", response_model=GoalStatusResponse)
def resume_goal(goal_id: uuid.UUID, db: Session = Depends(get_db_session)) -> GoalStatusResponse:
    goal = GoalService(db).resume_goal(goal_id)
    return GoalStatusResponse(id=goal.id, status=goal.status)


@router.post("/{goal_id}/cancel", response_model=GoalStatusResponse)
def cancel_goal(goal_id: uuid.UUID, db: Session = Depends(get_db_session)) -> GoalStatusResponse:
    goal = GoalService(db).cancel_goal(goal_id)
    return GoalStatusResponse(id=goal.id, status=goal.status)


@router.post("/{goal_id}/plan", response_model=PlanResponse)
def plan_goal(
    goal_id: uuid.UUID,
    payload: PlanRequest,
    db: Session = Depends(get_db_session),
) -> PlanResponse:
    tasks = PlannerService(db).plan_goal(goal_id, [item.model_dump() for item in payload.tasks])
    return PlanResponse(tasks=tasks)
