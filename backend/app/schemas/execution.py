import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import ApprovalStatus, TaskStatus
from app.schemas.artifact import ArtifactContext, ArtifactCreate
from app.schemas.task import TaskCreate, TaskResponse


class NextTaskRequest(BaseModel):
    agent_id: str


class NextTaskResponse(BaseModel):
    task_id: uuid.UUID | None = None
    lease_until: datetime | None = None


class TaskContextGoal(BaseModel):
    id: uuid.UUID
    title: str
    summary: str


class TaskContextTask(BaseModel):
    id: uuid.UUID
    title: str
    description: str


class ApprovalState(BaseModel):
    needs_approval: bool
    status: ApprovalStatus | None = None


class TaskContextResponse(BaseModel):
    goal: TaskContextGoal
    task: TaskContextTask
    dependencies: list[dict[str, str | uuid.UUID]]
    artifacts: list[ArtifactContext]
    recent_logs_summary: list[str]
    constraints: list[str]
    approval: ApprovalState


class TaskCompleteRequest(BaseModel):
    summary: str
    artifacts: list[ArtifactCreate] = Field(default_factory=list)
    new_tasks: list[TaskCreate] = Field(default_factory=list)
    needs_replan: bool = False


class TaskFailRequest(BaseModel):
    summary: str


class TaskBlockRequest(BaseModel):
    reason: str


class TaskFinalizeResponse(BaseModel):
    task: TaskResponse
    created_tasks: list[TaskResponse] = Field(default_factory=list)
