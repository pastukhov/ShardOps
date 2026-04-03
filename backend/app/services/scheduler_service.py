import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.agent import Agent
from app.models.enums import ActorType, AgentStatus, TaskRunStatus, TaskStatus
from app.models.runtime import TaskRun
from app.models.task import Task
from app.services.runtime_service import RuntimeService


logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.runtime = RuntimeService(db)

    def dispatch_ready_tasks(self) -> list[dict[str, str]]:
        dispatched: list[dict[str, str]] = []
        now = datetime.now(timezone.utc)
        ready_tasks = list(
            self.db.scalars(
                select(Task)
                .where(Task.status == TaskStatus.READY)
                .where(or_(Task.lease_until.is_(None), Task.lease_until <= now))
                .order_by(Task.priority.desc(), Task.created_at.asc())
                .with_for_update(skip_locked=True)
            ).all()
        )

        for task in ready_tasks:
            if self.runtime.has_unresolved_dependencies(task.id):
                continue
            if self.runtime.has_active_run(task.id):
                continue
            agent = self._find_compatible_agent()
            if agent is None:
                continue
            run = self._create_pending_run(task, agent)
            task.status = TaskStatus.RUNNING
            task.assigned_agent_id = agent.id
            task.started_at = task.started_at or now
            task.lease_until = now
            agent.status = AgentStatus.BUSY
            agent.last_seen_at = now
            self.runtime.log_event(
                task_id=task.id,
                task_run_id=run.id,
                event_type="task_dispatched",
                actor_type=ActorType.SYSTEM,
                summary=f"Task dispatched to {agent.name}",
                payload_json={"agent_id": str(agent.id), "run_id": str(run.id)},
            )
            logger.info(
                "task dispatched",
                extra={"task_id": str(task.id), "run_id": str(run.id), "agent_id": str(agent.id)},
            )
            dispatched.append(
                {"task_id": str(task.id), "run_id": str(run.id), "agent_id": str(agent.id)}
            )

        self.db.commit()
        return dispatched

    def _find_compatible_agent(self) -> Agent | None:
        return self.db.scalar(
            select(Agent)
            .where(Agent.status == AgentStatus.ONLINE)
            .where(Agent.capabilities["can_execute"].as_boolean().is_(True))
            .order_by(Agent.updated_at.asc())
            .with_for_update(skip_locked=True)
        )

    def _create_pending_run(self, task: Task, agent: Agent) -> TaskRun:
        existing = self.runtime.get_active_run(task.id)
        if existing is not None:
            raise ConflictError(f"Task {task.id} already has an active run")
        next_number = self.db.scalar(
            select(func.max(TaskRun.run_number)).where(TaskRun.task_id == task.id)
        )
        run = TaskRun(
            task_id=task.id,
            agent_id=agent.id,
            run_number=(next_number or 0) + 1,
            status=TaskRunStatus.PENDING,
            started_by=str(agent.id),
            started_at=datetime.now(timezone.utc),
            input_payload=task.context_snapshot or {},
            trace_summary={},
        )
        self.db.add(run)
        self.db.flush()
        return run
