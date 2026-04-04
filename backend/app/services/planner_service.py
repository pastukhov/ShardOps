import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.enums import ActorType, GoalStatus, TaskStatus
from app.models.goal import Goal
from app.models.task import Task, TaskDependency
from app.services.runtime_service import RuntimeService


class PlannerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.runtime = RuntimeService(db)

    def plan_goal(self, goal_id: uuid.UUID, plan: list[dict]) -> list[Task]:
        goal = self.db.get(Goal, goal_id)
        if goal is None:
            raise NotFoundError(f"Goal {goal_id} not found")
        self._validate_plan(plan)

        goal.status = GoalStatus.PLANNING
        self.db.flush()

        tasks: list[Task] = []
        for item in plan:
            task = Task(
                goal_id=goal_id,
                project_id=goal.project_id,
                title=item["title"],
                description=item.get("description", ""),
                status=TaskStatus.PLANNED,
                priority=item.get("priority", 0),
                acceptance_criteria=item.get("acceptance_criteria"),
                metadata_json=item.get("metadata_json", {}),
            )
            self.db.add(task)
            self.db.flush()
            tasks.append(task)

        for task_index, item in enumerate(plan):
            for dependency_index in item.get("depends_on_indices", []):
                self.db.add(
                    TaskDependency(
                        task_id=tasks[task_index].id,
                        depends_on_task_id=tasks[dependency_index].id,
                    )
                )
        self.db.flush()

        for task in tasks:
            self.runtime.ensure_ready_if_unblocked(task)
            self.runtime.log_event(
                task_id=task.id,
                event_type="task_planned",
                actor_type=ActorType.HUMAN,
                actor_id="planner_api",
                summary=f"Task planned: {task.title}",
                payload_json={"status": task.status.value},
            )

        goal.status = GoalStatus.ACTIVE
        self.db.commit()
        for task in tasks:
            self.db.refresh(task)
        return tasks

    def _validate_plan(self, plan: list[dict]) -> None:
        for index, item in enumerate(plan):
            for dependency_index in item.get("depends_on_indices", []):
                if dependency_index == index:
                    raise ValidationError("Plan cannot contain self-dependencies")
                if dependency_index < 0 or dependency_index >= len(plan):
                    raise ValidationError("Plan dependency index is out of bounds")

        visiting: set[int] = set()
        visited: set[int] = set()

        def visit(index: int) -> None:
            if index in visited:
                return
            if index in visiting:
                raise ValidationError("Plan cannot contain circular dependencies")
            visiting.add(index)
            for dependency_index in plan[index].get("depends_on_indices", []):
                visit(dependency_index)
            visiting.remove(index)
            visited.add(index)

        for index in range(len(plan)):
            visit(index)
