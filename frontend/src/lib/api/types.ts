export type GoalStatus =
  | "new"
  | "planning"
  | "active"
  | "paused"
  | "done"
  | "failed"
  | "cancelled"
  | "canceled";

export type TaskStatus =
  | "new"
  | "planned"
  | "ready"
  | "running"
  | "blocked"
  | "failed"
  | "done"
  | "cancelled"
  | "draft"
  | "review"
  | "todo"
  | "canceled";

export type TaskRunStatus =
  | "pending"
  | "running"
  | "succeeded"
  | "failed"
  | "cancelled";

export type RepositoryStatus = "pending" | "ready" | "error" | "archived";
export type WorkspaceStatus =
  | "pending"
  | "ready"
  | "active"
  | "completed"
  | "cleanup_pending"
  | "cleaned";
export type WorkspaceRetentionPolicy =
  | "delete_on_completion"
  | "retain_until_cleanup"
  | "retain";
export type WorkspaceCleanupState = "none" | "requested" | "in_progress" | "completed" | "failed";
export type ExecutionProfile =
  | "read_only_analysis"
  | "repo_modify"
  | "repo_modify_and_commit"
  | "delivery_prepare";
export type DeliveryType = "branch_only" | "commit_created" | "pr_ready" | "mr_ready";
export type DeliveryStatus = "pending" | "prepared" | "reviewed" | "approved" | "rejected";

export type AgentStatus = "online" | "offline" | "busy";
export type AgentType = "planner" | "executor" | "reviewer" | "generalist";
export type TaskType =
  | "research"
  | "implementation"
  | "verification"
  | "manual"
  | "other";
export type RiskLevel = "safe" | "guarded" | "dangerous";
export type ApprovalStatus = "pending" | "approved" | "rejected";
export type ArtifactType =
  | "text"
  | "file"
  | "link"
  | "json"
  | "report"
  | "patch"
  | "other"
  | "report_markdown"
  | "structured_json"
  | "log_bundle"
  | "patch_diff"
  | "generated_file"
  | "changed_files_json"
  | "commit_metadata_json"
  | "delivery_manifest"
  | "workspace_snapshot_metadata";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  name: string;
  agent_type: AgentType;
  status: AgentStatus;
  capabilities: Record<string, boolean>;
  last_seen_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Repository {
  id: string;
  created_at: string;
  updated_at: string;
  project_id: string;
  name: string;
  provider_type: string;
  remote_url: string;
  default_branch: string;
  auth_mode_metadata: Record<string, unknown>;
  local_cache_path: string | null;
  status: RepositoryStatus;
  last_accessed_at: string | null;
  notes: string | null;
}

export interface Workspace {
  id: string;
  created_at: string;
  updated_at: string;
  run_id: string;
  repository_id: string;
  path: string;
  base_revision: string | null;
  branch_name: string | null;
  status: WorkspaceStatus;
  last_used_at: string | null;
  retention_policy: WorkspaceRetentionPolicy;
  cleanup_state: WorkspaceCleanupState;
  cleanup_requested_at: string | null;
  cleanup_completed_at: string | null;
  metadata_summary: string | null;
}

export interface Delivery {
  id: string;
  created_at: string;
  updated_at: string;
  run_id: string;
  repository_id: string;
  branch_name: string;
  commit_sha: string | null;
  delivery_type: DeliveryType;
  status: DeliveryStatus;
  target_ref: string | null;
  summary: string | null;
  changed_files_summary: Record<string, unknown>;
  review_notes: string | null;
}

export interface Goal {
  id: string;
  created_at: string;
  updated_at: string;
  title: string;
  description: string;
  project_id?: string;
  status: GoalStatus;
  last_activity_at: string | null;
  created_by: string | null;
  paused: boolean;
  metadata_json: Record<string, unknown>;
}

export interface Task {
  id: string;
  created_at: string;
  updated_at: string;
  goal_id: string;
  project_id?: string;
  parent_task_id: string | null;
  title: string;
  description: string;
  status: TaskStatus;
  priority: number;
  task_type: TaskType;
  risk_level: RiskLevel;
  assigned_agent_id: string | null;
  assignee_agent?: string | null;
  retry_count: number;
  max_retries: number;
  blocked_reason: string | null;
  result_summary: string | null;
  acceptance_criteria?: string | null;
  execution_summary?: string | null;
  context_snapshot: Record<string, unknown> | null;
  original_plan?: Record<string, unknown> | null;
  current_plan?: Record<string, unknown> | null;
  needs_approval: boolean;
  approval_status: ApprovalStatus | null;
  started_at: string | null;
  finished_at: string | null;
  lease_until: string | null;
  goal_achieved?: "yes" | "no" | "partial" | null;
  plan_quality?: "good" | "acceptable" | "poor" | null;
  memory_usefulness?: "useful" | "noisy" | "not_needed" | null;
  manual_rescue_needed?: boolean | null;
  unnecessary_subtask_count?: number | null;
  metadata_json: Record<string, unknown>;
}

