import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_request_language
from app.schemas.demo import DemoExecuteRequest, DemoExecuteResponse, DemoPlanResponse, DemoRunRequest, DemoRunResponse
from app.services.demo_service import DemoService


router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/goals/{goal_id}/plan", response_model=DemoPlanResponse)
def plan_goal(
    goal_id: uuid.UUID,
    db: Session = Depends(get_db_session),
    language: str = Depends(get_request_language),
) -> DemoPlanResponse:
    return DemoService(db).plan_goal(goal_id, language=language)


@router.post("/goals/{goal_id}/execute-step", response_model=DemoExecuteResponse)
def execute_step(
    goal_id: uuid.UUID,
    payload: DemoExecuteRequest,
    db: Session = Depends(get_db_session),
    language: str = Depends(get_request_language),
) -> DemoExecuteResponse:
    return DemoService(db).execute_next(goal_id, mode=payload.mode, agent_id=payload.agent_id, language=language)


@router.post("/goals/{goal_id}/run", response_model=DemoRunResponse)
def run_goal(
    goal_id: uuid.UUID,
    payload: DemoRunRequest,
    db: Session = Depends(get_db_session),
    language: str = Depends(get_request_language),
) -> DemoRunResponse:
    return DemoService(db).run_goal(
        goal_id,
        mode=payload.mode,
        agent_id=payload.agent_id,
        max_steps=payload.max_steps,
        language=language,
    )
