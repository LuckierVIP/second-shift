"""Minimal stdlib-only MCP client for Meko Cloud.

Meko exposes one streamable-HTTP MCP endpoint for every datapack:
    https://mcp.mekodata.ai/mcp
Auth: Authorization: Bearer <mko_tkn_...>  (Settings > API Keys in the portal)
The datapack is selected per tool call via datapack_id, not by URL.
Docs: https://docs.mekodata.ai/reference/mcp-server/
"""
from __future__ import annotations

import json
import os
import urllib.request

MEKO_MCP_URL = os.environ.get("MEKO_MCP_URL", "https://mcp.mekodata.ai/mcp")


class MekoError(RuntimeError):
    pass


class MekoClient:
    def __init__(self, api_key: str | None = None, datapack_id: str | None = None,
                 transport=None, conversation_id: str | None = None):
        self.api_key = api_key or os.environ.get("MEKO_API_KEY", "")
        self.datapack_id = datapack_id or os.environ.get("MEKO_DATAPACK_ID", "")
        # Live Meko requires conversation_id on (almost) every tool call;
        # one is auto-created on first use when not supplied.
        self.conversation_id = (conversation_id
                                or os.environ.get("MEKO_CONVERSATION_ID", ""))
        self._transport = transport or self._http_transport
        self._id = 0
        self._session_id: str | None = None

    # -- transport ---------------------------------------------------------
    def _http_transport(self, payload: dict) -> dict:
        if not self.api_key:
            raise MekoError("MEKO_API_KEY is not set (get one at cloud.mekodata.ai)")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "second-shift/0.1",
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        req = urllib.request.Request(
            MEKO_MCP_URL, data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=60) as resp:
            sid = resp.headers.get("Mcp-Session-Id")
            if sid:
                self._session_id = sid
            body = resp.read().decode()
        return _parse_mcp_body(body)

    def _rpc(self, method: str, params: dict) -> dict:
        self._id += 1
        out = self._transport(
            {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        if "error" in out:
            raise MekoError(str(out["error"]))
        return out.get("result", {})

    def initialize(self) -> dict:
        result = self._rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "second-shift", "version": "0.1"},
        })
        self._transport({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    # -- tools -------------------------------------------------------------
    def ensure_conversation(self, agent_id: str = "second-shift") -> str:
        if not self.conversation_id:
            created = self.call_tool("conversation_create", {
                "agent_id": agent_id, "title": "Second Shift shift log"})
            self.conversation_id = (created.get("id")
                                    or created.get("conversation_id") or "")
            if not self.conversation_id:
                raise MekoError(f"conversation_create returned no id: {created}")
        return self.conversation_id

    def call_tool(self, name: str, arguments: dict) -> dict:
        args = dict(arguments)
        if self.datapack_id and "datapack_id" not in args:
            args["datapack_id"] = self.datapack_id
        if name != "conversation_create" and "conversation_id" not in args:
            args["conversation_id"] = self.ensure_conversation(
                args.get("agent_id") or "second-shift")
        result = self._rpc("tools/call", {"name": name, "arguments": args})
        payload = _tool_payload(result)
        if isinstance(payload, dict) and payload.get("error"):
            raise MekoError(str(payload))
        return payload

    def datapack_list(self) -> dict:
        return self.call_tool("datapack_list", {})

    def context_search(self, query: str, agent_id: str, limit: int = 10) -> dict:
        """Open-ended recall across memory + knowledge base + conversations."""
        return self.call_tool("context_search", {
            "query": query, "agent_id": agent_id, "limit": limit})

    def memory_add(self, text: str, agent_id: str, metadata: dict | None = None) -> dict:
        """Store a durable fact/decision. Stored as written; no dedup check."""
        args: dict = {"text": text, "agent_id": agent_id}
        if metadata:
            # Live API validates metadata as a string, not an object.
            args["metadata"] = json.dumps(metadata)
        return self.call_tool("memory_add", args)

    def memory_search(self, query: str, agent_id: str, limit: int = 10) -> dict:
        return self.call_tool("memory_search", {
            "query": query, "agent_id": agent_id, "limit": limit})

    def memory_promote(self, memory_ids: list[str], agent_id: str) -> dict:
        """Promote private memories into the datapack's shared knowledge."""
        return self.call_tool("memory_promote", {
            "memory_ids": memory_ids, "agent_id": agent_id})


def _parse_mcp_body(body: str) -> dict:
    body = body.strip()
    if not body:
        return {}
    if body.startswith("{"):
        return json.loads(body)
    # SSE framing: take the last data: line
    data = [ln[5:].strip() for ln in body.splitlines() if ln.startswith("data:")]
    return json.loads(data[-1]) if data else {}


def _tool_payload(result: dict) -> dict:
    if result.get("isError"):
        raise MekoError(str(result.get("content")))
    if isinstance(result.get("structuredContent"), dict):
        return result["structuredContent"]
    for block in result.get("content", []):
        if block.get("type") == "text":
            try:
                return json.loads(block["text"])
            except (ValueError, KeyError):
                return {"text": block.get("text", "")}
    return result
