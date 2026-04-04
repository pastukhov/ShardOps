import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import GoalStatus, TaskStatus
from app.models.goal import Goal
from app.models.project import Project
from app.repositories.goal_repository import GoalRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.goal import GoalCreate


class GoalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.goals = GoalRepository(db)
        self.tasks = TaskRepository(db)

    def create_goal(self, payload: GoalCreate) -> Goal:
        goal = Goal(
            title=payload.title,
            description=payload.description,
            project_id=payload.project_id or self._get_or_create_default_project().id,
            created_by=payload.created_by,
            metadata_json=payload.metadata_json,
            status=GoalStatus.PLANNING,
        )
        self.goals.create(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def list_goals(self, *, status: str | None, limit: int, offset: int) -> tuple[list[Goal], int]:
        return self.goals.list(status=status, limit=limit, offset=offset)

    def get_goal(self, goal_id: uuid.UUID) -> Goal:
        goal = self.goals.get(goal_id)
        if goal is None:
            raise NotFoundError(f"Goal {goal_id} not found")
        return goal

    def pause_goal(self, goal_id: uuid.UUID) -> Goal:
        goal = self.get_goal(goal_id)
        if goal.status != GoalStatus.ACTIVE:
            raise ConflictError("Only active goals can be paused")
        goal.status = GoalStatus.PAUSED
        goal.paused = True
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def resume_goal(self, goal_id: uuid.UUID) -> Goal:
        goal = self.get_goal(goal_id)
        if goal.status not in {GoalStatus.PAUSED, GoalStatus.PLANNING}:
            raise ConflictError("Only paused or planning goals can be resumed")
        goal.status = GoalStatus.ACTIVE
        goal.paused = False
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def cancel_goal(self, goal_id: uuid.UUID) -> Goal:
        goal = self.get_goal(goal_id)
        if goal.status in {GoalStatus.DONE, GoalStatus.CANCELLED}:
            raise ConflictError("Goal is already terminal")
        goal.status = GoalStatus.CANCELLED
        items, _ = self.tasks.list(
            goal_id=goal.id,
            status=None,
            parent_task_id=None,
            limit=1000,
            offset=0,
        )
        for task in items:
            if task.status not in {TaskStatus.DONE, TaskStatus.CANCELLED}:
                task.status = TaskStatus.CANCELLED
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def _get_or_create_default_project(self) -> Project:
        project = self.db.scalar(
            select(Project).where(Project.name == "Default Project").limit(1)
        )
        if project is not None:
            return project
        project = Project(
            name="Default Project",
            description="Compatibility container for goals created before project APIs.",
            settings={"system_managed": True},
        )
        self.db.add(project)
        self.db.flush()
        return project