export interface TaskRun {
  id: string;
  task_id: string;
  agent_id: string | null;
  run_number: number;
  status: TaskRunStatus;
  execution_profile: ExecutionProfile;
  final_outcome?: string | null;
  replan_count?: number;
  input_payload: Record<string, unknown>;
  trace_summary?: {
    retrieved_memory_ids?: string[];
    proposed_memory_ids?: string[];
    artifact_ids?: string[];
    final_outcome?: string | null;
  };
  exit_summary: string | null;
  error_summary: string | null;
  started_at: string;
  finished_at: string | null;
  steps?: StepRun[];
}

export interface StepRun {
  id: string;
  step_order: number;
  step_type: string;
  status: string;
  input_summary: string | null;
  output_summary: string | null;
  retry_count: number;
  started_at: string;
  finished_at: string | null;
  error_code: string | null;
  error_message: string | null;
  requires_human: boolean;
  suggested_next_action: string | null;
  tool_names: string[];
  artifact_ids: string[];
  result_payload: Record<string, unknown>;
}

export interface Artifact {
  id: string;
  task_id: string;
  run_id: string | null;
  project_id?: string | null;
  goal_id?: string | null;
  repository_id?: string | null;
  workspace_id?: string | null;
  delivery_id?: string | null;
  artifact_type: ArtifactType;
  name: string;
  uri: string | null;
  mime_type: string | null;
  size: number | null;
  summary: string | null;
  content_text?: string | null;
  created_at: string;
  updated_at?: string;
  metadata_json?: Record<string, unknown>;
}

export interface AuditEvent {
  id: string;
  task_id: string;
  task_run_id: string | null;
  step_run_id?: string | null;
  event_type: string;
  actor_type: "system" | "agent" | "human";
  actor_id?: string | null;
  reason: string | null;
  summary: string | null;
  payload_json?: Record<string, unknown>;
  created_at: string;
}

