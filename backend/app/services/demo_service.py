from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.enums import ApprovalStatus, GoalStatus, RiskLevel, TaskStatus, TaskType
from app.repositories.task_repository import TaskRepository
from app.schemas.approval import ApprovalRequestCreate
from app.schemas.artifact import ArtifactCreate
from app.schemas.demo import DemoExecuteResponse, DemoMode, DemoPlanResponse, DemoRunResponse
from app.schemas.task import TaskCreate
from app.schemas.execution import TaskBlockRequest, TaskCompleteRequest, TaskFailRequest
from app.schemas.log import LogCreate
from app.schemas.task import TaskResponse, TopLevelTaskCreate
from app.services.approval_service import ApprovalService
from app.services.execution_service import ExecutionService
from app.services.goal_service import GoalService
from app.services.task_service import TaskService


class DemoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.goals = GoalService(db)
        self.tasks = TaskService(db)
        self.execution = ExecutionService(db)
        self.task_repo = TaskRepository(db)
        self.approvals = ApprovalService(db)

    def plan_goal(self, goal_id: uuid.UUID) -> DemoPlanResponse:
        goal = self.goals.get_goal(goal_id)
        if goal.status in {GoalStatus.CANCELED, GoalStatus.DONE, GoalStatus.FAILED}:
            raise ConflictError("Demo planner cannot run on a terminal goal")

        existing_tasks, _ = self.task_repo.list(
            goal_id=goal_id,
            status=None,
            parent_task_id=None,
            limit=1000,
            offset=0,
        )
        if existing_tasks:
            raise ConflictError("Demo planner already created tasks for this goal")

        created_tasks = self._create_demo_plan(goal_id)
        if goal.status == GoalStatus.PLANNING:
            goal = self.goals.resume_goal(goal_id)
        else:
            goal = self.goals.get_goal(goal_id)
        return DemoPlanResponse(
            goal_id=goal_id,
            goal_status=goal.status,
            created_tasks=[TaskResponse.model_validate(task) for task in created_tasks],
        )

    def execute_next(self, goal_id: uuid.UUID, *, mode: DemoMode, agent_id: str) -> DemoExecuteResponse:
        goal = self.goals.get_goal(goal_id)
        if goal.status == GoalStatus.PLANNING:
            raise ConflictError("Run the demo planner before the executor")
        if goal.status in {GoalStatus.CANCELED, GoalStatus.DONE, GoalStatus.FAILED}:
            raise ConflictError("Demo executor cannot run on a terminal goal")

        task, _ = self.execution.lease_next_task(agent_id, goal_id=goal_id)
        if task is None:
            self._refresh_goal_status(goal_id)
            goal = self.goals.get_goal(goal_id)
            return DemoExecuteResponse(
                goal_id=goal_id,
                mode=mode,
                outcome="idle",
                goal_status=goal.status,
                queue_remaining=self._remaining_queue(goal_id),
            )

        task_id = task.id
        context = self.execution.get_task_context(task_id)
        self.execution.append_log(
            task_id,
            LogCreate(level="info", message="Demo executor leased task", source="executor"),
        )
        self.execution.append_log(
            task_id,
            LogCreate(
                level="info",
                message=(
                    f"Context snapshot: {len(context.dependencies)} dependencies, "
                    f"{len(context.artifacts)} artifacts"
                ),
                source="executor",
            ),
        )

        approval_requested = False
        created_subtasks: list[TaskResponse] = []
        outcome: str

        if mode == "block":
            self.execution.attach_artifact(
                task_id,
                ArtifactCreate(
                    artifact_type="report",
                    name="demo-blocker",
                    summary="Executor stopped because block mode was requested",
                    content_text="Operator intervention required before continuing.",
                ),
            )
            final_task = self.execution.block_task(
                task_id,
                TaskBlockRequest(reason="Demo mode requested a blocked task"),
            )
            outcome = "blocked"
        elif mode == "fail":
            self.execution.attach_artifact(
                task_id,
                ArtifactCreate(
                    artifact_type="report",
                    name="demo-failure",
                    summary="Executor produced a deterministic failure",
                    content_text="This failure is intentional for the demo flow.",
                ),
            )
            final_task = self.execution.fail_task(
                task_id,
                TaskFailRequest(summary="Demo mode requested a failed task"),
            )
            outcome = "failed"
        else:
            final_task, created_subtasks, outcome, approval_requested = self._execute_mixed_or_success(
                task_id,
                mode=mode,
            )

        goal_status = self._refresh_goal_status(goal_id)
        return DemoExecuteResponse(
            goal_id=goal_id,
            mode=mode,
            outcome=outcome,
            task=TaskResponse.model_validate(final_task),
            created_subtasks=created_subtasks,
            approval_requested=approval_requested,
            goal_status=goal_status,
            queue_remaining=self._remaining_queue(goal_id),
        )

    def run_goal(self, goal_id: uuid.UUID, *, mode: DemoMode, agent_id: str, max_steps: int) -> DemoRunResponse:
        steps: list[DemoExecuteResponse] = []
        idle_reached = False
        for _ in range(max_steps):
            step = self.execute_next(goal_id, mode=mode, agent_id=agent_id)
            steps.append(step)
            if step.outcome == "idle":
                idle_reached = True
                break
        goal = self.goals.get_goal(goal_id)
        return DemoRunResponse(
            goal_id=goal_id,
            mode=mode,
            steps=steps,
            idle_reached=idle_reached,
            goal_status=goal.status,
        )

    def _create_demo_plan(self, goal_id: uuid.UUID) -> list:
        templates = [
            {
                "key": "brief",
                "title": "Assess goal brief",
                "description": "Summarize the goal, identify dependencies, and prepare execution notes.",
                "priority": 100,
                "task_type": TaskType.RESEARCH,
                "depends_on": [],
            },
            {
                "key": "implement",
                "title": "Execute the primary implementation step",
                "description": "Perform the main delivery work with deterministic demo output.",
                "priority": 80,
                "task_type": TaskType.IMPLEMENTATION,
                "depends_on": ["brief"],
            },
            {
                "key": "verify",
                "title": "Verify the resulting state",
                "description": "Run validation checks and document operator-facing findings.",
                "priority": 60,
                "task_type": TaskType.VERIFICATION,
                "depends_on": ["implement"],
            },
            {
                "key": "signoff",
                "title": "Operator sign-off",
                "description": "Request approval and close the walkthrough after operator review.",
                "priority": 40,
                "task_type": TaskType.MANUAL,
                "depends_on": ["verify"],
            },
        ]
        if goal_id.int % 2 == 0:
            templates.append(
                {
                    "key": "wrapup",
                    "title": "Document the demo outcome",
                    "description": "Capture a short walkthrough note for the next operator pass.",
                    "priority": 30,
                    "task_type": TaskType.OTHER,
                    "depends_on": ["signoff"],
                }
            )

        created_by_key: dict[str, uuid.UUID] = {}
        created = []
        for template in templates:
            task = self.tasks.create_task(
                TopLevelTaskCreate(
                    goal_id=goal_id,
                    title=template["title"],
                    description=template["description"],
                    priority=template["priority"],
                    task_type=template["task_type"],
                    risk_level=RiskLevel.SAFE,
                    depends_on=[created_by_key[item] for item in template["depends_on"]],
                    metadata_json={"demo_template": template["key"]},
                )
            )
            created_by_key[template["key"]] = task.id
            created.append(task)
        return created

    def _execute_mixed_or_success(
        self,
        task_id: uuid.UUID,
        *,
        mode: DemoMode,
    ):
        task = self.tasks.get_task(task_id)
        self.execution.attach_artifact(
            task_id,
            ArtifactCreate(
                artifact_type="report",
                name="demo-report",
                summary=f"Executor processed task '{task.title}'",
                content_text=f"Demo executor mode={mode}, task_type={task.task_type}.",
            ),
        )

        if mode == "mixed" and task.task_type == TaskType.MANUAL:
            has_task_approval = bool(self.task_repo.approvals_for_task(task_id))
            if task.approval_status != ApprovalStatus.APPROVED and not has_task_approval:
                self.approvals.create_request(
                    task_id,
                    ApprovalRequestCreate(
                        reason="Operator sign-off required for the demo walkthrough",
                        requested_action="Approve demo sign-off task",
                    ),
                )
                final_task = self.execution.block_task(
                    task_id,
                    TaskBlockRequest(reason="Waiting for operator approval in demo flow"),
                )
                return final_task, [], "approval_blocked", True

        if mode == "mixed" and task.task_type == TaskType.VERIFICATION and task.retry_count == 0:
            final_task = self.execution.fail_task(
                task_id,
                TaskFailRequest(summary="Demo verification failed on the first pass"),
            )
            return final_task, [], "failed", False

        child_tasks, _ = self.task_repo.list(
            goal_id=task.goal_id,
            status=None,
            parent_task_id=task_id,
            limit=100,
            offset=0,
        )
        complete_payload = TaskCompleteRequest(
            summary=f"Demo executor completed '{task.title}'",
            artifacts=[],
            new_tasks=[],
            needs_replan=False,
        )
        if task.task_type == TaskType.IMPLEMENTATION and not child_tasks:
            complete_payload.new_tasks.append(
                TaskCreate(
                    title="Review implementation output",
                    description="Inspect implementation output before final verification.",
                    priority=max(task.priority - 5, 10),
                    task_type=TaskType.VERIFICATION,
                    risk_level=RiskLevel.SAFE,
                    depends_on=[],
                    metadata_json={"demo_generated": True},
                )
            )
        result = self.execution.complete_task(task_id, complete_payload)
        created_subtasks = [TaskResponse.model_validate(item) for item in result.created_tasks]
        return result.task, created_subtasks, "completed", False

    def _refresh_goal_status(self, goal_id: uuid.UUID) -> GoalStatus:
        goal = self.goals.get_goal(goal_id)
        tasks, total = self.task_repo.list(
            goal_id=goal_id,
            status=None,
            parent_task_id=None,
            limit=1000,
            offset=0,
        )
        if total and all(task.status == TaskStatus.DONE for task in tasks):
            goal.status = GoalStatus.DONE
            self.db.commit()
            self.db.refresh(goal)
        return goal.status

    def _remaining_queue(self, goal_id: uuid.UUID) -> int:
        tasks, _ = self.task_repo.list(
            goal_id=goal_id,
            status=None,
            parent_task_id=None,
            limit=1000,
            offset=0,
        )
        return sum(1 for task in tasks if task.status in {TaskStatus.TODO, TaskStatus.PLANNED, TaskStatus.IN_PROGRESS})
