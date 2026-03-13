from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from app.core.exceptions import ConflictError

if TYPE_CHECKING:
    from app.core.config import Settings
    from app.services.memory_service import MemoryContextItem, MemoryProposalPayload, MemoryProposalReceipt, MemoryQuery


class McpMemoryProvider:
    def __init__(self, settings: "Settings") -> None:
        self.settings = settings

    def get_relevant_context(self, query: "MemoryQuery") -> list["MemoryContextItem"]:
        payload = self._call_tool(self.settings.memory_mcp_retrieve_tool, asdict(query))
        return self._normalize_retrieval_payload(payload, top_k=query.top_k)

    def propose_candidate(self, payload: "MemoryProposalPayload") -> "MemoryProposalReceipt":
        result = self._call_tool(self.settings.memory_mcp_propose_tool, asdict(payload))
        return self._normalize_proposal_payload(result, fallback_statement=payload.statement)

    def get_candidate_statuses(self, external_ids: list[str]) -> dict[str, str]:
        payload = self._call_tool(
            self.settings.memory_mcp_refresh_status_tool,
            {"external_ids": external_ids},
        )
        if not isinstance(payload, dict):
            return {}
        statuses = payload.get("statuses", payload)
        if not isinstance(statuses, dict):
            return {}
        return {
            str(key): str(value)
            for key, value in statuses.items()
            if value is not None
        }

    def _call_tool(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        if not self.settings.memory_mcp_url:
            raise ConflictError("Memory MCP URL is not configured")
        if self.settings.memory_mcp_transport not in {"streamable-http", "http"}:
            raise ConflictError(
                f"Unsupported memory MCP transport: {self.settings.memory_mcp_transport}"
            )
        return asyncio.run(self._call_tool_async(tool_name, arguments))

    async def _call_tool_async(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client

        async with streamable_http_client(url=self.settings.memory_mcp_url) as streams:
            read_stream, write_stream = streams[0], streams[1]
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments=arguments)
                return self._extract_payload(result)

    def _extract_payload(self, result: Any) -> Any:
        structured = getattr(result, "structuredContent", None)
        if structured is not None:
            return structured

        texts: list[str] = []
        for block in getattr(result, "content", []):
            maybe_json = getattr(block, "json", None)
            if maybe_json is not None:
                return maybe_json
            text = getattr(block, "text", None)
            if text:
                texts.append(text)
        if not texts:
            return {}
        joined = "\n".join(texts).strip()
        try:
            return json.loads(joined)
        except json.JSONDecodeError:
            return {"text": joined}

    def _normalize_retrieval_payload(self, payload: Any, *, top_k: int) -> list["MemoryContextItem"]:
        from app.services.memory_service import MemoryContextItem

        if isinstance(payload, list):
            payload = {"items": payload}
        if not isinstance(payload, dict):
            payload = {"items": [payload]}

        items: list[MemoryContextItem] = []
        items.extend(
            self._normalize_items(
                payload.get("items", []),
                default_type="fact",
                inherited_source_ids=payload.get("source_ids"),
            )
        )
        items.extend(
            self._normalize_items(
                payload.get("facts", []),
                default_type="fact",
                inherited_source_ids=payload.get("source_ids"),
            )
        )
        items.extend(
            self._normalize_items(
                payload.get("reflections", []),
                default_type="reflection",
                inherited_source_ids=payload.get("source_ids"),
            )
        )
        items.extend(
            self._normalize_items(
                payload.get("related_tasks", []),
                default_type="related_task",
                inherited_source_ids=payload.get("source_ids"),
            )
        )
        items.extend(
            self._normalize_items(
                payload.get("linked_artifacts", []),
                default_type="linked_artifact",
                inherited_source_ids=payload.get("source_ids"),
            )
        )
        unique_items: list[MemoryContextItem] = []
        seen: set[tuple[str, str, str | None]] = set()
        for item in items:
            key = (item.item_type, item.statement, item.external_id)
            if key in seen:
                continue
            seen.add(key)
            unique_items.append(item)
        return unique_items[:top_k]

    def _normalize_items(
        self,
        raw_items: Any,
        *,
        default_type: str,
        inherited_source_ids: Any,
    ) -> list["MemoryContextItem"]:
        from app.services.memory_service import MemoryContextItem

        normalized: list[MemoryContextItem] = []
        if not isinstance(raw_items, list):
            raw_items = [raw_items] if raw_items else []
        for entry in raw_items:
            if isinstance(entry, str):
                normalized.append(
                    MemoryContextItem(
                        external_id=None,
                        item_type=default_type,
                        statement=entry,
                        confidence=None,
                        provenance=None,
                        source_ids=self._to_string_list(inherited_source_ids),
                        artifact_refs=[],
                        payload_json={},
                    )
                )
                continue
            if not isinstance(entry, dict):
                normalized.append(
                    MemoryContextItem(
                        external_id=None,
                        item_type=default_type,
                        statement=str(entry),
                        confidence=None,
                        provenance=None,
                        source_ids=self._to_string_list(inherited_source_ids),
                        artifact_refs=[],
                        payload_json={},
                    )
                )
                continue
            statement = (
                entry.get("statement")
                or entry.get("summary")
                or entry.get("text")
                or entry.get("title")
                or ""
            )
            if not statement:
                continue
            normalized.append(
                MemoryContextItem(
                    external_id=self._optional_string(
                        entry.get("external_id") or entry.get("id") or entry.get("item_id")
                    ),
                    item_type=self._optional_string(entry.get("item_type")) or default_type,
                    statement=statement,
                    confidence=self._optional_string(entry.get("confidence")),
                    provenance=self._optional_string(
                        entry.get("provenance")
                        or entry.get("source")
                        or entry.get("evidence_ref")
                    ),
                    source_ids=self._to_string_list(entry.get("source_ids") or inherited_source_ids),
                    artifact_refs=self._to_string_list(entry.get("artifact_refs")),
                    payload_json=entry,
                )
            )
        return normalized

    def _normalize_proposal_payload(
        self,
        payload: Any,
        *,
        fallback_statement: str,
    ) -> "MemoryProposalReceipt":
        from app.models.enums import MemoryCandidateStatus
        from app.services.memory_service import MemoryProposalReceipt

        if not isinstance(payload, dict):
            payload = {"result": payload}

        raw_status = self._optional_string(
            payload.get("candidate_status") or payload.get("status") or "pending_review"
        )
        try:
            candidate_status = MemoryCandidateStatus(raw_status or "pending_review")
        except ValueError:
            candidate_status = MemoryCandidateStatus.PENDING_REVIEW

        return MemoryProposalReceipt(
            external_id=self._optional_string(
                payload.get("external_id") or payload.get("id") or payload.get("item_id")
            ),
            candidate_status=candidate_status,
            statement=self._optional_string(payload.get("statement")) or fallback_statement,
            provenance=self._optional_string(payload.get("provenance")),
            source_ids=self._to_string_list(payload.get("source_ids")),
            artifact_refs=self._to_string_list(payload.get("artifact_refs")),
            payload_json=payload,
        )

    def _to_string_list(self, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item) for item in value if item is not None]
        return [str(value)]

    def _optional_string(self, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None
