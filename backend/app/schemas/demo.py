import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import GoalStatus, TaskStatus
from app.schemas.task import TaskResponse


DemoMode = Literal["mixed", "success", "block", "fail"]


class DemoPlanResponse(BaseModel):
    goal_id: uuid.UUID
    goal_status: GoalStatus
    created_tasks: list[TaskResponse]


class DemoExecuteRequest(BaseModel):
    mode: DemoMode = "mixed"
    agent_id: str = Field(default="demo-executor", min_length=1)


class DemoExecuteResponse(BaseModel):
    goal_id: uuid.UUID
    mode: DemoMode
    outcome: Literal["idle", "completed", "blocked", "failed", "approval_blocked"]
    task: TaskResponse | None = None
    created_subtasks: list[TaskResponse] = Field(default_factory=list)
    approval_requested: bool = False
    goal_status: GoalStatus
    queue_remaining: int


class DemoRunRequest(BaseModel):
    mode: DemoMode = "mixed"
    agent_id: str = Field(default="demo-executor", min_length=1)
    max_steps: int = Field(default=5, ge=1, le=25)


class DemoRunResponse(BaseModel):
    goal_id: uuid.UUID
    mode: DemoMode
    steps: list[DemoExecuteResponse]
    idle_reached: bool
    goal_status: GoalStatus
