export type GoalStatus =
  | "new"
  | "planning"
  | "active"
  | "paused"
  | "done"
  | "failed"
  | "canceled";

export type TaskStatus =
  | "draft"
  | "ready"
  | "running"
  | "blocked"
  | "review"
  | "done"
  | "failed"
  | "canceled";

export type TaskType =
  | "research"
  | "implementation"
  | "verification"
  | "manual"
  | "other";

export type RiskLevel = "safe" | "guarded" | "dangerous";
export type ApprovalStatus = "pending" | "approved" | "rejected";

export interface Goal {
  id: string;
  created_at: string;
  updated_at: string;
  title: string;
  description: string;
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
  parent_task_id: string | null;
  title: string;
  description: string;
  status: TaskStatus;
  priority: number;
  task_type: TaskType;
  risk_level: RiskLevel;
  assignee_agent: string | null;
  retry_count: number;
  max_retries: number;
  blocked_reason: string | null;
  result_summary: string | null;
  context_snapshot: Record<string, unknown> | null;
  needs_approval: boolean;
  approval_status: ApprovalStatus | null;
  started_at: string | null;
  finished_at: string | null;
  lease_until: string | null;
  goal_achieved: "yes" | "no" | "partial" | null;
  plan_quality: "good" | "acceptable" | "poor" | null;
  memory_usefulness: "useful" | "noisy" | "not_needed" | null;
  manual_rescue_needed: boolean | null;
  unnecessary_subtask_count: number | null;
  metadata_json: Record<string, unknown>;
}

export interface TaskReviewInput {
  goal_achieved: "yes" | "no" | "partial";
  plan_quality: "good" | "acceptable" | "poor";
  memory_usefulness: "useful" | "noisy" | "not_needed";
  manual_rescue_needed: boolean;
  unnecessary_subtask_count: number;
}

export interface GoalListResponse {
  items: Goal[];
  total: number;
}

export interface TaskListResponse {
  items: Task[];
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
  memory_used: MemoryRecord[];
  memory_proposed: MemoryRecord[];
  current_run?: {
    id: string;
    run_number: number;
    status: string;
    final_outcome: string | null;
    replan_count: number;
    started_at: string;
    finished_at: string | null;
    trace_summary: {
      retrieved_memory_ids: string[];
      proposed_memory_ids: string[];
      artifact_ids: string[];
      final_outcome: string | null;
    };
  } | null;
  latest_step?: {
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
  } | null;
}

export interface AuditEvent {
  id: string;
  task_id: string;
  task_run_id: string | null;
  step_run_id: string | null;
  event_type: string;
  actor_type: "system" | "agent" | "human";
  actor_id: string | null;
  reason: string | null;
  summary: string | null;
  payload_json: Record<string, unknown>;
  created_at: string;
}

export interface AuditEventListResponse {
  items: AuditEvent[];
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

export interface GoalCreateInput {
  title: string;
  description: string;
  created_by: string | null;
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
  depends_on: string[];
  metadata_json: Record<string, unknown>;
}
