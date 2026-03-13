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
    DRAFT = "draft"
    READY = "ready"
    RUNNING = "running"
    BLOCKED = "blocked"
    REVIEW = "review"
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


class ActorType(StrEnum):
    SYSTEM = "system"
    AGENT = "agent"
    HUMAN = "human"


class TaskRunStatus(StrEnum):
    RUNNING = "running"
    BLOCKED = "blocked"
    REVIEW = "review"
    DONE = "done"
    FAILED = "failed"
    CANCELED = "canceled"


class StepRunStatus(StrEnum):
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    BLOCKED = "blocked"
    REVIEW = "review"


class MemoryDirection(StrEnum):
    RETRIEVED = "retrieved"
    PROPOSED = "proposed"


class MemoryCandidateStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    SHORTLISTED = "shortlisted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class GoalAchieved(StrEnum):
    YES = "yes"
    NO = "no"
    PARTIAL = "partial"


class PlanQuality(StrEnum):
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"


class MemoryUsefulness(StrEnum):
    USEFUL = "useful"
    NOISY = "noisy"
    NOT_NEEDED = "not_needed"


def enum_values(enum_cls: type[StrEnum]) -> list[str]:
    return [item.value for item in enum_cls]
