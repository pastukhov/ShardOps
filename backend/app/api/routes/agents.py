import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.agent import AgentCreate, AgentListResponse, AgentResponse, AgentUpdate
from app.services.agent_service import AgentService


router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=AgentListResponse)
def list_agents(db: Session = Depends(get_db_session)) -> AgentListResponse:
    items, total = AgentService(db).list_agents()
    return AgentListResponse(items=items, total=total)


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: uuid.UUID, db: Session = Depends(get_db_session)) -> AgentResponse:
    return AgentService(db).get_agent(agent_id)


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db_session)) -> AgentResponse:
    return AgentService(db).create_agent(payload)


@router.patch("/{agent_id}", response_model=AgentResponse)
def update_agent(
    agent_id: uuid.UUID,
    payload: AgentUpdate,
    db: Session = Depends(get_db_session),
) -> AgentResponse:
    return AgentService(db).update_agent(agent_id, payload)
