from enum import StrEnum


def enum_values(enum_class):
    return [e.value for e in enum_class]


class GoalStatus(StrEnum):
    NEW = "new"
    PLANNING = "planning"
    ACTIVE = "active"
    PAUSED = "paused"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskStatus(StrEnum):
    NEW = "new"
    PLANNED = "planned"
    READY = "ready"
    RUNNING = "running"
    BLOCKED = "blocked"
    FAILED = "failed"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ArtifactType(StrEnum):
    TEXT = "text"
    FILE = "file"
    LINK = "link"
    JSON = "json"
    REPORT = "report"
    PATCH = "patch"
    OTHER = "other"
    REPORT_MARKDOWN = "report_markdown"
    STRUCTURED_JSON = "structured_json"
    LOG_BUNDLE = "log_bundle"
    PATCH_DIFF = "patch_diff"
    GENERATED_FILE = "generated_file"
    CHANGED_FILES_JSON = "changed_files_json"
    COMMIT_METADATA_JSON = "commit_metadata_json"
    DELIVERY_MANIFEST = "delivery_manifest"
    WORKSPACE_SNAPSHOT_METADATA = "workspace_snapshot_metadata"


class AgentStatus(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"


class AgentType(StrEnum):
    PLANNER = "planner"
    EXECUTOR = "executor"
    REVIEWER = "reviewer"
    GENERALIST = "generalist"


class RepositoryStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    ERROR = "error"
    ARCHIVED = "archived"


class WorkspaceStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    ACTIVE = "active"
    COMPLETED = "completed"
    CLEANUP_PENDING = "cleanup_pending"
    CLEANED = "cleaned"


class WorkspaceRetentionPolicy(StrEnum):
    DELETE_ON_COMPLETION = "delete_on_completion"
    RETAIN_UNTIL_CLEANUP = "retain_until_cleanup"
    RETAIN = "retain"


class WorkspaceCleanupState(StrEnum):
    NONE = "none"
    REQUESTED = "requested"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ExecutionProfile(StrEnum):
    READ_ONLY_ANALYSIS = "read_only_analysis"
    REPO_MODIFY = "repo_modify"
    REPO_MODIFY_AND_COMMIT = "repo_modify_and_commit"
    DELIVERY_PREPARE = "delivery_prepare"


class DeliveryType(StrEnum):
    BRANCH_ONLY = "branch_only"
    COMMIT_CREATED = "commit_created"
    PR_READY = "pr_ready"
    MR_READY = "mr_ready"


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    PREPARED = "prepared"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    REJECTED = "rejected"


class StepRunStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ActorType(StrEnum):
    SYSTEM = "system"
    AGENT = "agent"
    HUMAN = "human"


# v0.1 retained enums (keep existing DB values)
class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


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


class MemoryCandidateStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    SHORTLISTED = "shortlisted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class MemoryDirection(StrEnum):
    RETRIEVED = "retrieved"
    PROPOSED = "proposed"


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
