import json
import uuid

import httpx
import pytest
from mcp.server.fastmcp.exceptions import ToolError

from mcp_task_server.client import TaskBackendClient
from mcp_task_server.config import Settings
from mcp_task_server.server import create_mcp_server


def make_backend_client(handler) -> TaskBackendClient:
    transport = httpx.MockTransport(handler)
    client = httpx.AsyncClient(transport=transport)
    return TaskBackendClient("http://backend.test/api", client=client)


async def call_tool_json(server, name: str, arguments: dict) -> object:
    result = await server.call_tool(name, arguments)
    assert result
    if isinstance(result, tuple):
        _, payload = result
        return payload
    return json.loads(result[0].text)


@pytest.mark.anyio
async def test_goal_create_forwards_payload() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["json"] = json.loads(request.content.decode())
        return httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "title": captured["json"]["title"],
                "description": captured["json"]["description"],
                "status": "planning",
                "last_activity_at": None,
                "created_by": "codex",
                "paused": False,
                "metadata_json": {},
                "created_at": "2026-03-12T18:00:00Z",
                "updated_at": "2026-03-12T18:00:00Z",
            },
        )

    server = create_mcp_server(
        settings=Settings(),
        backend_client=make_backend_client(handler),
    )

    response = await call_tool_json(
        server,
        "goal_create",
        {
            "title": "Release 0.2",
            "description": "Prepare MCP adapter rollout",
            "created_by": "codex",
        },
    )

    assert captured["method"] == "POST"
    assert captured["url"] == "http://backend.test/api/goals"
    assert captured["json"]["title"] == "Release 0.2"
    assert response["status"] == "planning"


@pytest.mark.anyio
async def test_task_complete_serializes_nested_payloads() -> None:
    task_id = uuid.uuid4()
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["json"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={
                "task": {
                    "id": str(task_id),
                    "goal_id": str(uuid.uuid4()),
                    "parent_task_id": None,
                    "title": "Implement adapter",
                    "description": "Build MCP adapter",
                    "status": "done",
                    "priority": 0,
                    "task_type": "implementation",
                    "risk_level": "safe",
                    "assignee_agent": "codex",
                    "retry_count": 0,
                    "max_retries": 3,
                    "blocked_reason": None,
                    "result_summary": "Completed",
                    "context_snapshot": None,
                    "needs_approval": False,
                    "approval_status": None,
                    "started_at": None,
                    "finished_at": "2026-03-12T18:30:00Z",
                    "lease_until": None,
                    "metadata_json": {},
                    "created_at": "2026-03-12T18:00:00Z",
                    "updated_at": "2026-03-12T18:30:00Z",
                },
                "created_tasks": [],
            },
        )

    server = create_mcp_server(
        settings=Settings(),
        backend_client=make_backend_client(handler),
    )

    response = await call_tool_json(
        server,
        "task_complete",
        {
            "task_id": str(task_id),
            "summary": "Completed",
            "artifacts": [
                {
                    "artifact_type": "report",
                    "name": "phase3-report",
                    "summary": "All checks green",
                }
            ],
            "new_tasks": [
                {
                    "title": "Smoke MCP transport",
                    "description": "Validate streamable HTTP path",
                    "task_type": "verification",
                }
            ],
            "needs_replan": True,
        },
    )

    assert captured["url"] == f"http://backend.test/api/tasks/{task_id}/complete"
    assert captured["json"]["artifacts"][0]["artifact_type"] == "report"
    assert captured["json"]["new_tasks"][0]["task_type"] == "verification"
    assert captured["json"]["needs_replan"] is True
    assert response["task"]["status"] == "done"


