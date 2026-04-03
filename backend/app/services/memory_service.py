from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError
from app.integrations import McpMemoryProvider
from app.models.enums import ActorType, MemoryCandidateStatus, MemoryDirection
from app.models.memory_record import MemoryRecord
from app.models.runtime import StepRun, TaskRun
from app.models.task import Task
from app.services.runtime_service import RuntimeService


class MemoryReadCheckpoint(StrEnum):
    BEFORE_INITIAL_PLANNING = "before_initial_planning"
    BEFORE_REPLAN = "before_replan"
    BEFORE_RESUME = "before_resume"
    BEFORE_CONTEXT_STARVED_SUBTASK = "before_context_starved_subtask"
    EXPLICIT_HUMAN_REQUEST = "explicit_human_request"


class MemoryWriteCheckpoint(StrEnum):
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    HUMAN_CORRECTION = "human_correction"
    DURABLE_ARTIFACT_CREATED = "durable_artifact_created"
    APPROVED_PLAN = "approved_plan"


@dataclass(slots=True)
class MemoryContextItem:
    external_id: str | None
    item_type: str
    statement: str
    confidence: str | None
    provenance: str | None
    source_ids: list[str] = field(default_factory=list)
    artifact_refs: list[str] = field(default_factory=list)
    payload_json: dict = field(default_factory=dict)


@dataclass(slots=True)
class MemoryQuery:
    task_id: str
    task_title: str
    task_summary: str
    project_scope: str
    artifact_refs: list[str] = field(default_factory=list)
    subtask_context: str | None = None
    top_k: int = 5


@dataclass(slots=True)
class MemoryProposalPayload:
    task_id: str
    run_id: str
    step_id: str | None
    agent_id: str | None
    project_scope: str
    item_type: str
    statement: str
    proposal_reason: str
    evidence_ref: str | None
    artifact_refs: list[str] = field(default_factory=list)
    source_ids: list[str] = field(default_factory=list)
    confidence: str | None = None
    provenance: str | None = None
    payload_json: dict = field(default_factory=dict)


@dataclass(slots=True)
class MemoryProposalReceipt:
    external_id: str | None
    candidate_status: MemoryCandidateStatus
    statement: str
    provenance: str | None
    source_ids: list[str] = field(default_factory=list)
    artifact_refs: list[str] = field(default_factory=list)
    payload_json: dict = field(default_factory=dict)


class NoopMemoryProvider:
    def get_relevant_context(self, query: MemoryQuery) -> list[MemoryContextItem]:
        return []

    def propose_candidate(self, payload: MemoryProposalPayload) -> MemoryProposalReceipt:
        return MemoryProposalReceipt(
            external_id=None,
            candidate_status=MemoryCandidateStatus.PENDING_REVIEW,
            statement=payload.statement,
            provenance=payload.provenance,
            source_ids=payload.source_ids,
            artifact_refs=payload.artifact_refs,
            payload_json={"noop": True},
        )

    def get_candidate_statuses(self, external_ids: list[str]) -> dict[str, str]:
        return {}


class MemoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.runtime = RuntimeService(db)
        self.settings = get_settings()
        self.provider = self._build_provider()

    def retrieve_for_checkpoint(
        self,
        *,
        task: Task,
        checkpoint: MemoryReadCheckpoint,
        task_run: TaskRun | None = None,
        step_run: StepRun | None = None,
        actor_id: str | None = None,
        artifact_refs: list[str] | None = None,
        subtask_context: str | None = None,
    ) -> list[MemoryRecord]:
        if checkpoint not in {
            MemoryReadCheckpoint.BEFORE_INITIAL_PLANNING,
            MemoryReadCheckpoint.BEFORE_REPLAN,
            MemoryReadCheckpoint.BEFORE_RESUME,
            MemoryReadCheckpoint.BEFORE_CONTEXT_STARVED_SUBTASK,
            MemoryReadCheckpoint.EXPLICIT_HUMAN_REQUEST,
        }:
            raise ConflictError(f"Unsupported memory read checkpoint: {checkpoint}")
        if not self.settings.memory_mcp_enabled:
            return []

        query = MemoryQuery(
            task_id=str(task.id),
            task_title=task.title,
            task_summary=task.result_summary or task.description,
            project_scope=self.settings.memory_project_scope,
            artifact_refs=artifact_refs or [],
            subtask_context=subtask_context,
            top_k=self.settings.memory_mcp_top_k,
        )
        items = self.provider.get_relevant_context(query)
        records: list[MemoryRecord] = []
        for item in items:
            records.append(
                self.runtime.record_memory(
                    task=task,
                    task_run_id=task_run.id if task_run else None,
                    step_run_id=step_run.id if step_run else None,
                    direction=MemoryDirection.RETRIEVED,
                    external_id=item.external_id,
                    item_type=item.item_type,
                    statement=item.statement,
                    confidence=item.confidence,
                    provenance=item.provenance,
                    source_ids=item.source_ids,
                    artifact_refs=item.artifact_refs,
                    payload_json={
                        "checkpoint": checkpoint.value,
                        "project_scope": self.settings.memory_project_scope,
                        **item.payload_json,
                    },
                    actor_type=ActorType.HUMAN
                    if checkpoint == MemoryReadCheckpoint.EXPLICIT_HUMAN_REQUEST
                    else ActorType.SYSTEM,
                    actor_id=actor_id,
                )
            )
        self.runtime.log_event(
            task_id=task.id,
            task_run_id=task_run.id if task_run else None,
            step_run_id=step_run.id if step_run else None,
            event_type="memory_retrieval_completed",
            actor_type=ActorType.HUMAN
            if checkpoint == MemoryReadCheckpoint.EXPLICIT_HUMAN_REQUEST
            else ActorType.SYSTEM,
            actor_id=actor_id,
            summary=f"Retrieved {len(records)} memory item(s)",
            payload_json={
                "checkpoint": checkpoint.value,
                "item_count": len(records),
                "project_scope": self.settings.memory_project_scope,
            },
        )
        return records

    def propose_completion_summary(
        self,
        *,
        task: Task,
        task_run: TaskRun,
        step_run: StepRun,
        artifact_refs: list[str],
    ) -> MemoryRecord | None:
        return self._propose_candidate(
            task=task,
            task_run=task_run,
            step_run=step_run,
            checkpoint=MemoryWriteCheckpoint.TASK_COMPLETED,
            item_type="completion_summary",
            statement=task.result_summary or task.title,
            proposal_reason="task completed with reusable outcome",
            evidence_ref=artifact_refs[0] if artifact_refs else str(step_run.id),
            artifact_refs=artifact_refs,
            confidence="high",
        )

    def propose_failure_summary(
        self,
        *,
        task: Task,
        task_run: TaskRun,
        step_run: StepRun,
    ) -> MemoryRecord | None:
        return self._propose_candidate(
            task=task,
            task_run=task_run,
            step_run=step_run,
            checkpoint=MemoryWriteCheckpoint.TASK_FAILED,
            item_type="failure_summary",
            statement=task.result_summary or task.title,
            proposal_reason="meaningful failure with reusable lesson",
            evidence_ref=str(step_run.id),
            artifact_refs=step_run.artifact_ids,
            confidence="medium",
        )

    def refresh_candidate_statuses(
        self,
        *,
        task: Task,
        task_run: TaskRun | None = None,
        actor_id: str | None = None,
    ) -> list[MemoryRecord]:
        records = [
            record
            for record in self.runtime.list_memory_records(task.id, direction=MemoryDirection.PROPOSED)
            if record.external_id
        ]
        if not records or not self.settings.memory_mcp_enabled:
            return records
        statuses = self.provider.get_candidate_statuses(
            [record.external_id for record in records if record.external_id]
        )
        refreshed: list[MemoryRecord] = []
        for record in records:
            raw_status = statuses.get(record.external_id or "")
            if raw_status is None:
                continue
            try:
                new_status = MemoryCandidateStatus(raw_status)
            except ValueError:
                continue
            if record.candidate_status == new_status:
                continue
            record.candidate_status = new_status
            payload = dict(record.payload_json or {})
            payload["candidate_status_refreshed"] = True
            payload["candidate_status_source"] = "mcp"
            record.payload_json = payload
            refreshed.append(record)
            self.runtime.log_event(
                task_id=task.id,
                task_run_id=task_run.id if task_run else record.task_run_id,
                step_run_id=record.step_run_id,
                event_type="memory_candidate_status_refreshed",
                actor_type=ActorType.HUMAN if actor_id else ActorType.SYSTEM,
                actor_id=actor_id,
                summary=record.statement,
                payload_json={
                    "memory_record_id": str(record.id),
                    "candidate_status": new_status.value,
                },
            )
        return refreshed

    def _propose_candidate(
        self,
        *,
        task: Task,
        task_run: TaskRun,
        step_run: StepRun | None,
        checkpoint: MemoryWriteCheckpoint,
        item_type: str,
        statement: str,
        proposal_reason: str,
        evidence_ref: str | None,
        artifact_refs: list[str],
        confidence: str | None,
    ) -> MemoryRecord | None:
        if checkpoint not in {
            MemoryWriteCheckpoint.TASK_COMPLETED,
            MemoryWriteCheckpoint.TASK_FAILED,
            MemoryWriteCheckpoint.HUMAN_CORRECTION,
            MemoryWriteCheckpoint.DURABLE_ARTIFACT_CREATED,
            MemoryWriteCheckpoint.APPROVED_PLAN,
        }:
            raise ConflictError(f"Unsupported memory write checkpoint: {checkpoint}")
        if not self.settings.memory_mcp_enabled:
            return None

        cleaned_statement = statement.strip()
        if not self._is_meaningful_statement(cleaned_statement):
            return None
        if not evidence_ref:
            return None
        existing = self._find_duplicate_proposal(
            task.id,
            cleaned_statement,
            item_type,
            project_scope=self.settings.memory_project_scope,
        )
        if existing is not None:
            if existing.task_id == task.id:
                return existing
            return self.runtime.record_memory(
                task=task,
                task_run_id=task_run.id,
                step_run_id=step_run.id if step_run else None,
                direction=MemoryDirection.PROPOSED,
                external_id=existing.external_id,
                item_type=existing.item_type,
                statement=existing.statement,
                confidence=existing.confidence,
                provenance=existing.provenance,
                source_ids=existing.source_ids,
                artifact_refs=artifact_refs or existing.artifact_refs,
                candidate_status=existing.candidate_status,
                evidence_ref=evidence_ref,
                payload_json={
                    "checkpoint": checkpoint.value,
                    "proposal_reason": proposal_reason,
                    "project_scope": self.settings.memory_project_scope,
                    "deduplicated_from_task_id": str(existing.task_id),
                    "deduplicated_from_memory_record_id": str(existing.id),
                },
                actor_type=ActorType.AGENT,
                actor_id=str(task.assigned_agent_id) if task.assigned_agent_id else None,
            )

        proposal = MemoryProposalPayload(
            task_id=str(task.id),
            run_id=str(task_run.id),
            step_id=str(step_run.id) if step_run else None,
            agent_id=str(task.assigned_agent_id) if task.assigned_agent_id else None,
            project_scope=self.settings.memory_project_scope,
            item_type=item_type,
            statement=cleaned_statement,
            proposal_reason=proposal_reason,
            evidence_ref=evidence_ref,
            artifact_refs=artifact_refs,
            source_ids=[],
            confidence=confidence,
            provenance=f"task:{task.id}/run:{task_run.id}",
            payload_json={"checkpoint": checkpoint.value},
        )
        receipt = self.provider.propose_candidate(proposal)
        return self.runtime.record_memory(
            task=task,
            task_run_id=task_run.id,
            step_run_id=step_run.id if step_run else None,
            direction=MemoryDirection.PROPOSED,
            external_id=receipt.external_id,
            item_type=item_type,
            statement=receipt.statement,
            confidence=confidence,
            provenance=receipt.provenance or proposal.provenance,
            source_ids=receipt.source_ids,
            artifact_refs=receipt.artifact_refs or artifact_refs,
            candidate_status=receipt.candidate_status,
            evidence_ref=evidence_ref,
            payload_json={
                "checkpoint": checkpoint.value,
                "proposal_reason": proposal_reason,
                "project_scope": self.settings.memory_project_scope,
                "run_id": str(task_run.id),
                "step_id": str(step_run.id) if step_run else None,
                **receipt.payload_json,
            },
            actor_type=ActorType.AGENT,
            actor_id=str(task.assigned_agent_id) if task.assigned_agent_id else None,
        )

    def _build_provider(self) -> NoopMemoryProvider | McpMemoryProvider:
        if not self.settings.memory_mcp_enabled:
            return NoopMemoryProvider()
        return McpMemoryProvider(self.settings)

    def _find_duplicate_proposal(
        self,
        task_id: uuid.UUID,
        statement: str,
        item_type: str,
        *,
        project_scope: str,
    ) -> MemoryRecord | None:
        stmt = (
            select(MemoryRecord)
            .where(MemoryRecord.direction == MemoryDirection.PROPOSED)
            .order_by(MemoryRecord.created_at.asc())
        )
        for record in self.db.scalars(stmt).all():
            payload_json = record.payload_json or {}
            record_scope = payload_json.get("project_scope")
            if record_scope and record_scope != project_scope:
                continue
            existing = record.statement.strip()
            if existing == statement and record.item_type == item_type:
                return record
            if record.item_type == item_type and self._is_near_duplicate(existing, statement):
                return record
        return None

    def _is_meaningful_statement(self, statement: str) -> bool:
        if len(statement) < 24:
            return False
        normalized = statement.lower()
        banned = {
            "done",
            "failed",
            "completed",
            "task completed",
            "task failed",
            "retry triggered",
            "run started",
            "step finished",
        }
        return normalized not in banned

    def _is_near_duplicate(self, left: str, right: str) -> bool:
        left_tokens = self._tokenize(left)
        right_tokens = self._tokenize(right)
        if not left_tokens or not right_tokens:
            return False
        overlap = len(left_tokens & right_tokens)
        score = overlap / len(left_tokens | right_tokens)
        return score >= 0.8

    def _tokenize(self, text: str) -> set[str]:
        normalized = text.lower().replace("/", " ").replace("-", " ")
        return {token for token in normalized.split() if token}
