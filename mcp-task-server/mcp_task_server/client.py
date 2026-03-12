from typing import Any

import httpx

from .errors import BackendAPIError, BackendTransportError


class TaskBackendClient:
    def __init__(
        self,
        base_url: str,
        *,
        timeout_seconds: float = 10.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._client = client

    async def get_goal(self, goal_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/goals/{goal_id}")

    async def create_goal(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/goals", json=payload)

    async def get_task(self, task_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/tasks/{task_id}")

    async def get_task_context(self, task_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/tasks/{task_id}/context")

    async def lease_next_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/executor/next-task", json=payload)

    async def append_log(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/tasks/{task_id}/logs", json=payload)

    async def attach_artifact(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/tasks/{task_id}/artifacts", json=payload)

    async def complete_task(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/tasks/{task_id}/complete", json=payload)

    async def fail_task(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/tasks/{task_id}/fail", json=payload)

    async def block_task(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/tasks/{task_id}/block", json=payload)

    async def create_subtasks(self, task_id: str, payload: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return await self._request("POST", f"/tasks/{task_id}/subtasks", json=payload)

    async def request_approval(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/tasks/{task_id}/approval-request", json=payload)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = await self._send_request(method, path, json=json, params=params)
        except httpx.HTTPError as exc:
            raise BackendTransportError(f"Backend request failed: {exc}") from exc

        if response.status_code >= 400:
            detail, body = self._parse_error(response)
            raise BackendAPIError(detail, status_code=response.status_code, body=body)

        if not response.content:
            return {}
        return response.json()

    async def _send_request(
        self,
        method: str,
        path: str,
        *,
        json: Any | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        if self._client is not None:
            return await self._client.request(method, f"{self.base_url}{path}", json=json, params=params)

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            return await client.request(method, f"{self.base_url}{path}", json=json, params=params)

    @staticmethod
    def _parse_error(response: httpx.Response) -> tuple[str, Any]:
        try:
            payload = response.json()
        except ValueError:
            text = response.text.strip() or f"Backend returned HTTP {response.status_code}"
            return text, text

        detail = payload.get("detail") if isinstance(payload, dict) else None
        if isinstance(detail, str) and detail.strip():
            return detail, payload
        return f"Backend returned HTTP {response.status_code}", payload