@pytest.mark.anyio
async def test_task_attach_artifact_matches_phase3_contract() -> None:
    task_id = uuid.uuid4()
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["json"] = json.loads(request.content.decode())
        return httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "task_id": str(task_id),
                "artifact_type": "report",
                "name": "release-report",
                "uri": None,
                "summary": "Artifacts collected",
                "content_text": None,
                "metadata_json": {},
                "created_at": "2026-03-12T18:10:00Z",
                "updated_at": "2026-03-12T18:10:00Z",
            },
        )

    server = create_mcp_server(
        settings=Settings(),
        backend_client=make_backend_client(handler),
    )

    response = await call_tool_json(
        server,
        "task_attach_artifact",
        {
            "task_id": str(task_id),
            "artifact": {
                "artifact_type": "report",
                "name": "release-report",
                "summary": "Artifacts collected",
            },
        },
    )

    assert captured["url"] == f"http://backend.test/api/tasks/{task_id}/artifacts"
    assert captured["json"]["artifact_type"] == "report"
    assert response["name"] == "release-report"


@pytest.mark.anyio
async def test_task_create_subtasks_returns_stable_items_envelope() -> None:
    task_id = uuid.uuid4()

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json=[
                {
                    "id": str(uuid.uuid4()),
                    "goal_id": str(uuid.uuid4()),
                    "parent_task_id": str(task_id),
                    "title": "Verify smoke",
                    "description": "Check adapter response shape",
                    "status": "todo",
                    "priority": 0,
                    "task_type": "verification",
                    "risk_level": "safe",
                    "assignee_agent": None,
                    "retry_count": 0,
                    "max_retries": 3,
                    "blocked_reason": None,
                    "result_summary": None,
                    "context_snapshot": None,
                    "needs_approval": False,
                    "approval_status": None,
                    "started_at": None,
                    "finished_at": None,
                    "lease_until": None,
                    "metadata_json": {},
                    "created_at": "2026-03-12T18:10:00Z",
                    "updated_at": "2026-03-12T18:10:00Z",
                }
            ],
        )

    server = create_mcp_server(
        settings=Settings(),
        backend_client=make_backend_client(handler),
    )

    response = await call_tool_json(
        server,
        "task_create_subtasks",
        {
            "task_id": str(task_id),
            "subtasks": [{"title": "Verify smoke", "description": "Check adapter response shape"}],
        },
    )

    assert response["items"][0]["parent_task_id"] == str(task_id)


@pytest.mark.anyio
async def test_task_next_allows_empty_backend_result() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"task_id": None, "lease_until": None})

    server = create_mcp_server(
        settings=Settings(),
        backend_client=make_backend_client(handler),
    )

    response = await call_tool_json(server, "task_next", {"agent_id": "codex"})

    assert response["task_id"] is None
    assert response["lease_until"] is None


@pytest.mark.anyio
async def test_validation_errors_surface_clearly() -> None:
    server = create_mcp_server(settings=Settings(), backend_client=make_backend_client(lambda _: httpx.Response(200, json={})))

    with pytest.raises(ToolError, match="summary"):
        await server.call_tool(
            "task_complete",
            {
                "task_id": str(uuid.uuid4()),
                "summary": "   ",
            },
        )


@pytest.mark.anyio
async def test_backend_errors_are_not_hidden() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"detail": "Task cannot be completed from failed"})

    server = create_mcp_server(
        settings=Settings(),
        backend_client=make_backend_client(handler),
    )

    with pytest.raises(ToolError, match="Backend error 409: Task cannot be completed from failed"):
        await server.call_tool(
            "task_complete",
            {
                "task_id": str(uuid.uuid4()),
                "summary": "Done",
            },
        )


@pytest.mark.anyio
async def test_declares_required_phase3_tools() -> None:
    server = create_mcp_server(settings=Settings(), backend_client=make_backend_client(lambda _: httpx.Response(200, json={})))
    tools = await server.list_tools()
    names = {tool.name for tool in tools}

    assert {
        "goal_create",
        "goal_get",
        "task_next",
        "task_get",
        "task_get_context",
        "task_append_log",
        "task_attach_artifact",
        "task_complete",
        "task_fail",
        "task_block",
        "task_create_subtasks",
        "task_request_approval",
    }.issubset(names)
