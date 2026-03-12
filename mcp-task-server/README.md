# MCP Task Server

Thin MCP adapter for the task-driven AI agent MVP backend.

## Run

```bash
./.venv/bin/python -m mcp_task_server
```

## Configuration

Environment variables:

- `MCP_TASK_SERVER_BACKEND_BASE_URL`
- `MCP_TASK_SERVER_BACKEND_TIMEOUT_SECONDS`
- `MCP_TASK_SERVER_TRANSPORT`
- `MCP_TASK_SERVER_HOST`
- `MCP_TASK_SERVER_PORT`
- `MCP_TASK_SERVER_LOG_LEVEL`

## Verification

```bash
./.venv/bin/pytest
```
