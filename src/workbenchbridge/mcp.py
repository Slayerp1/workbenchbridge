"""A small MCP JSON-RPC handler.

The MVP intentionally implements the core MCP surface (initialize, tools/list,
tools/call, ping) over HTTP and stdio. It is not a full implementation of every
MCP feature; the roadmap tracks the official SDK and additional transports.
"""

from __future__ import annotations

from typing import Any

from . import __version__
from .policy import AuthError, Policy
from .tools import ToolError, ToolRegistry


class MCPHandler:
    protocol_version = "2025-06-18"

    def __init__(self, registry: ToolRegistry, policy: Policy):
        self.registry = registry
        self.policy = policy

    def handle(self, request: dict[str, Any], token: str | None) -> dict[str, Any] | None:
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return self._error(None, -32600, "Invalid Request")
        method = request.get("method")
        request_id = request.get("id")
        is_notification = "id" not in request

        if method == "initialize":
            return self._result(
                request_id,
                {
                    "protocolVersion": self.protocol_version,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "workbenchbridge", "version": __version__},
                },
            )

        if method in ("notifications/initialized", "notifications/cancelled"):
            return None

        if method == "ping":
            return self._result(request_id, {})

        if method == "tools/list":
            return self._result(request_id, {"tools": self.registry.list_tools()})

        if method == "tools/call":
            params = request.get("params") or {}
            name = params.get("name")
            arguments = params.get("arguments") or {}
            if not isinstance(name, str) or not name:
                return self._error(request_id, -32602, "Tool name is required")
            if not isinstance(arguments, dict):
                return self._error(request_id, -32602, "Tool arguments must be an object")
            try:
                user = self.policy.authenticate(token)
                result = self.registry.call(name, arguments, user)
            except AuthError as exc:
                return self._error(request_id, -32001, "Unauthorized", {"reason": str(exc)})
            except ToolError as exc:
                return self._result(
                    request_id,
                    {
                        "content": [
                            {
                                "type": "text",
                                "text": self._json(
                                    {"error": exc.message, "code": exc.code, **exc.data}
                                ),
                            }
                        ],
                        "structuredContent": {
                            "error": exc.message,
                            "code": exc.code,
                            **exc.data,
                        },
                        "isError": True,
                    },
                )
            return self._result(request_id, self._tool_result(result))

        if is_notification:
            return None
        return self._error(request_id, -32601, f"Method not found: {method}")

    @staticmethod
    def _json(value: Any) -> str:
        import json

        return json.dumps(value, ensure_ascii=False, sort_keys=False)

    @classmethod
    def _tool_result(cls, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "content": [{"type": "text", "text": cls._json(payload)}],
            "structuredContent": payload,
            "isError": False,
        }

    @staticmethod
    def _result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    @staticmethod
    def _error(
        request_id: Any, code: int, message: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        error: dict[str, Any] = {"code": code, "message": message}
        if data:
            error["data"] = data
        return {"jsonrpc": "2.0", "id": request_id, "error": error}
