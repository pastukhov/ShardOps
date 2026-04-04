from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="shardops")
    app_env: str = Field(default="dev")
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/task_agent_mvp"
    )
    redis_url: str = Field(default="redis://localhost:6379/0")
    lease_duration_seconds: int = Field(default=600)
    memory_mcp_enabled: bool = Field(default=False)
    memory_mcp_transport: str = Field(default="streamable-http")
    memory_mcp_url: str | None = Field(default=None)
    memory_mcp_timeout_seconds: int = Field(default=15)
    memory_mcp_top_k: int = Field(default=5)
    memory_mcp_retrieve_tool: str = Field(default="get_relevant_context")
    memory_mcp_propose_tool: str = Field(default="propose_candidate_memory")
    memory_mcp_refresh_status_tool: str = Field(default="get_candidate_statuses")
    memory_project_scope: str = Field(default="shardops")
    execution_max_steps_per_run: int = Field(default=8)
    execution_max_retry_count_per_step: int = Field(default=3)
    execution_max_replans_per_task: int = Field(default=3)
    execution_repeated_failure_threshold: int = Field(default=2)
    execution_timeout_seconds: int = Field(default=900)
    repository_cache_root: str = Field(default="data/repository-cache")
    workspace_root: str = Field(default="data/workspaces")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