export interface MemoryRecord {
  id: string;
  task_id: string;
  task_run_id: string | null;
  direction: "retrieved" | "proposed";
  external_id: string | null;
  item_type: string;
  statement: string;
  confidence: string | null;
  provenance: string | null;
  source_ids: string[];
  artifact_refs: string[];
  candidate_status:
    | "pending_review"
    | "shortlisted"
    | "accepted"
    | "rejected"
    | "superseded"
    | null;
  evidence_ref: string | null;
  payload_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ExecutionProfileDescriptor {
  profile: ExecutionProfile;
  allowed_actions: Record<string, boolean>;
}

export interface GoalListResponse {
  items: Goal[];
  total: number;
}

export interface TaskListResponse {
  items: Task[];
  total: number;
}

export interface ProjectListResponse {
  items: Project[];
  total: number;
}

export interface AgentListResponse {
  items: Agent[];
  total: number;
}

export interface RepositoryListResponse {
  items: Repository[];
  total: number;
}

export interface WorkspaceListResponse {
  items: Workspace[];
  total: number;
}

export interface DeliveryListResponse {
  items: Delivery[];
  total: number;
}

export interface ApprovalRequest {
  id: string;
  created_at: string;
  updated_at: string;
  task_id: string;
  reason: string;
  requested_action: string;
  status: ApprovalStatus;
  resolved_at: string | null;
  resolved_by: string | null;
}

export interface ApprovalListResponse {
  items: ApprovalRequest[];
  total: number;
}

export interface GoalStatusResponse {
  id: string;
  status: GoalStatus;
}

export interface PlanResponse {
  tasks: Task[];
}

export interface TaskContext {
  goal: {
    id: string;
    title: string;
    summary: string;
  };
  task: {
    id: string;
    title: string;
    description: string;
  };
  dependencies: Array<{
    task_id: string;
    summary: string;
  }>;
  artifacts: Array<{
    id: string;
    type: string;
    summary: string;
  }>;
  recent_logs_summary: string[];
  constraints: string[];
  approval: {
    needs_approval: boolean;
    status: ApprovalStatus | null;
  };
  plans: {
    original_plan: Record<string, unknown> | null;
    current_plan: Record<string, unknown> | null;
    history: Record<string, unknown>[];
    diff: Record<string, unknown>;
  };
  memory_used: MemoryRecord[];
  memory_proposed: MemoryRecord[];
  current_run?: TaskRun | null;
  latest_step?: StepRun | null;
}

export interface AuditEventListResponse {
  items: AuditEvent[];
}

export interface ArtifactListResponse {
  items: Artifact[];
}

export interface TaskRunListResponse {
  items: TaskRun[];
}

export interface ExecutionProfileListResponse {
  items: ExecutionProfileDescriptor[];
}

export interface RepositoryListResponse {
  items: Repository[];
  total: number;
}

export interface WorkspaceListResponse {
  items: Workspace[];
  total: number;
}

export interface DeliveryListResponse {
  items: Delivery[];
  total: number;
}

export interface DispatchResponse {
  dispatched: Array<{ task_id: string; run_id: string; agent_id: string }>;
  count: number;
}

export interface GoalCreateInput {
  title: string;
  description: string;
  created_by?: string | null;
  project_id?: string | null;
  metadata_json: Record<string, unknown>;
}

export interface TaskCreateInput {
  goal_id: string;
  parent_task_id?: string | null;
  title: string;
  description: string;
  priority: number;
  task_type: TaskType;
  risk_level: RiskLevel;
  acceptance_criteria?: string | null;
  depends_on?: string[];
  metadata_json: Record<string, unknown>;
}

export interface TaskReviewInput {
  goal_achieved: "yes" | "no" | "partial";
  plan_quality: "good" | "acceptable" | "poor";
  memory_usefulness: "useful" | "noisy" | "not_needed";
  manual_rescue_needed: boolean;
  unnecessary_subtask_count: number;
}

export interface RepositoryCreateInput {
  project_id: string;
  name: string;
  provider_type?: string;
  remote_url: string;
  default_branch?: string;
  auth_mode_metadata?: Record<string, unknown>;
  local_cache_path?: string | null;
  notes?: string | null;
}

export interface RepositoryUpdateInput {
  name?: string | null;
  provider_type?: string | null;
  remote_url?: string | null;
  default_branch?: string | null;
  auth_mode_metadata?: Record<string, unknown> | null;
  local_cache_path?: string | null;
  status?: RepositoryStatus | null;
  last_accessed_at?: string | null;
  notes?: string | null;
}

export interface RepositoryResponse extends Repository {}

export interface RepositoryCheckResponse {
  repository_id: string;
  accessible: boolean;
  detail: string;
}

export interface WorkspaceCreateInput {
  run_id: string;
  repository_id: string;
  path?: string | null;
  base_revision?: string | null;
  branch_name?: string | null;
  status?: WorkspaceStatus;
  retention_policy?: WorkspaceRetentionPolicy;
  metadata_summary?: string | null;
}

export interface WorkspaceUpdateInput {
  status?: WorkspaceStatus | null;
  path?: string | null;
  base_revision?: string | null;
  branch_name?: string | null;
  retention_policy?: WorkspaceRetentionPolicy | null;
  cleanup_state?: WorkspaceCleanupState | null;
  metadata_summary?: string | null;
  last_used_at?: string | null;
}

export interface WorkspaceRetainInput {
  retention_policy?: WorkspaceRetentionPolicy;
}

export interface WorkspaceResponse extends Workspace {}

export interface DeliveryCreateInput {
  run_id: string;
  repository_id?: string | null;
  branch_name?: string | null;
  commit_sha?: string | null;
  delivery_type?: DeliveryType;
  target_ref?: string | null;
  summary?: string | null;
  changed_files_summary?: Record<string, unknown>;
  review_notes?: string | null;
}

export interface DeliveryReviewInput {
  review_notes?: string | null;
}

export interface DeliveryResponse extends Delivery {}

export interface DeliveryPrepareInput {
  run_id: string;
  repository_id?: string | null;
  branch_name?: string | null;
  commit_sha?: string | null;
  delivery_type?: DeliveryType;
  target_ref?: string | null;
  summary?: string | null;
  changed_files_summary?: Record<string, unknown>;
  review_notes?: string | null;
}

export type DemoMode = "mixed" | "success" | "block" | "fail";

export interface DemoPlanResponse {
  goal_id: string;
  goal_status: GoalStatus;
  created_tasks: Task[];
}

export interface DemoExecuteResponse {
  goal_id: string;
  mode: DemoMode;
  outcome: "idle" | "completed" | "blocked" | "failed" | "approval_blocked";
  task: Task | null;
  created_subtasks: Task[];
  approval_requested: boolean;
  goal_status: GoalStatus;
  queue_remaining: number;
}

export interface DemoRunResponse {
  goal_id: string;
  mode: DemoMode;
  steps: DemoExecuteResponse[];
  idle_reached: boolean;
  goal_status: GoalStatus;
}
