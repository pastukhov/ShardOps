import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import (
    ActorType,
    ApprovalStatus,
    ExecutionProfile,
    MemoryCandidateStatus,
    MemoryDirection,
    StepRunStatus,
    TaskRunStatus,
)
from app.schemas.artifact import ArtifactContext, ArtifactCreate
from app.schemas.common import ORMModel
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


class PlanSnapshotResponse(BaseModel):
    original_plan: dict | None = None
    current_plan: dict | None = None
    history: list[dict] = Field(default_factory=list)
    diff: dict = Field(default_factory=dict)


class TaskRunSummary(ORMModel):
    id: uuid.UUID
    run_number: int
    status: TaskRunStatus
    agent_id: uuid.UUID | None = None
    final_outcome: str | None = None
    replan_count: int
    started_at: datetime
    finished_at: datetime | None = None
    trace_summary: dict
    input_payload: dict = Field(default_factory=dict)
    exit_summary: str | None = None
    error_summary: str | None = None
    execution_profile: ExecutionProfile


class StepRunSummary(ORMModel):
    id: uuid.UUID
    step_order: int
    step_type: str
    status: StepRunStatus
    input_summary: str | None = None
    output_summary: str | None = None
    retry_count: int
    started_at: datetime
    finished_at: datetime | None = None
    error_code: str | None = None
    error_message: str | None = None
    requires_human: bool
    suggested_next_action: str | None = None
    tool_names: list[str]
    artifact_ids: list[str]
    result_payload: dict


class TaskRunResponse(TaskRunSummary):
    steps: list[StepRunSummary] = Field(default_factory=list)


class TaskRunListResponse(BaseModel):
    items: list[TaskRunResponse]


class DispatchItemResponse(BaseModel):
    task_id: uuid.UUID
    run_id: uuid.UUID
    agent_id: uuid.UUID


class DispatchResponse(BaseModel):
    dispatched: list[DispatchItemResponse]
    count: int


class ExecutionProfileDescriptor(BaseModel):
    profile: ExecutionProfile
    allowed_actions: dict[str, bool]


class ExecutionProfileListResponse(BaseModel):
    items: list[ExecutionProfileDescriptor]


class AuditEventResponse(ORMModel):
    id: uuid.UUID
    task_id: uuid.UUID
    task_run_id: uuid.UUID | None = None
    step_run_id: uuid.UUID | None = None
    event_type: str
    actor_type: ActorType
    actor_id: str | None = None
    reason: str | None = None
    summary: str | None = None
    payload_json: dict
    created_at: datetime


class AuditEventListResponse(BaseModel):
    items: list[AuditEventResponse]


class MemoryRecordResponse(ORMModel):
    id: uuid.UUID
    task_id: uuid.UUID
    task_run_id: uuid.UUID | None = None
    step_run_id: uuid.UUID | None = None
    direction: MemoryDirection
    external_id: str | None = None
    item_type: str
    statement: str
    confidence: str | None = None
    provenance: str | None = None
    source_ids: list[str]
    artifact_refs: list[str]
    candidate_status: MemoryCandidateStatus | None = None
    evidence_ref: str | None = None
    payload_json: dict
    created_at: datetime


class MemoryReadRequest(BaseModel):
    reason: str
    actor_id: str | None = None
    artifact_refs: list[str] = Field(default_factory=list)
    subtask_context: str | None = None


class MemoryReadResponse(BaseModel):
    items: list[MemoryRecordResponse]


class MemoryStatusRefreshResponse(BaseModel):
    items: list[MemoryRecordResponse]


class TaskContextResponse(BaseModel):
    goal: TaskContextGoal
    task: TaskContextTask
    dependencies: list[dict[str, str | uuid.UUID]]
    artifacts: list[ArtifactContext]
    recent_logs_summary: list[str]
    constraints: list[str]
    approval: ApprovalState
    plans: PlanSnapshotResponse = Field(default_factory=PlanSnapshotResponse)
    memory_used: list[MemoryRecordResponse] = Field(default_factory=list)
    memory_proposed: list[MemoryRecordResponse] = Field(default_factory=list)
    current_run: TaskRunSummary | None = None
    latest_step: StepRunSummary | None = None


class TaskCompleteRequest(BaseModel):
    summary: str
    artifacts: list[ArtifactCreate] = Field(default_factory=list)
    new_tasks: list[TaskCreate] = Field(default_factory=list)
    needs_replan: bool = False


class TaskFailRequest(BaseModel):
    summary: str


class TaskBlockRequest(BaseModel):
    reason: str


class TaskOperatorRequest(BaseModel):
    reason: str
    actor_id: str | None = None


class TaskFinalizeResponse(BaseModel):
    task: TaskResponse
    created_tasks: list[TaskResponse] = Field(default_factory=list)
