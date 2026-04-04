import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.models.repository import Repository
from app.schemas.repository import RepositoryCreate, RepositoryUpdate


class RepositoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def list_repositories(
        self,
        *,
        project_id: uuid.UUID | None = None,
        status: str | None = None,
    ) -> tuple[list[Repository], int]:
        statement = select(Repository).order_by(Repository.created_at.desc())
        count_statement = select(func.count()).select_from(Repository)
        if project_id is not None:
            statement = statement.where(Repository.project_id == project_id)
            count_statement = count_statement.where(Repository.project_id == project_id)
        if status is not None:
            statement = statement.where(Repository.status == status)
            count_statement = count_statement.where(Repository.status == status)
        items = list(self.db.scalars(statement).all())
        total = self.db.scalar(count_statement) or 0
        return items, total

    def get_repository(self, repository_id: uuid.UUID) -> Repository:
        repository = self.db.get(Repository, repository_id)
        if repository is None:
            raise NotFoundError(f"Repository {repository_id} not found")
        return repository

    def create_repository(self, payload: RepositoryCreate) -> Repository:
        repository = Repository(**payload.model_dump())
        self.db.add(repository)
        self.db.flush()
        if repository.local_cache_path is None:
            repository.local_cache_path = str(
                Path(self.settings.repository_cache_root) / str(repository.id)
            )
        self.db.commit()
        self.db.refresh(repository)
        return repository

    def update_repository(
        self,
        repository_id: uuid.UUID,
        payload: RepositoryUpdate,
    ) -> Repository:
        repository = self.get_repository(repository_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(repository, field, value)
        self.db.commit()
        self.db.refresh(repository)
        return repository

    def check_repository_access(self, repository_id: uuid.UUID) -> tuple[bool, str]:
        repository = self.get_repository(repository_id)
        if repository.provider_type == "local":
            exists = Path(repository.remote_url).expanduser().exists()
            if exists:
                repository.last_accessed_at = datetime.now(timezone.utc)
                self.db.commit()
                self.db.refresh(repository)
                return True, "Local repository path is accessible"
            return False, "Local repository path does not exist"
        if repository.remote_url.startswith("file://"):
            exists = Path(repository.remote_url.removeprefix("file://")).expanduser().exists()
            return (
                (True, "File repository path is accessible")
                if exists
                else (False, "File repository path does not exist")
            )
        return True, "Remote repository check deferred for non-local provider"
