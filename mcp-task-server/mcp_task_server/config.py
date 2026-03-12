from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MCP_TASK_SERVER_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "task-agent-mcp-adapter"
    backend_base_url: str = "http://127.0.0.1:8000/api"
    backend_timeout_seconds: float = 10.0
    transport: Literal["stdio", "sse", "streamable-http"] = "stdio"
    host: str = "127.0.0.1"
    port: int = 8001
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
