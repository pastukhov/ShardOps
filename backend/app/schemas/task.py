import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import (
    ApprovalStatus,
    GoalAchieved,
    MemoryUsefulness,
    PlanQuality,
    RiskLevel,
    TaskStatus,
    TaskType,
)
from app.schemas.common import ORMModel, TimestampedResponse


class TaskCreate(BaseModel):
    title: str
    description: str
    priority: int = 0
    task_type: TaskType = TaskType.OTHER
    risk_level: RiskLevel = RiskLevel.SAFE
    acceptance_criteria: str | None = None
    depends_on: list[uuid.UUID] = Field(default_factory=list)
    metadata_json: dict = Field(default_factory=dict)


class TopLevelTaskCreate(TaskCreate):
    goal_id: uuid.UUID
    parent_task_id: uuid.UUID | None = None


class SubtaskCreate(TaskCreate):
    parent_task_id: uuid.UUID | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    priority: int | None = None
    status: TaskStatus | None = None


class TaskDecision(BaseModel):
    note: str | None = None


class TaskRejectRequest(BaseModel):
    reason: str


class TaskReviewUpdate(BaseModel):
    goal_achieved: GoalAchieved
    plan_quality: PlanQuality
    memory_usefulness: MemoryUsefulness
    manual_rescue_needed: bool
    unnecessary_subtask_count: int = Field(default=0, ge=0)


class TaskPlanSnapshotUpdate(BaseModel):
    current_plan: dict
    reason: str
    actor_id: str | None = None
    replace_original: bool = False


class TaskResponse(TimestampedResponse):
    goal_id: uuid.UUID
    project_id: uuid.UUID
    parent_task_id: uuid.UUID | None = None
    title: str
    description: str
    status: TaskStatus
    priority: int
    task_type: TaskType
    risk_level: RiskLevel
    assigned_agent_id: uuid.UUID | None = None
    retry_count: int
    max_retries: int
    blocked_reason: str | None = None
    result_summary: str | None = None
    acceptance_criteria: str | None = None
    execution_summary: str | None = None
    context_snapshot: dict | None = None
    original_plan: dict | None = None
    current_plan: dict | None = None
    needs_approval: bool
    approval_status: ApprovalStatus | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    lease_until: datetime | None = None
    goal_achieved: GoalAchieved | None = None
    plan_quality: PlanQuality | None = None
    memory_usefulness: MemoryUsefulness | None = None
    manual_rescue_needed: bool | None = None
    unnecessary_subtask_count: int | None = None
    metadata_json: dict


class TaskListResponse(ORMModel):
    items: list[TaskResponse]
    total: int


class DependencySummary(ORMModel):
    task_id: uuid.UUID
    summary: str
