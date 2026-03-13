import uuid
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from pydantic import ValidationError

from .client import TaskBackendClient
from .config import Settings, get_settings
from .errors import BackendAPIError, BackendTransportError
from .models import (
    ApprovalRequestArgs,
    ArtifactInput,
    GoalCreateArgs,
    LogAppendArgs,
    TaskBlockArgs,
    TaskCompleteArgs,
    TaskCreateInput,
    TaskFailArgs,
)


def create_mcp_server(
    *,
    settings: Settings | None = None,
    backend_client: TaskBackendClient | None = None,
) -> FastMCP:
    config = settings or get_settings()
    client = backend_client or TaskBackendClient(
        config.backend_base_url,
        timeout_seconds=config.backend_timeout_seconds,
    )
    mcp = FastMCP(
        name=config.app_name,
        instructions=(
            "Thin MCP adapter for ShardOps backend operations. "
            "This server validates inputs and forwards calls to the backend API "
            "without duplicating orchestration logic."
        ),
        host=config.host,
        port=config.port,
        log_level=config.log_level,
    )

    def tool_error_from_exception(exc: Exception) -> ToolError:
        if isinstance(exc, ValidationError):
            return ToolError(_format_validation_error(exc))
        if isinstance(exc, BackendAPIError):
            return ToolError(f"Backend error {exc.status_code}: {exc.detail}")
        if isinstance(exc, BackendTransportError):
            return ToolError(exc.detail)
        return ToolError(str(exc))

    async def run_backend_call(call: Any) -> Any:
        try:
            return await call
        except Exception as exc:
            raise tool_error_from_exception(exc) from exc

    @mcp.tool(description="Create a new goal in the backend.")
    async def goal_create(
        title: str,
        description: str,
        created_by: str | None = None,
        metadata_json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        args = GoalCreateArgs(
            title=title,
            description=description,
            created_by=created_by,
            metadata_json=metadata_json or {},
        )
        return await run_backend_call(client.create_goal(args.model_dump(mode="json")))

    @mcp.tool(description="Fetch a goal by id.")
    async def goal_get(goal_id: uuid.UUID) -> dict[str, Any]:
        return await run_backend_call(client.get_goal(str(goal_id)))

    @mcp.tool(description="Lease the next executable task for an agent.")
    async def task_next(agent_id: str) -> dict[str, Any]:
        normalized_agent_id = (agent_id or "").strip()
        if not normalized_agent_id:
            raise ToolError("agent_id must not be empty")
        return await run_backend_call(client.lease_next_task({"agent_id": normalized_agent_id}))

    @mcp.tool(description="Fetch a task by id.")
    async def task_get(task_id: uuid.UUID) -> dict[str, Any]:
        return await run_backend_call(client.get_task(str(task_id)))

    @mcp.tool(description="Fetch execution context for a task.")
    async def task_get_context(task_id: uuid.UUID) -> dict[str, Any]:
        return await run_backend_call(client.get_task_context(str(task_id)))

    @mcp.tool(description="Append an execution log entry to a task.")
    async def task_append_log(
        task_id: uuid.UUID,
        level: str,
        message: str,
        source: str = "executor",
        metadata_json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        args = LogAppendArgs(
            level=level,
            message=message,
            source=source,
            metadata_json=metadata_json or {},
        )
        return await run_backend_call(client.append_log(str(task_id), args.model_dump(mode="json")))

    @mcp.tool(description="Attach an artifact to a task.")
    async def task_attach_artifact(
        task_id: uuid.UUID,
        artifact: dict[str, Any],
    ) -> dict[str, Any]:
        args = ArtifactInput.model_validate(artifact)
        return await run_backend_call(client.attach_artifact(str(task_id), args.model_dump(mode="json")))

    @mcp.tool(description="Complete a task and optionally attach artifacts or create follow-up tasks.")
    async def task_complete(
        task_id: uuid.UUID,
        summary: str,
        artifacts: list[dict[str, Any]] | None = None,
        new_tasks: list[dict[str, Any]] | None = None,
        needs_replan: bool = False,
    ) -> dict[str, Any]:
        args = TaskCompleteArgs(
            summary=summary,
            artifacts=[ArtifactInput.model_validate(item) for item in artifacts or []],
            new_tasks=[TaskCreateInput.model_validate(item) for item in new_tasks or []],
            needs_replan=needs_replan,
        )
        return await run_backend_call(client.complete_task(str(task_id), args.model_dump(mode="json")))

    @mcp.tool(description="Mark a task as failed.")
    async def task_fail(task_id: uuid.UUID, summary: str) -> dict[str, Any]:
        args = TaskFailArgs(summary=summary)
        return await run_backend_call(client.fail_task(str(task_id), args.model_dump(mode="json")))

    @mcp.tool(description="Mark a task as blocked.")
    async def task_block(task_id: uuid.UUID, reason: str) -> dict[str, Any]:
        args = TaskBlockArgs(reason=reason)
        return await run_backend_call(client.block_task(str(task_id), args.model_dump(mode="json")))

    @mcp.tool(description="Create subtasks for an existing parent task.")
    async def task_create_subtasks(
        task_id: uuid.UUID,
        subtasks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        payload = [TaskCreateInput.model_validate(item).model_dump(mode="json") for item in subtasks]
        if not payload:
            raise ToolError("subtasks must contain at least one item")
        created = await run_backend_call(client.create_subtasks(str(task_id), payload))
        return {"items": created}

    @mcp.tool(description="Create an approval request for a task.")
    async def task_request_approval(
        task_id: uuid.UUID,
        reason: str,
        requested_action: str,
    ) -> dict[str, Any]:
        args = ApprovalRequestArgs(reason=reason, requested_action=requested_action)
        return await run_backend_call(client.request_approval(str(task_id), args.model_dump(mode="json")))

    return mcp


def _format_validation_error(exc: ValidationError) -> str:
    parts: list[str] = []
    for issue in exc.errors(include_url=False):
        location = ".".join(str(item) for item in issue["loc"])
        parts.append(f"{location}: {issue['msg']}")
    return "; ".join(parts)
