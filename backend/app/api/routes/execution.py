import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_request_language
from app.schemas.artifact import ArtifactCreate, ArtifactResponse
from app.schemas.execution import (
    AuditEventListResponse,
    DispatchResponse,
    MemoryReadRequest,
    MemoryReadResponse,
    MemoryStatusRefreshResponse,
    NextTaskRequest,
    NextTaskResponse,
    TaskOperatorRequest,
    TaskBlockRequest,
    TaskCompleteRequest,
    TaskContextResponse,
    TaskFailRequest,
    TaskFinalizeResponse,
    TaskRunListResponse,
    TaskRunResponse,
)
from app.schemas.log import LogCreate, LogResponse
from app.schemas.task import TaskResponse
from app.services.execution_service import ExecutionService


router = APIRouter(tags=["execution"])


@router.get("/runs/{run_id}", response_model=TaskRunResponse)
def get_run(run_id: uuid.UUID, db: Session = Depends(get_db_session)) -> TaskRunResponse:
    return ExecutionService(db).get_run(run_id)


@router.get("/runs/{run_id}/events", response_model=AuditEventListResponse)
def get_run_events(
    run_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> AuditEventListResponse:
    return ExecutionService(db).list_run_events(run_id)


@router.post("/runs/{run_id}/execute", response_model=TaskRunResponse)
def execute_run(run_id: uuid.UUID, db: Session = Depends(get_db_session)) -> TaskRunResponse:
    return ExecutionService(db).execute_run(run_id)


@router.post("/executor/next-task", response_model=NextTaskResponse)
def next_task(
    payload: NextTaskRequest,
    db: Session = Depends(get_db_session),
) -> NextTaskResponse:
    task, lease_until = ExecutionService(db).lease_next_task(payload.agent_id)
    if task is None:
        return NextTaskResponse()
    return NextTaskResponse(task_id=task.id, lease_until=lease_until)


@router.get("/tasks/{task_id}/context", response_model=TaskContextResponse)
def get_task_context(
    task_id: uuid.UUID,
    db: Session = Depends(get_db_session),
    language: str = Depends(get_request_language),
) -> TaskContextResponse:
    return ExecutionService(db).get_task_context(task_id, language=language)


@router.get("/tasks/{task_id}/runs", response_model=TaskRunListResponse)
def list_task_runs(
    task_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> TaskRunListResponse:
    return ExecutionService(db).list_runs(task_id)


@router.get("/tasks/{task_id}/audit-events", response_model=AuditEventListResponse)
def list_task_audit_events(
    task_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> AuditEventListResponse:
    return ExecutionService(db).list_audit_events(task_id)


@router.post(
    "/tasks/{task_id}/logs",
    response_model=LogResponse,
    status_code=status.HTTP_201_CREATED,
)
def append_log(
    task_id: uuid.UUID,
    payload: LogCreate,
    db: Session = Depends(get_db_session),
) -> LogResponse:
    return ExecutionService(db).append_log(task_id, payload)


@router.post(
    "/tasks/{task_id}/artifacts",
    response_model=ArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
def attach_artifact(
    task_id: uuid.UUID,
    payload: ArtifactCreate,
    db: Session = Depends(get_db_session),
) -> ArtifactResponse:
    return ExecutionService(db).attach_artifact(task_id, payload)


@router.post("/tasks/{task_id}/complete", response_model=TaskFinalizeResponse)
def complete_task(
    task_id: uuid.UUID,
    payload: TaskCompleteRequest,
    db: Session = Depends(get_db_session),
) -> TaskFinalizeResponse:
    return ExecutionService(db).complete_task(task_id, payload)


@router.post("/tasks/{task_id}/fail", response_model=TaskResponse)
def fail_task(
    task_id: uuid.UUID,
    payload: TaskFailRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return ExecutionService(db).fail_task(task_id, payload)


@router.post("/tasks/{task_id}/block", response_model=TaskResponse)
def block_task(
    task_id: uuid.UUID,
    payload: TaskBlockRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return ExecutionService(db).block_task(task_id, payload)


@router.post("/tasks/{task_id}/pause", response_model=TaskResponse)
def pause_task(
    task_id: uuid.UUID,
    payload: TaskOperatorRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    from app.services.runtime_service import RuntimeService

    task = RuntimeService(db).pause_task(task_id, actor_id=payload.actor_id, reason=payload.reason)
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/{task_id}/resume", response_model=TaskResponse)
def resume_task(
    task_id: uuid.UUID,
    payload: TaskOperatorRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return ExecutionService(db).resume_task(task_id, actor_id=payload.actor_id, reason=payload.reason)


@router.post("/tasks/{task_id}/replan", response_model=TaskResponse)
def replan_task(
    task_id: uuid.UUID,
    payload: TaskOperatorRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    return ExecutionService(db).replan_task(task_id, actor_id=payload.actor_id, reason=payload.reason)


@router.post("/tasks/{task_id}/stop", response_model=TaskResponse)
def stop_task(
    task_id: uuid.UUID,
    payload: TaskOperatorRequest,
    db: Session = Depends(get_db_session),
) -> TaskResponse:
    from app.services.runtime_service import RuntimeService

    task = RuntimeService(db).stop_task(task_id, actor_id=payload.actor_id, reason=payload.reason)
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/{task_id}/memory/read", response_model=MemoryReadResponse)
def read_memory(
    task_id: uuid.UUID,
    payload: MemoryReadRequest,
    db: Session = Depends(get_db_session),
) -> MemoryReadResponse:
    records = ExecutionService(db).refresh_memory_context(
        task_id,
        actor_id=payload.actor_id,
        reason=payload.reason,
        artifact_refs=payload.artifact_refs,
        subtask_context=payload.subtask_context,
    )
    return MemoryReadResponse(items=records)


@router.post("/tasks/{task_id}/memory/refresh-statuses", response_model=MemoryStatusRefreshResponse)
def refresh_memory_statuses(
    task_id: uuid.UUID,
    payload: TaskOperatorRequest,
    db: Session = Depends(get_db_session),
) -> MemoryStatusRefreshResponse:
    return ExecutionService(db).refresh_memory_candidate_statuses(
        task_id,
        actor_id=payload.actor_id,
    )
