import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.agent import default_capabilities
from app.models.enums import AgentStatus, AgentType
from app.schemas.common import ORMModel


class AgentCreate(BaseModel):
    name: str = Field(..., max_length=255)
    agent_type: AgentType
    status: AgentStatus = AgentStatus.OFFLINE
    capabilities: dict = Field(default_factory=default_capabilities)


class AgentUpdate(BaseModel):
    status: AgentStatus | None = None
    capabilities: dict | None = None
    last_seen_at: datetime | None = None


class AgentResponse(ORMModel):
    id: uuid.UUID
    name: str
    agent_type: AgentType
    status: AgentStatus
    capabilities: dict
    last_seen_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AgentListResponse(ORMModel):
    items: list[AgentResponse]
    total: int
