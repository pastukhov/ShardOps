import uuid
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class TaskType(StrEnum):
    RESEARCH = "research"
    IMPLEMENTATION = "implementation"
    VERIFICATION = "verification"
    MANUAL = "manual"
    OTHER = "other"


class RiskLevel(StrEnum):
    SAFE = "safe"
    GUARDED = "guarded"
    DANGEROUS = "dangerous"


class ArtifactType(StrEnum):
    TEXT = "text"
    FILE = "file"
    LINK = "link"
    JSON = "json"
    REPORT = "report"
    PATCH = "patch"
    OTHER = "other"


class LogLevel(StrEnum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class LogSource(StrEnum):
    SYSTEM = "system"
    PLANNER = "planner"
    EXECUTOR = "executor"
    TOOL = "tool"
    OPERATOR = "operator"


def _strip_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    trimmed = value.strip()
    return trimmed or None


class GoalCreateArgs(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    created_by: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)

    @field_validator("title", "description", "created_by", mode="before")
    @classmethod
    def normalize_strings(cls, value: str | None) -> str | None:
        return _strip_or_none(value)


class TaskCreateInput(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    priority: int = 0
    task_type: TaskType = TaskType.OTHER
    risk_level: RiskLevel = RiskLevel.SAFE
    depends_on: list[uuid.UUID] = Field(default_factory=list)
    metadata_json: dict[str, Any] = Field(default_factory=dict)

    @field_validator("title", "description", mode="before")
    @classmethod
    def normalize_required_strings(cls, value: str) -> str:
        stripped = _strip_or_none(value)
        if stripped is None:
            raise ValueError("value must not be empty")
        return stripped


class ArtifactInput(BaseModel):
    artifact_type: ArtifactType
    name: str = Field(min_length=1)
    uri: str | None = None
    summary: str | None = None
    content_text: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)

    @field_validator("name", "uri", "summary", "content_text", mode="before")
    @classmethod
    def normalize_optional_strings(cls, value: str | None) -> str | None:
        return _strip_or_none(value)


class LogAppendArgs(BaseModel):
    level: LogLevel
    message: str = Field(min_length=1)
    source: LogSource = LogSource.EXECUTOR
    metadata_json: dict[str, Any] = Field(default_factory=dict)

    @field_validator("message", mode="before")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        stripped = _strip_or_none(value)
        if stripped is None:
            raise ValueError("message must not be empty")
        return stripped


class TaskCompleteArgs(BaseModel):
    summary: str = Field(min_length=1)
    artifacts: list[ArtifactInput] = Field(default_factory=list)
    new_tasks: list[TaskCreateInput] = Field(default_factory=list)
    needs_replan: bool = False

    @field_validator("summary", mode="before")
    @classmethod
    def normalize_summary(cls, value: str) -> str:
        stripped = _strip_or_none(value)
        if stripped is None:
            raise ValueError("summary must not be empty")
        return stripped


class TaskFailArgs(BaseModel):
    summary: str = Field(min_length=1)

    @field_validator("summary", mode="before")
    @classmethod
    def normalize_summary(cls, value: str) -> str:
        stripped = _strip_or_none(value)
        if stripped is None:
            raise ValueError("summary must not be empty")
        return stripped


class TaskBlockArgs(BaseModel):
    reason: str = Field(min_length=1)

    @field_validator("reason", mode="before")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        stripped = _strip_or_none(value)
        if stripped is None:
            raise ValueError("reason must not be empty")
        return stripped


class ApprovalRequestArgs(BaseModel):
    reason: str = Field(min_length=1)
    requested_action: str = Field(min_length=1)

    @field_validator("reason", "requested_action", mode="before")
    @classmethod
    def normalize_strings(cls, value: str) -> str:
        stripped = _strip_or_none(value)
        if stripped is None:
            raise ValueError("value must not be empty")
        return stripped
