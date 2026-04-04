from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.agent import Agent
from app.models.artifact import Artifact
from app.models.enums import (
    ActorType,
    AgentStatus,
    GoalAchieved,
    MemoryCandidateStatus,
    MemoryDirection,
    MemoryUsefulness,
    PlanQuality,
    TaskRunStatus,
    TaskStatus,
)
from app.models.memory_record import MemoryRecord
from app.models.runtime import AuditEvent, TaskRun
from app.models.task import Task
from app.schemas.observability import (
    MemoryMetricsResponse,
    ObservabilityMetricsResponse,
    ReviewMetricsResponse,
    RuntimeMetricsResponse,
    V02MetricsResponse,
)


class ObservabilityService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def snapshot(self) -> ObservabilityMetricsResponse:
        tasks = list(self.db.scalars(select(Task)).all())
        runs = list(self.db.scalars(select(TaskRun)).all())
        events = list(self.db.scalars(select(AuditEvent)).all())
        memory_records = list(self.db.scalars(select(MemoryRecord)).all())
        return ObservabilityMetricsResponse(
            runtime=self._runtime_metrics(tasks, runs, events),
            memory=self._memory_metrics(tasks, memory_records),
            review=self._review_metrics(tasks),
        )

    def get_metrics(self) -> V02MetricsResponse:
        repo_metrics = self._repo_execution_metrics()
        return V02MetricsResponse(
            tasks_total=self.db.scalar(select(func.count()).select_from(Task)) or 0,
            tasks_by_status=self._count_by_enum(Task, Task.status),
            runs_total=self.db.scalar(select(func.count()).select_from(TaskRun)) or 0,
            runs_succeeded=self.db.scalar(
                select(func.count()).select_from(TaskRun).where(TaskRun.status == TaskRunStatus.SUCCEEDED)
            )
            or 0,
            runs_failed=self.db.scalar(
                select(func.count()).select_from(TaskRun).where(TaskRun.status == TaskRunStatus.FAILED)
            )
            or 0,
            artifacts_total=self.db.scalar(select(func.count()).select_from(Artifact)) or 0,
            artifacts_by_type=self._count_by_enum(Artifact, Artifact.artifact_type),
            agents_total=self.db.scalar(select(func.count()).select_from(Agent)) or 0,
            agents_online=self.db.scalar(
                select(func.count()).select_from(Agent).where(Agent.status == AgentStatus.ONLINE)
            )
            or 0,
            **repo_metrics,
        )

    def get_prometheus_metrics(self) -> str:
        metrics = self.get_metrics()
        lines = [
            "# HELP shardops_repo_backed_runs_started_total Repository-backed runs started.",
            "# TYPE shardops_repo_backed_runs_started_total counter",
            f"shardops_repo_backed_runs_started_total {metrics.repo_backed_runs_started}",
            "# HELP shardops_workspace_creations_total Workspace creations total.",
            "# TYPE shardops_workspace_creations_total counter",
            f"shardops_workspace_creations_total {metrics.workspace_creations_total}",
            "# HELP shardops_workspace_cleanup_total Workspace cleanups completed.",
            "# TYPE shardops_workspace_cleanup_total counter",
            f"shardops_workspace_cleanup_total {metrics.workspace_cleanup_total}",
            "# HELP shardops_policy_denials_total Policy denials total.",
            "# TYPE shardops_policy_denials_total counter",
            f"shardops_policy_denials_total {metrics.policy_denials_total}",
            "# HELP shardops_diff_artifacts_generated_total Diff artifacts generated total.",
            "# TYPE shardops_diff_artifacts_generated_total counter",
            f"shardops_diff_artifacts_generated_total {metrics.diff_artifacts_generated_total}",
            "# HELP shardops_commits_created_total Commits created total.",
            "# TYPE shardops_commits_created_total counter",
            f"shardops_commits_created_total {metrics.commits_created_total}",
            "# HELP shardops_deliveries_prepared_total Deliveries prepared total.",
            "# TYPE shardops_deliveries_prepared_total counter",
            f"shardops_deliveries_prepared_total {metrics.deliveries_prepared_total}",
        ]
        if metrics.repo_backed_run_duration_p50_seconds is not None:
            lines.extend(
                [
                    "# HELP shardops_repo_backed_run_duration_seconds Repository-backed run duration quantiles.",
                    "# TYPE shardops_repo_backed_run_duration_seconds summary",
                    "shardops_repo_backed_run_duration_seconds{quantile=\"0.5\"} "
                    f"{metrics.repo_backed_run_duration_p50_seconds}",
                    "shardops_repo_backed_run_duration_seconds{quantile=\"0.95\"} "
                    f"{metrics.repo_backed_run_duration_p95_seconds}",
                ]
            )
        return "\n".join(lines) + "\n"

    def _runtime_metrics(
        self,
        tasks: list[Task],
        runs: list[TaskRun],
        events: list[AuditEvent],
    ) -> RuntimeMetricsResponse:
        failure_like_tasks = [
            task
            for task in tasks
            if task.status == TaskStatus.FAILED
            or task.blocked_reason in {"execution_timeout", "retry_limit_reached"}
        ]
        completion_like_tasks = [task for task in tasks if task.status == TaskStatus.DONE]
        terminal_tasks = [*completion_like_tasks, *failure_like_tasks]
        completion_count = sum(1 for task in terminal_tasks if task.status == TaskStatus.DONE)
        failure_count = len(failure_like_tasks)
        completion_rate = completion_count / len(terminal_tasks) if terminal_tasks else 0.0
        failure_rate = failure_count / len(terminal_tasks) if terminal_tasks else 0.0

        completion_durations = [
            (task.finished_at - task.started_at).total_seconds()
            for task in tasks
            if task.status == TaskStatus.DONE and task.started_at and task.finished_at
        ]
        retries_per_run = sum(task.retry_count for task in tasks) / len(runs) if runs else 0.0
        blocked_task_count = sum(1 for task in tasks if task.status == TaskStatus.BLOCKED)
        human_interventions = sum(
            1
            for event in events
            if event.actor_type == ActorType.HUMAN
            and event.event_type
            in {
                "task_paused",
                "task_resumed",
                "replan_triggered",
                "retry_triggered",
                "human_override",
                "memory_refresh_requested",
            }
        )
        replan_rate = sum(1 for run in runs if run.replan_count > 0) / len(runs) if runs else 0.0
        now = datetime.now(timezone.utc)
        timed_out_run_count = sum(
            1
            for run in runs
            if run.finished_at is None
            and (now - run.started_at).total_seconds() > self.settings.execution_timeout_seconds
        )

        return RuntimeMetricsResponse(
            task_completion_rate=round(completion_rate, 4),
            task_failure_rate=round(failure_rate, 4),
            median_completion_time_seconds=median(completion_durations) if completion_durations else None,
            retries_per_run=round(retries_per_run, 4),
            blocked_task_count=blocked_task_count,
            human_interventions_per_task=round(
                human_interventions / len(tasks), 4
            )
            if tasks
            else 0.0,
            replan_rate=round(replan_rate, 4),
            timed_out_run_count=timed_out_run_count,
        )

    def _memory_metrics(
        self,
        tasks: list[Task],
        memory_records: list[MemoryRecord],
    ) -> MemoryMetricsResponse:
        retrieved = [record for record in memory_records if record.direction == MemoryDirection.RETRIEVED]
        proposed = [record for record in memory_records if record.direction == MemoryDirection.PROPOSED]

        retrieval_groups: dict[tuple[str, str | None, str | None], int] = defaultdict(int)
        for record in retrieved:
            checkpoint = None
            if isinstance(record.payload_json, dict):
                checkpoint = record.payload_json.get("checkpoint")
            retrieval_groups[(str(record.task_id), str(record.task_run_id), checkpoint)] += 1

        accepted = sum(
            1 for record in proposed if record.candidate_status == MemoryCandidateStatus.ACCEPTED
        )
        rejected = sum(
            1 for record in proposed if record.candidate_status == MemoryCandidateStatus.REJECTED
        )
        superseded_status = getattr(MemoryCandidateStatus, "SUPERSEDED", None)
        superseded = (
            sum(1 for record in proposed if record.candidate_status == superseded_status)
            if superseded_status is not None
            else 0
        )
        tasks_using_memory = len({str(record.task_id) for record in memory_records})

        return MemoryMetricsResponse(
            retrieval_calls_per_task=round(len(retrieval_groups) / len(tasks), 4) if tasks else 0.0,
            average_retrieved_item_count=round(
                sum(retrieval_groups.values()) / len(retrieval_groups), 4
            )
            if retrieval_groups
            else 0.0,
            candidate_proposal_count=len(proposed),
            accepted_candidate_count=accepted,
            rejected_candidate_count=rejected,
            superseded_memory_count=superseded,
            proposal_acceptance_rate=round(accepted / len(proposed), 4) if proposed else 0.0,
            tasks_using_memory=tasks_using_memory,
            tasks_without_memory=max(len(tasks) - tasks_using_memory, 0),
        )

    def _review_metrics(self, tasks: list[Task]) -> ReviewMetricsResponse:
        reviewed_tasks = [
            task
            for task in tasks
            if task.goal_achieved is not None
            or task.plan_quality is not None
            or task.memory_usefulness is not None
            or task.manual_rescue_needed is not None
            or task.unnecessary_subtask_count is not None
        ]
        unnecessary_subtask_values = [
            task.unnecessary_subtask_count
            for task in reviewed_tasks
            if task.unnecessary_subtask_count is not None
        ]
        return ReviewMetricsResponse(
            goal_achieved_yes_count=sum(1 for task in reviewed_tasks if task.goal_achieved == GoalAchieved.YES),
            goal_achieved_partial_count=sum(
                1 for task in reviewed_tasks if task.goal_achieved == GoalAchieved.PARTIAL
            ),
            goal_achieved_no_count=sum(1 for task in reviewed_tasks if task.goal_achieved == GoalAchieved.NO),
            plan_quality_good_count=sum(1 for task in reviewed_tasks if task.plan_quality == PlanQuality.GOOD),
            plan_quality_acceptable_count=sum(
                1 for task in reviewed_tasks if task.plan_quality == PlanQuality.ACCEPTABLE
            ),
            plan_quality_poor_count=sum(1 for task in reviewed_tasks if task.plan_quality == PlanQuality.POOR),
            memory_usefulness_useful_count=sum(
                1 for task in reviewed_tasks if task.memory_usefulness == MemoryUsefulness.USEFUL
            ),
            memory_usefulness_noisy_count=sum(
                1 for task in reviewed_tasks if task.memory_usefulness == MemoryUsefulness.NOISY
            ),
            memory_usefulness_not_needed_count=sum(
                1 for task in reviewed_tasks if task.memory_usefulness == MemoryUsefulness.NOT_NEEDED
            ),
            manual_rescue_needed_count=sum(1 for task in reviewed_tasks if task.manual_rescue_needed is True),
            average_unnecessary_subtask_count=round(
                sum(unnecessary_subtask_values) / len(unnecessary_subtask_values), 4
            )
            if unnecessary_subtask_values
            else 0.0,
        )

    def _count_by_enum(self, model: object, field: object) -> dict[str, int]:
        rows = self.db.execute(select(field, func.count()).select_from(model).group_by(field)).all()
        return {str(status): count for status, count in rows if status is not None}

    def _repo_execution_metrics(self) -> dict[str, int | float | None]:
        repo_runs = [
            run
            for run in self.db.scalars(select(TaskRun)).all()
            if (run.input_payload or {}).get("repository_id") is not None
        ]
        events = list(self.db.scalars(select(AuditEvent)).all())
        artifacts = list(self.db.scalars(select(Artifact)).all())
        durations = sorted(
            [
                (run.finished_at - run.started_at).total_seconds()
                for run in repo_runs
                if run.started_at is not None and run.finished_at is not None
            ]
        )
        return {
            "repo_backed_runs_started": len(repo_runs),
            "workspace_creations_total": sum(1 for event in events if event.event_type == "workspace_created"),
            "workspace_cleanup_total": sum(
                1 for event in events if event.event_type == "workspace_cleanup_completed"
            ),
            "policy_denials_total": sum(1 for event in events if event.event_type == "policy_denied"),
            "diff_artifacts_generated_total": sum(
                1 for artifact in artifacts if str(artifact.artifact_type) == "patch_diff"
            ),
            "commits_created_total": sum(1 for event in events if event.event_type == "commit_created"),
            "deliveries_prepared_total": sum(
                1 for event in events if event.event_type == "delivery_prepared"
            ),
            "repo_backed_run_duration_p50_seconds": self._quantile(durations, 0.5),
            "repo_backed_run_duration_p95_seconds": self._quantile(durations, 0.95),
        }

    def _quantile(self, values: list[float], quantile: float) -> float | None:
        if not values:
            return None
        index = max(math.ceil(len(values) * quantile) - 1, 0)
        return values[min(index, len(values) - 1)]
