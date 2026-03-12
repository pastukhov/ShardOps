import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.goal import Goal


class GoalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, goal: Goal) -> Goal:
        self.db.add(goal)
        self.db.flush()
        self.db.refresh(goal)
        return goal

    def get(self, goal_id: uuid.UUID) -> Goal | None:
        return self.db.get(Goal, goal_id)

    def list(self, *, status: str | None, limit: int, offset: int) -> tuple[list[Goal], int]:
        stmt: Select[tuple[Goal]] = select(Goal).order_by(Goal.created_at.desc())
        count_stmt = select(func.count()).select_from(Goal)
        if status:
            stmt = stmt.where(Goal.status == status)
            count_stmt = count_stmt.where(Goal.status == status)
        items = self.db.scalars(stmt.limit(limit).offset(offset)).all()
        total = self.db.scalar(count_stmt) or 0
        return items, total
