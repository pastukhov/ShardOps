from enum import StrEnum


class GoalStatus(StrEnum):
    NEW = "new"
    PLANNING = "planning"
    ACTIVE = "active"
    PAUSED = "paused"
    DONE = "done"
    FAILED = "failed"
    CANCELED = "canceled"


class TaskStatus(StrEnum):
    PLANNED = "planned"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"
    FAILED = "failed"
    CANCELED = "canceled"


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


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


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


def enum_values(enum_cls: type[StrEnum]) -> list[str]:
    return [item.value for item in enum_cls]
