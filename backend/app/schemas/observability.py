from pydantic import BaseModel


class RuntimeMetricsResponse(BaseModel):
    task_completion_rate: float
    task_failure_rate: float
    median_completion_time_seconds: float | None = None
    retries_per_run: float
    blocked_task_count: int
    human_interventions_per_task: float
    replan_rate: float
    timed_out_run_count: int


class ReviewMetricsResponse(BaseModel):
    goal_achieved_yes_count: int
    goal_achieved_partial_count: int
    goal_achieved_no_count: int
    plan_quality_good_count: int
    plan_quality_acceptable_count: int
    plan_quality_poor_count: int
    memory_usefulness_useful_count: int
    memory_usefulness_noisy_count: int
    memory_usefulness_not_needed_count: int
    manual_rescue_needed_count: int
    average_unnecessary_subtask_count: float


class MemoryMetricsResponse(BaseModel):
    retrieval_calls_per_task: float
    average_retrieved_item_count: float
    candidate_proposal_count: int
    accepted_candidate_count: int
    rejected_candidate_count: int
    superseded_memory_count: int
    proposal_acceptance_rate: float
    tasks_using_memory: int
    tasks_without_memory: int


class ObservabilityMetricsResponse(BaseModel):
    runtime: RuntimeMetricsResponse
    memory: MemoryMetricsResponse
    review: ReviewMetricsResponse


class V02MetricsResponse(BaseModel):
    tasks_total: int
    tasks_by_status: dict[str, int]
    runs_total: int
    runs_succeeded: int
    runs_failed: int
    artifacts_total: int
    artifacts_by_type: dict[str, int]
    agents_total: int
    agents_online: int
    repo_backed_runs_started: int = 0
    workspace_creations_total: int = 0
    workspace_cleanup_total: int = 0
    policy_denials_total: int = 0
    diff_artifacts_generated_total: int = 0
    commits_created_total: int = 0
    deliveries_prepared_total: int = 0
    repo_backed_run_duration_p50_seconds: float | None = None
    repo_backed_run_duration_p95_seconds: float | None = None
