import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.agent import Agent, default_capabilities
from app.models.enums import AgentStatus
from app.schemas.agent import AgentCreate, AgentUpdate


class AgentService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_agents(self) -> tuple[list[Agent], int]:
        items = list(self.db.scalars(select(Agent).order_by(Agent.created_at.desc())).all())
        total = self.db.scalar(select(func.count()).select_from(Agent)) or 0
        return items, total

    def get_agent(self, agent_id: uuid.UUID) -> Agent:
        agent = self.db.get(Agent, agent_id)
        if agent is None:
            raise NotFoundError(f"Agent {agent_id} not found")
        return agent

    def create_agent(self, payload: AgentCreate) -> Agent:
        data = payload.model_dump()
        data["capabilities"] = {**default_capabilities(), **(data.get("capabilities") or {})}
        agent = Agent(**data)
        if agent.status in {AgentStatus.ONLINE, AgentStatus.BUSY} and agent.last_seen_at is None:
            agent.last_seen_at = datetime.now(timezone.utc)
        self.db.add(agent)
        self.db.commit()
        self.db.refresh(agent)
        return agent

    def update_agent(self, agent_id: uuid.UUID, payload: AgentUpdate) -> Agent:
        agent = self.get_agent(agent_id)
        if payload.status is not None:
            agent.status = payload.status
            if payload.status in {AgentStatus.ONLINE, AgentStatus.BUSY}:
                agent.last_seen_at = payload.last_seen_at or datetime.now(timezone.utc)
        if payload.capabilities is not None:
            agent.capabilities = {**default_capabilities(), **payload.capabilities}
        if payload.last_seen_at is not None:
            agent.last_seen_at = payload.last_seen_at
        self.db.commit()
        self.db.refresh(agent)
        return agent
